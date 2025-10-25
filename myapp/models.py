from django.db import models
from django.contrib.auth.models import User


class JobRole(models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.name


class JobDescription(models.Model):
    role = models.ForeignKey(JobRole, on_delete=models.CASCADE, related_name="descriptions")
    title = models.CharField(max_length=255)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.role.name})"


class Resume(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=50, null=True, blank=True)
    skills = models.TextField(null=True, blank=True)   # comma-separated skills
    match_score = models.FloatField(default=0)
    role = models.ForeignKey(JobRole, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    # ✅ New fields
    missing_skills = models.TextField(null=True, blank=True)  # comma-separated missing skills
    file = models.FileField(upload_to="resumes/", null=True, blank=True)  # store uploaded file

    def __str__(self):
        return f"{self.name or 'Unnamed'} - {self.role or 'No Role'}"
