from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.db.models import Q


class UserProfile(models.Model):
    ROLE_ADMIN = "admin"
    ROLE_STUDENT = "student"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Admin"),
        (ROLE_STUDENT, "Student"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=120, default="")
    email = models.EmailField(unique=True, null=True, blank=True)
    department = models.CharField(max_length=50, default="Undeclared")
    year = models.IntegerField(default=1)
    skills = models.TextField(blank=True)

    def __str__(self):
        label = self.name or (self.user.username if self.user else "Student")
        return f"{label} ({self.department})"


class Company(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=120, default="Unknown")
    description = models.TextField()

    def __str__(self):
        return self.name


class Placement(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    role = models.CharField(max_length=100)
    lpa = models.FloatField()
    skills_required = models.TextField()
    deadline = models.DateField()

    def __str__(self):
        return f"{self.company.name} - {self.role}"


class Internship(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    role = models.CharField(max_length=100, default="Intern")
    duration = models.CharField(max_length=50)
    stipend = models.CharField(max_length=50)
    skills_required = models.TextField()

    def __str__(self):
        return f"{self.company.name} - {self.role}"


class AcademicCalendar(models.Model):
    event_name = models.CharField(max_length=100)
    date = models.DateField()
    event_type = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.event_name} ({self.date})"


class SEP(models.Model):
    CLASS_CHOICES = [
        (1, "Class 1"),
        (2, "Class 2"),
        (3, "Class 3"),
        (4, "Class 4"),
        (5, "Class 5"),
    ]
    
    title = models.CharField(max_length=150)
    description = models.TextField()
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    time = models.TimeField()
    venue = models.CharField(max_length=120)
    class_number = models.IntegerField(choices=CLASS_CHOICES, default=1)

    class Meta:
        ordering = ["start_date", "time"]

    def __str__(self):
        return f"SEP: {self.title} (Class {self.class_number}: {self.start_date} to {self.end_date})"

    def clean(self):
        if (
            self.start_date
            and self.end_date
            and TrainingSession.objects.filter(
                date__range=[self.start_date, self.end_date],
                time=self.time,
                venue=self.venue,
            ).exists()
        ):
            raise ValidationError("Schedule conflict: a training session already exists during this period.")


class TrainingSession(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()
    date = models.DateField()
    time = models.TimeField()
    trainer = models.CharField(max_length=120)
    venue = models.CharField(max_length=120)

    class Meta:
        ordering = ["date", "time"]

    def __str__(self):
        return f"Training: {self.title} ({self.date} {self.time})"

    def clean(self):
        if SEP.objects.filter(
            start_date__lte=self.date,
            end_date__gte=self.date,
            time=self.time,
            venue=self.venue,
        ).exists():
            raise ValidationError("Schedule conflict: an SEP event already exists at this time and venue.")


class Application(models.Model):
    STATUS_CHOICES = [
        ("Applied", "Applied"),
        ("Shortlisted", "Shortlisted"),
        ("Rejected", "Rejected"),
        ("Selected", "Selected"),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    placement = models.ForeignKey(Placement, on_delete=models.CASCADE, null=True, blank=True)
    internship = models.ForeignKey(Internship, on_delete=models.CASCADE, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Applied')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "placement"],
                condition=Q(placement__isnull=False),
                name="unique_student_placement_application",
            ),
            models.UniqueConstraint(
                fields=["student", "internship"],
                condition=Q(internship__isnull=False),
                name="unique_student_internship_application",
            ),
        ]

    def clean(self):
        if self.placement and self.internship:
            raise ValidationError("Application can target only one opportunity.")
        if not self.placement and not self.internship:
            raise ValidationError("Application must target a placement or internship.")

    def __str__(self):
        target = self.placement or self.internship
        return f"{self.student.name} -> {target}"

    @staticmethod
    def is_conflict(date):
        return AcademicCalendar.objects.filter(date=date).exists()


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)