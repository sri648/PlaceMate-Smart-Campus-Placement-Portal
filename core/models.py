from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Skill(models.Model):
    skill_name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.skill_name


class StudentProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    register_number = models.CharField(max_length=20, unique=True)
    department = models.CharField(max_length=100)
    graduation_year = models.PositiveIntegerField()
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    phone_number = models.CharField(max_length=15)
    resume = models.FileField(upload_to="resumes/", blank=True, null=True)
    skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name="students",
    )

    def __str__(self):
        return self.register_number


class CompanyProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="company_profile",
    )
    company_name = models.CharField(max_length=200)
    industry = models.CharField(max_length=100)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    contact_email = models.EmailField()

    def __str__(self):
        return self.company_name


class Job(models.Model):
    company = models.ForeignKey(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    job_title = models.CharField(max_length=200)
    job_description = models.TextField()
    eligibility_criteria = models.TextField()
    required_cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    salary_package = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    location = models.CharField(max_length=200)
    application_deadline = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    required_skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name="jobs",
    )

    def __str__(self):
        return self.job_title


class JobApplication(models.Model):
    class ApplicationStatus(models.TextChoices):
        APPLIED = "Applied", "Applied"
        SHORTLISTED = "Shortlisted", "Shortlisted"
        INTERVIEW = "Interview", "Interview"
        SELECTED = "Selected", "Selected"
        REJECTED = "Rejected", "Rejected"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.APPLIED,
    )
    remarks = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "job"],
                name="unique_student_job_application",
            )
        ]

    def __str__(self):
        return f"{self.student} - {self.job}"


class Placement(models.Model):
    class OfferStatus(models.TextChoices):
        OFFERED = "Offered", "Offered"
        ACCEPTED = "Accepted", "Accepted"
        DECLINED = "Declined", "Declined"

    application = models.OneToOneField(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="placement",
    )
    offer_date = models.DateField(auto_now_add=True)
    salary_package = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    offer_status = models.CharField(
        max_length=20,
        choices=OfferStatus.choices,
        default=OfferStatus.OFFERED,
    )

    def __str__(self):
        return f"{self.application.student} - {self.application.job}"


class ApplicationStatusHistory(models.Model):
    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(
        max_length=20,
        choices=JobApplication.ApplicationStatus.choices,
    )
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="application_status_changes",
    )
    remarks = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at"]

    def __str__(self):
        return (
            f"{self.application} - "
            f"{self.old_status or 'Created'} → {self.new_status}"
        )