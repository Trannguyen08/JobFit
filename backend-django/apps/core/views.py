import os
import uuid
import httpx
from django.conf import settings
from django.utils import timezone
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Session, JobSource, JobPosting, CvProfile, JobMatch, CrawlLog
from .serializers import (
    SessionSerializer, SessionCreateSerializer,
    JobSourceSerializer, JobPostingSerializer, CrawlLogSerializer
)


class SessionViewSet(viewsets.ModelViewSet):
    """CRUD for analysis sessions. POST creates session + triggers AI pipeline."""
    permission_classes = [permissions.IsAuthenticated]
    # Accept multipart (CV upload), form data and internal JSON callbacks
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = None

    def get_queryset(self):
        return Session.objects.filter(user=self.request.user).prefetch_related(
            "crawl_logs", "crawl_logs__source"
        )

    def get_serializer_class(self):
        if self.action == "create":
            return SessionCreateSerializer
        return SessionSerializer

    def get_permissions(self):
        # Internal Celery callbacks don't have a user JWT — bypass auth,
        # security is enforced by X-Internal-Secret header instead.
        if self.action in ["update_status", "store_cv", "store_job", "store_crawl_log"]:
            return [permissions.AllowAny()]
        return super().get_permissions()

    def _get_session_internal(self, pk):
        """Fetch session by pk without user filtering (for internal endpoints)."""
        from django.shortcuts import get_object_or_404
        return get_object_or_404(Session, pk=pk)

    def create(self, request, *args, **kwargs):
        serializer = SessionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cv_file = serializer.validated_data.pop("cv_file")
        job_query = serializer.validated_data["job_query"]
        level = serializer.validated_data["level"]
        title = serializer.validated_data.get("title") or f"{job_query} ({level})"

        # Save CV file
        upload_dir = os.path.join(settings.MEDIA_ROOT, "cvs")
        os.makedirs(upload_dir, exist_ok=True)
        filename = f"{uuid.uuid4()}_{cv_file.name}"
        filepath = os.path.join(upload_dir, filename)
        with open(filepath, "wb") as f:
            for chunk in cv_file.chunks():
                f.write(chunk)
        relative_path = os.path.join("cvs", filename)

        # Create session
        session = Session.objects.create(
            user=request.user,
            title=title,
            job_query=job_query,
            level=level,
            cv_file_path=relative_path,
            status="pending",
        )

        # Trigger FastAPI pipeline asynchronously (fire and forget)
        try:
            fastapi_url = settings.FASTAPI_BASE_URL
            # Send relative path ("cvs/filename.pdf") so each container
            # can reconstruct the absolute path using its own mount point.
            httpx.post(
                f"{fastapi_url}/session/process",
                json={
                    "session_id": str(session.id),
                    "cv_file_path": relative_path,   # e.g. "cvs/abc.pdf"
                    "job_query": job_query,
                    "level": level,
                    "callback_url": f"http://django-backend:8000/api/sessions/{session.id}/update/",
                },
                headers={"X-Internal-Secret": settings.INTERNAL_API_SECRET},
                timeout=5.0,
            )
        except Exception:
            # FastAPI may not be available in pure dev; session is still created
            pass

        return Response(
            SessionSerializer(session).data,
            status=status.HTTP_201_CREATED
        )

    def destroy(self, request, *args, **kwargs):
        session = self.get_object()
        # Remove CV file
        if session.cv_file_path:
            full_path = os.path.join(settings.MEDIA_ROOT, session.cv_file_path)
            if os.path.exists(full_path):
                os.remove(full_path)
        session.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"])
    def results(self, request, pk=None):
        """Return ranked job matches for a session."""
        session = self.get_object()
        postings = (
            JobPosting.objects
            .filter(session=session)
            .select_related("source", "match")
            .order_by("-match__match_score")
        )
        return Response(JobPostingSerializer(postings, many=True).data)

    @action(detail=True, methods=["get"])
    def status_detail(self, request, pk=None):
        """Return session status + per-source crawl logs."""
        session = self.get_object()
        logs_qs = CrawlLog.objects.filter(session=session).select_related("source").order_by("-run_at")
        latest_logs = []
        seen_sources = set()
        for log in logs_qs:
            source_key = log.source_id or str(log.id)
            if source_key in seen_sources:
                continue
            seen_sources.add(source_key)
            latest_logs.append(log)
        # Base response uses the Session serializer so frontend fields remain consistent
        response_data = SessionSerializer(session).data
        # Normalize to one latest log per source so progress percentages stay stable.
        response_data["crawl_logs"] = CrawlLogSerializer(latest_logs, many=True).data
        response_data["session_id"] = str(session.id)

        # Attempt to enrich response with pipeline / Celery task status
        try:
            fastapi_url = settings.FASTAPI_BASE_URL
            # Internal FastAPI endpoint exposes task status for session
            r = httpx.get(
                f"{fastapi_url}/session/{session.id}/status",
                headers={"X-Internal-Secret": settings.INTERNAL_API_SECRET},
                timeout=3.0,
            )
            if r.status_code == 200:
                j = r.json()
                # Normalize info into a readable pipeline_status field
                pipeline = {
                    "task_id": j.get("task_id"),
                    "status": j.get("status"),
                    "info": j.get("info"),
                }
                # If task info contains a 'step' meta, expose as current_step
                info = j.get("info")
                if isinstance(info, dict) and "step" in info:
                    pipeline["current_step"] = info.get("step")
                response_data["pipeline_status"] = pipeline
        except Exception as e:
            # Do not fail the request if FastAPI is down — include a minimal note
            response_data["pipeline_status_error"] = str(e)

        return Response(response_data)

    @action(detail=True, methods=["patch", "post"], url_path="update")
    def update_status(self, request, pk=None):
        """Internal endpoint called by FastAPI/Celery to update session status."""
        secret = request.headers.get("X-Internal-Secret")
        if secret != settings.INTERNAL_API_SECRET:
            return Response(status=status.HTTP_403_FORBIDDEN)

        session = self._get_session_internal(pk)
        new_status = request.data.get("status")
        total_jobs = request.data.get("total_jobs_found")
        if new_status:
            session.status = new_status
        if total_jobs is not None:
            session.total_jobs_found = total_jobs
        session.save()
        return Response({"ok": True})

    @action(detail=True, methods=["post"], url_path="crawl-log")
    def store_crawl_log(self, request, pk=None):
        """Internal: store crawler status for one source."""
        secret = request.headers.get("X-Internal-Secret")
        if secret != settings.INTERNAL_API_SECRET:
            return Response(status=status.HTTP_403_FORBIDDEN)

        session = self._get_session_internal(pk)
        adapter_type = (request.data.get("source_platform") or "").lower()
        source = JobSource.objects.filter(adapter_type=adapter_type).first()
        if source is None:
            source = JobSource.objects.filter(name__iexact=adapter_type).first()

        log_status = request.data.get("status") or "running"
        jobs_found = request.data.get("jobs_found") or 0
        error_message = request.data.get("error_message") or ""

        CrawlLog.objects.update_or_create(
            session=session,
            source=source,
            defaults={
                "status": log_status,
                "jobs_found": jobs_found,
                "error_message": error_message,
                "run_at": timezone.now(),
            },
        )
        return Response({"ok": True})


    @action(detail=True, methods=["post"], url_path="store-cv")
    def store_cv(self, request, pk=None):
        """Internal: store parsed CV profile from FastAPI/Celery."""
        secret = request.headers.get("X-Internal-Secret")
        if secret != settings.INTERNAL_API_SECRET:
            return Response(status=status.HTTP_403_FORBIDDEN)

        session = self._get_session_internal(pk)
        try:
            CvProfile.objects.update_or_create(
                session=session,
                defaults={
                    "parsed_json": request.data.get("parsed_json", {}) or {},
                    "raw_text": request.data.get("raw_text", "") or "",
                },
            )
        except Exception as e:
            print(f"[store_cv] error: {e}")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response({"ok": True})

    @action(detail=True, methods=["post"], url_path="store-job")
    def store_job(self, request, pk=None):
        """Internal: store a parsed JD + match result from FastAPI/Celery."""
        secret = request.headers.get("X-Internal-Secret")
        if secret != settings.INTERNAL_API_SECRET:
            return Response(status=status.HTTP_403_FORBIDDEN)

        session = self._get_session_internal(pk)
        source_platform = request.data.get("source_platform", "")
        raw_job = request.data.get("raw_job", {}) or {}
        jd_parsed = request.data.get("jd_parsed", {}) or {}
        match_data = request.data.get("match", {}) or {}
        ranked_position = request.data.get("ranked_position", 0)

        try:
            # Find source by platform adapter
            source = JobSource.objects.filter(adapter_type=source_platform.lower()).first()

            # Create job posting
            posting = JobPosting.objects.create(
                session=session,
                source=source,
                source_url=(raw_job.get("source_url") or "")[:1000],
                raw_text=raw_job.get("raw_text", "") or "",
                parsed_json=jd_parsed,
            )

            # Get or create cv_profile (create a placeholder if not exist yet)
            cv_profile, _ = CvProfile.objects.get_or_create(
                session=session,
                defaults={"parsed_json": {}, "raw_text": ""},
            )

            JobMatch.objects.create(
                job_posting=posting,
                cv_profile=cv_profile,
                match_score=match_data.get("final_score", 0),
                embedding_score=match_data.get("embedding_score", 0),
                llm_score=match_data.get("match_score", 0),
                cv_feedback=match_data.get("cv_feedback", "") or "",
                ranked_position=ranked_position,
            )

            session.total_jobs_found += 1
            session.save(update_fields=["total_jobs_found"])
        except Exception as e:
            print(f"[store_job] error: {e}")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({"ok": True})


class JobSourceViewSet(viewsets.ModelViewSet):
    """Admin: manage job sources (enable/disable adapters)."""
    queryset = JobSource.objects.all()
    serializer_class = JobSourceSerializer
    permission_classes = [permissions.IsAdminUser]

    @action(detail=True, methods=["post"])
    def toggle(self, request, pk=None):
        source = self.get_object()
        source.enabled = not source.enabled
        source.save()
        return Response({"enabled": source.enabled})
