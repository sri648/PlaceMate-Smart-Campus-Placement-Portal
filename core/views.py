from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import (
    company_or_admin_required,
    company_required,
    is_company,
    is_student,
    student_required,
)
from .forms import (
    ApplicationStatusForm,
    CompanyProfileForm,
    JobForm,
    LoginForm,
    OfferResponseForm,
    RegisterForm,
    StudentProfileForm,
)
from .models import CompanyProfile, Job, JobApplication, Placement, StudentProfile


def home(request):
    return render(request, "core/home.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            name = form.cleaned_data["name"].strip()
            role = form.cleaned_data["role"]
            password = form.cleaned_data["password"]

            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=name,
            )
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)

            messages.success(request, "Registration successful. Please log in.")
            return redirect("login")
        messages.error(request, "Please correct the errors below.")
    else:
        form = RegisterForm()

    return render(request, "core/register.html", {"form": form})


def login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            password = form.cleaned_data["password"]
            role = form.cleaned_data["role"]

            user = authenticate(request, username=email, password=password)
            if user is not None:
                role_ok = (
                    (role == "admin" and user.is_staff)
                    or (role == "student" and user.groups.filter(name="student").exists())
                    or (role == "company" and user.groups.filter(name="company").exists())
                )
                if role_ok:
                    auth_login(request, user)
                    messages.success(request, f"Welcome, {user.first_name or user.username}!")
                    return redirect("dashboard")
                messages.error(request, "Selected role does not match this account.")
            else:
                messages.error(request, "Invalid email or password.")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LoginForm()

    return render(request, "core/login.html", {"form": form})


@require_POST
def logout(request):
    auth_logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")


@login_required(login_url="login")
def dashboard(request):
    if request.user.is_staff:
        return redirect("student_list")
    if is_student(request.user):
        if not hasattr(request.user, "student_profile"):
            messages.info(request, "Please complete your student profile.")
            return redirect("student_profile_edit")
        return redirect("student_dashboard")
    if is_company(request.user):
        if not hasattr(request.user, "company_profile"):
            messages.info(request, "Please complete your company profile.")
            return redirect("company_profile_edit")
        return redirect("company_dashboard")
    return redirect("home")


@student_required
def student_dashboard(request):
    if not hasattr(request.user, "student_profile"):
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    profile = request.user.student_profile
    applications = profile.applications.select_related("job", "job__company").order_by("-applied_at")
    eligible_jobs = (
        Job.objects.filter(
            is_active=True,
            application_deadline__gte=timezone.localdate(),
            required_cgpa__lte=profile.cgpa,
        )
        .select_related("company")
        .order_by("application_deadline")
    )
    return render(
        request,
        "core/student_dashboard.html",
        {
            "profile": profile,
            "applications": applications,
            "eligible_jobs": eligible_jobs,
        },
    )


@company_required
def company_dashboard(request):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    profile = request.user.company_profile
    jobs = profile.jobs.order_by("-created_at")
    return render(
        request,
        "core/company_dashboard.html",
        {
            "profile": profile,
            "jobs": jobs,
        },
    )


@student_required
def student_profile_edit(request):
    profile = getattr(request.user, "student_profile", None)
    if request.method == "POST":
        form = StudentProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            form.save_m2m()
            messages.success(request, "Student profile saved.")
            return redirect("student_dashboard")
        messages.error(request, "Please correct the errors below.")
    else:
        form = StudentProfileForm(instance=profile)

    return render(request, "core/student_profile_form.html", {"form": form})


@company_required
def company_profile_edit(request):
    profile = getattr(request.user, "company_profile", None)
    if request.method == "POST":
        form = CompanyProfileForm(request.POST, instance=profile)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            messages.success(request, "Company profile saved.")
            return redirect("company_dashboard")
        messages.error(request, "Please correct the errors below.")
    else:
        form = CompanyProfileForm(instance=profile)

    return render(request, "core/company_profile_form.html", {"form": form})


@company_or_admin_required
def student_list(request):
    students = StudentProfile.objects.select_related("user").prefetch_related("skills").order_by("register_number")
    return render(request, "core/students.html", {"students": students})


@login_required(login_url="login")
def company_list(request):
    companies = CompanyProfile.objects.select_related("user").order_by("company_name")
    return render(request, "core/companies.html", {"companies": companies})


@login_required(login_url="login")
def job_list(request):
    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()

    jobs = (
        Job.objects.filter(is_active=True)
        .select_related("company")
        .prefetch_related("required_skills")
        .order_by("-created_at")
    )
    if q:
        jobs = jobs.filter(
            Q(job_title__icontains=q)
            | Q(job_description__icontains=q)
            | Q(company__company_name__icontains=q)
        )
    if location:
        jobs = jobs.filter(location__icontains=location)

    return render(
        request,
        "core/job_list.html",
        {"jobs": jobs, "q": q, "location": location},
    )


@login_required(login_url="login")
def job_detail(request, job_id):
    job = get_object_or_404(
        Job.objects.select_related("company").prefetch_related("required_skills"),
        id=job_id,
    )
    already_applied = False
    can_apply = False

    if is_student(request.user) and hasattr(request.user, "student_profile"):
        profile = request.user.student_profile
        already_applied = JobApplication.objects.filter(student=profile, job=job).exists()
        can_apply = (
            not already_applied
            and job.is_active
            and job.application_deadline >= timezone.localdate()
            and profile.cgpa >= job.required_cgpa
        )

    return render(
        request,
        "core/job_detail.html",
        {
            "job": job,
            "can_apply": can_apply,
            "already_applied": already_applied,
        },
    )


@company_required
def job_create(request):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.company = request.user.company_profile
            job.save()
            form.save_m2m()
            messages.success(request, "Job posted successfully.")
            return redirect("job_detail", job_id=job.id)
        messages.error(request, "Please correct the errors below.")
    else:
        form = JobForm()

    return render(request, "core/job_form.html", {"form": form})


@require_POST
@student_required
def job_apply(request, job_id):
    if not hasattr(request.user, "student_profile"):
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    job = get_object_or_404(Job, id=job_id)
    profile = request.user.student_profile

    if not job.is_active:
        messages.error(request, "This job is no longer active.")
    elif job.application_deadline < timezone.localdate():
        messages.error(request, "The application deadline has passed.")
    elif profile.cgpa < job.required_cgpa:
        messages.error(request, "Your CGPA does not meet the minimum requirement.")
    elif JobApplication.objects.filter(student=profile, job=job).exists():
        messages.error(request, "You have already applied for this job.")
    else:
        try:
            JobApplication.objects.create(student=profile, job=job)
            messages.success(request, "Application submitted successfully.")
        except IntegrityError:
            messages.error(request, "You have already applied for this job.")

    return redirect("job_detail", job_id=job.id)


@company_required
def applicant_list(request, job_id):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    job = get_object_or_404(Job, id=job_id, company=request.user.company_profile)
    applications = (
        job.applications.select_related("student", "student__user")
        .prefetch_related("student__skills")
        .order_by("-applied_at")
    )
    return render(
        request,
        "core/applicant_list.html",
        {"job": job, "applications": applications},
    )


ALLOWED_STATUS_TRANSITIONS = {
    JobApplication.ApplicationStatus.APPLIED: {
        JobApplication.ApplicationStatus.SHORTLISTED,
        JobApplication.ApplicationStatus.REJECTED,
    },
    JobApplication.ApplicationStatus.SHORTLISTED: {
        JobApplication.ApplicationStatus.INTERVIEW,
        JobApplication.ApplicationStatus.REJECTED,
    },
    JobApplication.ApplicationStatus.INTERVIEW: {
        JobApplication.ApplicationStatus.SELECTED,
        JobApplication.ApplicationStatus.REJECTED,
    },
    JobApplication.ApplicationStatus.SELECTED: set(),
    JobApplication.ApplicationStatus.REJECTED: set(),
}


def _can_view_application(user, application):
    if user.is_staff:
        return True
    if is_student(user) and application.student.user_id == user.id:
        return True
    if is_company(user) and application.job.company.user_id == user.id:
        return True
    return False


@login_required(login_url="login")
def application_status(request, application_id):
    application = get_object_or_404(
        JobApplication.objects.select_related("job", "job__company", "student", "student__user"),
        id=application_id,
    )
    if not _can_view_application(request.user, application):
        messages.error(request, "You do not have permission to view this application.")
        return redirect("dashboard")

    placement = getattr(application, "placement", None)
    history = []
    return render(
        request,
        "core/application_status.html",
        {
            "application": application,
            "history": history,
            "placement": placement,
        },
    )


@login_required(login_url="login")
def application_status_data(request, application_id):
    application = get_object_or_404(
        JobApplication.objects.select_related("job__company", "student"),
        id=application_id,
    )
    if not _can_view_application(request.user, application):
        return JsonResponse({"error": "Forbidden"}, status=403)

    placement = getattr(application, "placement", None)
    return JsonResponse(
        {
            "status": application.status,
            "offer_status": placement.offer_status if placement else None,
        }
    )


@require_POST
@company_required
def application_update(request, application_id):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    form = ApplicationStatusForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid status update data.")
        return redirect("application_status", application_id=application_id)

    new_status = form.cleaned_data["status"]
    remarks = form.cleaned_data["remarks"].strip()

    with transaction.atomic():
        application = get_object_or_404(
            JobApplication.objects.select_for_update().select_related("job", "job__company"),
            id=application_id,
            job__company=request.user.company_profile,
        )
        allowed = ALLOWED_STATUS_TRANSITIONS.get(application.status, set())
        if new_status not in allowed:
            messages.error(
                request,
                f"Cannot change status from {application.status} to {new_status}.",
            )
            return redirect("application_status", application_id=application.id)

        application.status = new_status
        application.remarks = remarks
        application.save()

        if new_status == JobApplication.ApplicationStatus.SELECTED:
            Placement.objects.get_or_create(
                application=application,
                defaults={"salary_package": application.job.salary_package},
            )

    messages.success(request, f"Application status updated to {new_status}.")
    return redirect("application_status", application_id=application.id)


@require_POST
@student_required
def offer_respond(request, application_id):
    if not hasattr(request.user, "student_profile"):
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    form = OfferResponseForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid offer response.")
        return redirect("application_status", application_id=application_id)

    new_offer_status = form.cleaned_data["offer_status"]

    with transaction.atomic():
        application = get_object_or_404(
            JobApplication.objects.select_for_update(),
            id=application_id,
            student=request.user.student_profile,
        )
        placement = (
            Placement.objects.select_for_update()
            .filter(application=application)
            .first()
        )
        if placement is None:
            messages.error(request, "No placement offer exists for this application.")
            return redirect("application_status", application_id=application.id)

        if placement.offer_status != Placement.OfferStatus.OFFERED:
            messages.error(request, "This offer has already been responded to.")
            return redirect("application_status", application_id=application.id)

        placement.offer_status = new_offer_status
        placement.save()

    messages.success(request, f"Offer {new_offer_status.lower()}.")
    return redirect("application_status", application_id=application.id)


@company_required
def job_edit(request, job_id):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    job = get_object_or_404(Job, id=job_id, company=request.user.company_profile)
    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Job updated successfully.")
            return redirect("job_detail", job_id=job.id)
        messages.error(request, "Please correct the errors below.")
    else:
        form = JobForm(instance=job)

    return render(request, "core/job_form.html", {"form": form})


@require_POST
@student_required
def job_apply(request, job_id):
    if not hasattr(request.user, "student_profile"):
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    job = get_object_or_404(Job, id=job_id)
    profile = request.user.student_profile

    if not job.is_active:
        messages.error(request, "This job is no longer active.")
    elif job.application_deadline < timezone.localdate():
        messages.error(request, "The application deadline has passed.")
    elif profile.cgpa < job.required_cgpa:
        messages.error(request, "Your CGPA does not meet the minimum requirement.")
    elif JobApplication.objects.filter(student=profile, job=job).exists():
        messages.error(request, "You have already applied for this job.")
    else:
        try:
            JobApplication.objects.create(student=profile, job=job)
            messages.success(request, "Application submitted successfully.")
        except IntegrityError:
            messages.error(request, "You have already applied for this job.")

    return redirect("job_detail", job_id=job.id)


@company_required
def applicant_list(request, job_id):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    job = get_object_or_404(Job, id=job_id, company=request.user.company_profile)
    applications = (
        job.applications.select_related("student", "student__user")
        .prefetch_related("student__skills")
        .order_by("-applied_at")
    )
    return render(
        request,
        "core/applicant_list.html",
        {"job": job, "applications": applications},
    )


ALLOWED_STATUS_TRANSITIONS = {
    JobApplication.ApplicationStatus.APPLIED: {
        JobApplication.ApplicationStatus.SHORTLISTED,
        JobApplication.ApplicationStatus.REJECTED,
    },
    JobApplication.ApplicationStatus.SHORTLISTED: {
        JobApplication.ApplicationStatus.INTERVIEW,
        JobApplication.ApplicationStatus.REJECTED,
    },
    JobApplication.ApplicationStatus.INTERVIEW: {
        JobApplication.ApplicationStatus.SELECTED,
        JobApplication.ApplicationStatus.REJECTED,
    },
    JobApplication.ApplicationStatus.SELECTED: set(),
    JobApplication.ApplicationStatus.REJECTED: set(),
}


def _can_view_application(user, application):
    if user.is_staff:
        return True
    if is_student(user) and application.student.user_id == user.id:
        return True
    if is_company(user) and application.job.company.user_id == user.id:
        return True
    return False


@login_required(login_url="login")
def application_status(request, application_id):
    application = get_object_or_404(
        JobApplication.objects.select_related("job", "job__company", "student", "student__user"),
        id=application_id,
    )
    if not _can_view_application(request.user, application):
        messages.error(request, "You do not have permission to view this application.")
        return redirect("dashboard")

    placement = getattr(application, "placement", None)
    history = []
    return render(
        request,
        "core/application_status.html",
        {
            "application": application,
            "history": history,
            "placement": placement,
        },
    )


@login_required(login_url="login")
def application_status_data(request, application_id):
    application = get_object_or_404(
        JobApplication.objects.select_related("job__company", "student"),
        id=application_id,
    )
    if not _can_view_application(request.user, application):
        return JsonResponse({"error": "Forbidden"}, status=403)

    placement = getattr(application, "placement", None)
    return JsonResponse(
        {
            "status": application.status,
            "offer_status": placement.offer_status if placement else None,
        }
    )


@require_POST
@company_required
def application_update(request, application_id):
    if not hasattr(request.user, "company_profile"):
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    form = ApplicationStatusForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid status update data.")
        return redirect("application_status", application_id=application_id)

    new_status = form.cleaned_data["status"]
    remarks = form.cleaned_data["remarks"].strip()

    with transaction.atomic():
        application = get_object_or_404(
            JobApplication.objects.select_for_update().select_related("job", "job__company"),
            id=application_id,
            job__company=request.user.company_profile,
        )
        allowed = ALLOWED_STATUS_TRANSITIONS.get(application.status, set())
        if new_status not in allowed:
            messages.error(
                request,
                f"Cannot change status from {application.status} to {new_status}.",
            )
            return redirect("application_status", application_id=application.id)

        application.status = new_status
        application.remarks = remarks
        application.save()

        if new_status == JobApplication.ApplicationStatus.SELECTED:
            Placement.objects.get_or_create(
                application=application,
                defaults={"salary_package": application.job.salary_package},
            )

    messages.success(request, f"Application status updated to {new_status}.")
    return redirect("application_status", application_id=application.id)


@require_POST
@student_required
def offer_respond(request, application_id):
    if not hasattr(request.user, "student_profile"):
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    form = OfferResponseForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid offer response.")
        return redirect("application_status", application_id=application_id)

    new_offer_status = form.cleaned_data["offer_status"]

    with transaction.atomic():
        application = get_object_or_404(
            JobApplication.objects.select_for_update(),
            id=application_id,
            student=request.user.student_profile,
        )
        placement = (
            Placement.objects.select_for_update()
            .filter(application=application)
            .first()
        )
        if placement is None:
            messages.error(request, "No placement offer exists for this application.")
            return redirect("application_status", application_id=application.id)

        if placement.offer_status != Placement.OfferStatus.OFFERED:
            messages.error(request, "This offer has already been responded to.")
            return redirect("application_status", application_id=application.id)

        placement.offer_status = new_offer_status
        placement.save()

    messages.success(request, f"Offer {new_offer_status.lower()}.")
    return redirect("application_status", application_id=application.id)
