from django.contrib import admin
from .models import (
    Skill,
    StudentProfile,
    CompanyProfile,
    Job,
    JobApplication,
    Placement,
)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("id", "skill_name")
    search_fields = ("skill_name",)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("register_number", "user", "department", "graduation_year", "cgpa")
    search_fields = ("register_number", "user__username", "user__email")
    list_filter = ("department", "graduation_year")
    filter_horizontal = ("skills",)


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ("company_name", "industry", "location", "contact_email")
    search_fields = ("company_name", "industry", "contact_email")
    list_filter = ("industry",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("job_title", "company", "required_cgpa", "salary_package", "application_deadline", "is_active")
    search_fields = ("job_title", "company__company_name")
    list_filter = ("is_active", "location")
    filter_horizontal = ("required_skills",)


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "job", "status", "applied_at")
    search_fields = ("student__register_number", "job__job_title")
    list_filter = ("status", "applied_at")


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ("application", "offer_date", "salary_package", "offer_status")
    search_fields = ("application__student__register_number", "application__job__job_title")
    list_filter = ("offer_status", "offer_date")
