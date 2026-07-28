from rest_framework import serializers
from .models import Session, CvProfile, JobPosting, JobMatch, JobSource, CrawlLog


class JobSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobSource
        fields = ["id", "name", "base_url", "enabled", "adapter_type", "created_at"]


class CvProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CvProfile
        fields = ["id", "raw_text", "parsed_json", "created_at"]


class JobMatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobMatch
        fields = [
            "id", "match_score", "embedding_score", "llm_score",
            "cv_feedback", "ranked_position", "created_at"
        ]


class JobPostingSerializer(serializers.ModelSerializer):
    match = JobMatchSerializer(read_only=True)
    source_name = serializers.CharField(source="source.name", read_only=True)
    source_adapter = serializers.CharField(source="source.adapter_type", read_only=True)

    class Meta:
        model = JobPosting
        fields = [
            "id", "source_name", "source_adapter", "source_url",
            "parsed_json", "posted_at", "match", "created_at"
        ]


class CrawlLogSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)
    source_adapter = serializers.CharField(source="source.adapter_type", read_only=True)

    class Meta:
        model = CrawlLog
        fields = ["id", "source_name", "source_adapter", "status", "jobs_found", "error_message", "run_at"]


class SessionSerializer(serializers.ModelSerializer):
    cv_profile = CvProfileSerializer(read_only=True)
    crawl_logs = CrawlLogSerializer(many=True, read_only=True)
    job_count = serializers.SerializerMethodField()

    class Meta:
        model = Session
        fields = [
            "id", "title", "job_query", "level", "status",
            "total_jobs_found", "cv_file_path", "created_at", "updated_at",
            "cv_profile", "crawl_logs", "job_count"
        ]
        read_only_fields = ["id", "status", "total_jobs_found", "created_at", "updated_at"]

    def get_job_count(self, obj):
        return obj.job_postings.count()


class SessionCreateSerializer(serializers.ModelSerializer):
    cv_file = serializers.FileField(write_only=True)

    class Meta:
        model = Session
        fields = ["title", "job_query", "level", "cv_file"]

    def validate_cv_file(self, value):
        if not value.name.lower().endswith(".pdf"):
            raise serializers.ValidationError("Only PDF files are accepted.")
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("File size must be under 10MB.")
        return value
