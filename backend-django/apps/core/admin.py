from django.contrib import admin
from .models import User, Session, JobSource, JobPosting, JobMatch, CrawlLog, CvProfile


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["email", "full_name", "is_active", "is_staff", "created_at"]
    search_fields = ["email", "full_name"]


@admin.register(JobSource)
class JobSourceAdmin(admin.ModelAdmin):
    list_display = ["name", "adapter_type", "enabled", "base_url"]
    list_editable = ["enabled"]
    list_filter = ["enabled", "adapter_type"]


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "job_query", "level", "status", "total_jobs_found", "created_at"]
    list_filter = ["status", "level"]
    search_fields = ["title", "job_query", "user__email"]


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ["__str__", "source", "session", "posted_at"]
    list_filter = ["source"]


@admin.register(JobMatch)
class JobMatchAdmin(admin.ModelAdmin):
    list_display = ["job_posting", "match_score", "ranked_position"]
    ordering = ["-match_score"]


@admin.register(CrawlLog)
class CrawlLogAdmin(admin.ModelAdmin):
    list_display = ["source", "session", "status", "jobs_found", "run_at"]
    list_filter = ["status", "source"]


@admin.register(CvProfile)
class CvProfileAdmin(admin.ModelAdmin):
    list_display = ["session", "created_at"]
