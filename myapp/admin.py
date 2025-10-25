from django.contrib import admin
from .models import Resume, JobRole, JobDescription


@admin.register(JobRole)
class JobRoleAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(JobDescription)
class JobDescriptionAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "role", "created_at")  # ✅ show created_at
    search_fields = ("title", "description")
    list_filter = ("role", "created_at")


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "match_score", "role", "uploaded_at", "user")
    search_fields = ("name", "email", "phone", "skills", "user__username")
    list_filter = ("uploaded_at", "user", "role")
    ordering = ("-uploaded_at",)
