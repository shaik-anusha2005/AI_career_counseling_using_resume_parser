from django.core.management.base import BaseCommand
from myapp.models import JobRole

class Command(BaseCommand):
    help = "Seeds the JobRole table with default roles"

    def handle(self, *args, **kwargs):
        roles = [
            "Teacher", "News Reporter", "Worker", "Lawyer",
            "Designer", "Doctor", "Engineer", "Software Engineer",
            "Data Analyst", "HR Manager", "Marketing Specialist"
        ]

        for role in roles:
            obj, created = JobRole.objects.get_or_create(name=role)
            if created:
                self.stdout.write(self.style.SUCCESS(f"✅ Created role: {role}"))
            else:
                self.stdout.write(self.style.WARNING(f"⚠️ Role already exists: {role}"))

        self.stdout.write(self.style.SUCCESS("🎉 Job roles seeding completed!"))
