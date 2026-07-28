import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


# ─── User ───────────────────────────────────────────────────────────────────

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        db_table = "users"
        verbose_name = "User"

    def __str__(self):
        return self.email


# ─── JobSource ──────────────────────────────────────────────────────────────

class JobSource(models.Model):
    ADAPTER_CHOICES = [
        ("topcv", "TopCV"),
        ("itviec", "ITviec"),
        ("careerviet", "CareerViet"),
        ("vietnamworks", "VietnamWorks"),
        ("remotive", "Remotive"),
        ("jobicy", "Jobicy"),
        ("arbeitnow", "Arbeitnow"),
        ("remoteok", "RemoteOK"),
        ("linkedin", "LinkedIn (schema-only)"),
        ("facebook", "Facebook (disabled)"),
        ("zalo", "Zalo (disabled)"),
        ("telegram", "Telegram (disabled)"),
    ]

    name = models.CharField(max_length=100)
    base_url = models.URLField()
    enabled = models.BooleanField(default=True)
    adapter_type = models.CharField(max_length=50, choices=ADAPTER_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "job_sources"

    def __str__(self):
        return f"{self.name} ({'enabled' if self.enabled else 'disabled'})"


# ─── Session ────────────────────────────────────────────────────────────────

class Session(models.Model):
    LEVEL_CHOICES = [
        ("all", "Tất cả cấp độ"),
        ("intern", "Intern"),
        ("fresher", "Fresher"),
        ("junior", "Junior"),
        ("middle", "Middle"),
        ("senior", "Senior"),
        ("tech_lead", "Tech Lead"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    title = models.CharField(max_length=255)
    cv_file_path = models.CharField(max_length=500, blank=True)
    job_query = models.CharField(max_length=255)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    total_jobs_found = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sessions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} — {self.title}"


# ─── CvProfile ──────────────────────────────────────────────────────────────

class CvProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.OneToOneField(Session, on_delete=models.CASCADE, related_name="cv_profile")
    raw_text = models.TextField(blank=True)
    parsed_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cv_profiles"

    def __str__(self):
        return f"CV for {self.session}"


# ─── JobPosting ─────────────────────────────────────────────────────────────

class JobPosting(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="job_postings")
    source = models.ForeignKey(JobSource, on_delete=models.SET_NULL, null=True, related_name="job_postings")
    source_url = models.URLField(max_length=1000, blank=True)
    raw_text = models.TextField(blank=True)
    parsed_json = models.JSONField(default=dict)
    posted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "job_postings"

    def __str__(self):
        title = self.parsed_json.get("job_title", "Unknown")
        company = self.parsed_json.get("company_name", "Unknown")
        return f"{title} @ {company}"


# ─── JobMatch ───────────────────────────────────────────────────────────────

class JobMatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job_posting = models.OneToOneField(JobPosting, on_delete=models.CASCADE, related_name="match")
    cv_profile = models.ForeignKey(CvProfile, on_delete=models.CASCADE, related_name="matches")
    match_score = models.FloatField(default=0.0)  # 0-100
    embedding_score = models.FloatField(default=0.0)
    llm_score = models.FloatField(default=0.0)
    cv_feedback = models.TextField(blank=True)
    ranked_position = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "job_matches"
        ordering = ["-match_score"]

    def __str__(self):
        return f"Match {self.match_score:.1f}% — {self.job_posting}"


# ─── CrawlLog ───────────────────────────────────────────────────────────────

class CrawlLog(models.Model):
    STATUS_CHOICES = [
        ("running", "Running"),
        ("success", "Success"),
        ("failed", "Failed"),
        ("skipped", "Skipped"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="crawl_logs", null=True)
    source = models.ForeignKey(JobSource, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    jobs_found = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    run_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "crawl_logs"
        ordering = ["-run_at"]

    def __str__(self):
        return f"{self.source} [{self.status}] @ {self.run_at}"
