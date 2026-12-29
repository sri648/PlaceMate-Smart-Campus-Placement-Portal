
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import (
    company_or_admin_required,
    company_required,
    officer_required,
    is_company,
    is_student,
    is_officer,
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

from .models import (
    ApplicationStatusHistory,
    CompanyProfile,
    Job,
    JobApplication,
    Placement,
    StudentProfile,
)


# =========================================================
# HOME PAGE
# =========================================================

def home(request):
    jobs = (
        Job.objects.filter(is_active=True)
        .select_related("company")
        .prefetch_related("required_skills")
        .order_by("-created_at")[:6]
    )

    context = {
        "jobs": jobs,
        "total_jobs": Job.objects.filter(is_active=True).count(),
        "total_companies": CompanyProfile.objects.count(),
        "total_students": StudentProfile.objects.count(),
        "total_placements": Placement.objects.filter(
            offer_status=Placement.OfferStatus.ACCEPTED
        ).count(),
    }

    return render(request, "core/home.html", context)


# =========================================================
# REGISTER
# =========================================================

def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            name = form.cleaned_data["name"].strip()
            role = form.cleaned_data["role"]

            if role not in ("student", "company"):
                messages.error(request, "Invalid registration role.")
                return redirect("register")

            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=email,
                        email=email,
                        password=form.cleaned_data["password"],
                        first_name=name,
                    )

                    group, _ = Group.objects.get_or_create(name=role)
                    user.groups.add(group)

                messages.success(
                    request,
                    "Registration successful. Please log in."
                )
                return redirect("login")

            except IntegrityError:
                form.add_error("email", "This email is already registered.")

        messages.error(request, "Please correct the errors below.")
    else:
        form = RegisterForm()

    return render(request, "core/register.html", {"form": form})


# =========================================================
# LOGIN
# =========================================================

def login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            password = form.cleaned_data["password"]
            role = form.cleaned_data["role"]

            user = authenticate(
                request,
                username=email,
                password=password,
            )

            role_ok = False

            if user:
                if role == "admin":
                    role_ok = user.is_staff

                elif role == "officer":
                    role_ok = (
                        user.groups.filter(name="officer").exists()
                        or user.is_staff
                    )

                elif role == "student":
                    role_ok = is_student(user)

                elif role == "company":
                    role_ok = is_company(user)

            if user and role_ok:
                auth_login(request, user)
                messages.success(
                    request,
                    f"Welcome, {user.first_name or user.username}!"
                )
                return redirect("dashboard")

            messages.error(
                request,
                "Invalid email, password or selected account role."
            )

    else:
        form = LoginForm()

    return render(request, "core/login.html", {"form": form})


# =========================================================
# LOGOUT
# =========================================================

@require_POST
def logout(request):
    auth_logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")


# =========================================================
# DASHBOARD REDIRECTION
# =========================================================

@login_required(login_url="login")
def dashboard(request):

    if is_officer(request.user):
        return redirect("officer_dashboard")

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

    messages.error(request, "Your account does not have a valid portal role.")
    return redirect("home")


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@student_required
def student_dashboard(request):

    profile = getattr(request.user, "student_profile", None)

    if not profile:
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    applications = (
        profile.applications
        .select_related("job", "job__company")
        .order_by("-applied_at")
    )

    eligible_jobs = (
        Job.objects.filter(
            is_active=True,
            application_deadline__gte=timezone.localdate(),
            required_cgpa__lte=profile.cgpa,
        )
        .exclude(applications__student=profile)
        .select_related("company")
        .order_by("application_deadline")
    )

    total_applications = applications.count()

    accepted_offers = Placement.objects.filter(
        application__student=profile,
        offer_status=Placement.OfferStatus.ACCEPTED,
    ).count()

    # Calculate profile completion from actual profile fields.
    profile_fields = [
        profile.register_number,
        profile.department,
        profile.graduation_year,
        profile.cgpa,
        profile.phone_number,
        profile.resume,
    ]

    completed_fields = sum(bool(value) for value in profile_fields)

    if profile.skills.exists():
        completed_fields += 1

    profile_strength = round((completed_fields / 7) * 100)

    context = {
        "profile": profile,
        "applications": applications,
        "eligible_jobs": eligible_jobs,
        "total_applications": total_applications,
        "eligible_jobs_count": eligible_jobs.count(),
        "accepted_offers": accepted_offers,
        "profile_strength": profile_strength,
    }

    return render(request, "core/student_dashboard.html", context)


# =========================================================
# COMPANY DASHBOARD
# =========================================================

@company_required
def company_dashboard(request):

    profile = getattr(request.user, "company_profile", None)

    if not profile:
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    jobs = profile.jobs.order_by("-created_at")

    applications = JobApplication.objects.filter(
        job__company=profile
    )

    context = {
        "profile": profile,
        "jobs": jobs,
        "total_jobs": jobs.count(),
        "active_jobs": jobs.filter(is_active=True).count(),
        "total_applications": applications.count(),
        "shortlisted": applications.filter(
            status=JobApplication.ApplicationStatus.SHORTLISTED
        ).count(),
        "selected": applications.filter(
            status=JobApplication.ApplicationStatus.SELECTED
        ).count(),
    }

    return render(request, "core/company_dashboard.html", context)


# =========================================================
# OFFICER DASHBOARD
# =========================================================

@officer_required
def officer_dashboard(request):

    total_students = StudentProfile.objects.count()
    total_companies = CompanyProfile.objects.count()
    total_jobs = Job.objects.count()
    total_applications = JobApplication.objects.count()

    total_placements = Placement.objects.filter(
        offer_status=Placement.OfferStatus.ACCEPTED
    ).count()

    recent_applications = (
        JobApplication.objects
        .select_related(
            "student",
            "student__user",
            "job",
            "job__company",
        )
        .order_by("-applied_at")[:8]
    )

    context = {
        "total_students": total_students,
        "total_companies": total_companies,
        "total_jobs": total_jobs,
        "total_applications": total_applications,
        "total_placements": total_placements,
        "recent_applications": recent_applications,
    }

    return render(request, "core/officer_dashboard.html", context)


# =========================================================
# OFFICER APPLICATION MANAGEMENT
# =========================================================

@officer_required
def officer_applications(request):

    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    applications = (
        JobApplication.objects
        .select_related(
            "student",
            "student__user",
            "job",
            "job__company",
        )
        .order_by("-applied_at")
    )

    valid_statuses = dict(JobApplication.ApplicationStatus.choices)

    if status in valid_statuses:
        applications = applications.filter(status=status)

    if q:
        applications = applications.filter(
            Q(student__user__first_name__icontains=q)
            | Q(student__register_number__icontains=q)
            | Q(job__job_title__icontains=q)
            | Q(job__company__company_name__icontains=q)
        )

    context = {
        "applications": applications,
        "selected_status": status,
        "q": q,
        "status_choices": JobApplication.ApplicationStatus.choices,
    }

    return render(request, "core/officer_applications.html", context)


# =========================================================
# OFFICER PLACEMENT MANAGEMENT
# =========================================================

@officer_required
def officer_placements(request):

    placements = (
        Placement.objects
        .select_related(
            "application",
            "application__student",
            "application__student__user",
            "application__job",
            "application__job__company",
        )
        .order_by("-offer_date")
    )

    context = {
        "placements": placements,
        "total_placements": placements.count(),
        "accepted_count": placements.filter(
            offer_status=Placement.OfferStatus.ACCEPTED
        ).count(),
        "pending_count": placements.filter(
            offer_status=Placement.OfferStatus.OFFERED
        ).count(),
        "declined_count": placements.filter(
            offer_status=Placement.OfferStatus.DECLINED
        ).count(),
    }

    return render(request, "core/officer_placements.html", context)


# =========================================================
# OFFICER REPORTS
# =========================================================

@officer_required
def officer_reports(request):

    total_students = StudentProfile.objects.count()

    accepted_student_ids = Placement.objects.filter(
        offer_status=Placement.OfferStatus.ACCEPTED
    ).values_list("application__student_id", flat=True).distinct()

    placed_students = StudentProfile.objects.filter(
        id__in=accepted_student_ids
    ).count()

    unplaced_students = max(total_students - placed_students, 0)

    placement_percentage = (
        round((placed_students / total_students) * 100, 2)
        if total_students else 0
    )

    department_reports = (
        StudentProfile.objects
        .values("department")
        .annotate(
            student_count=Count("id"),
            placed_count=Count(
                "id",
                filter=Q(id__in=accepted_student_ids),
                distinct=True,
            ),
        )
        .order_by("department")
    )

    context = {
        "total_students": total_students,
        "placed_students": placed_students,
        "unplaced_students": unplaced_students,
        "placement_percentage": placement_percentage,
        "department_reports": department_reports,
        "total_companies": CompanyProfile.objects.count(),
        "total_jobs": Job.objects.count(),
        "total_applications": JobApplication.objects.count(),
    }

    return render(request, "core/officer_reports.html", context)


# =========================================================
# STUDENT PROFILE EDIT
# =========================================================

@student_required
def student_profile_edit(request):

    profile = getattr(request.user, "student_profile", None)

    if request.method == "POST":
        form = StudentProfileForm(
            request.POST,
            request.FILES,
            instance=profile,
        )

        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            form.save_m2m()

            messages.success(request, "Student profile saved successfully.")
            return redirect("student_dashboard")

        messages.error(request, "Please correct the errors below.")

    else:
        form = StudentProfileForm(instance=profile)

    return render(
        request,
        "core/student_profile_form.html",
        {"form": form},
    )


# =========================================================
# COMPANY PROFILE EDIT
# =========================================================

@company_required
def company_profile_edit(request):

    profile = getattr(request.user, "company_profile", None)

    if request.method == "POST":
        form = CompanyProfileForm(request.POST, instance=profile)

        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()

            messages.success(request, "Company profile saved successfully.")
            return redirect("company_dashboard")

        messages.error(request, "Please correct the errors below.")

    else:
        form = CompanyProfileForm(instance=profile)

    return render(
        request,
        "core/company_profile_form.html",
        {"form": form},
    )


# =========================================================
# STUDENT DIRECTORY
# =========================================================

@company_or_admin_required
def student_list(request):

    students = (
        StudentProfile.objects
        .select_related("user")
        .prefetch_related("skills")
        .annotate(application_count=Count("applications"))
        .order_by("register_number")
    )

    return render(request, "core/students.html", {"students": students})


# =========================================================
# COMPANY DIRECTORY
# =========================================================

@login_required(login_url="login")
def company_list(request):

    companies = (
        CompanyProfile.objects
        .select_related("user")
        .annotate(job_count=Count("jobs"))
        .order_by("company_name")
    )

    return render(request, "core/companies.html", {"companies": companies})


# =========================================================
# JOB LIST AND SEARCH
# =========================================================

def job_list(request):

    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()

    jobs = (
        Job.objects
        .filter(is_active=True)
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
        {
            "jobs": jobs,
            "q": q,
            "location": location,
        },
    )


# =========================================================
# JOB DETAIL
# =========================================================

def job_detail(request, job_id):

    job = get_object_or_404(
        Job.objects
        .select_related("company")
        .prefetch_related("required_skills"),
        id=job_id,
    )

    already_applied = False
    can_apply = False

    if request.user.is_authenticated and is_student(request.user):
        profile = getattr(request.user, "student_profile", None)

        if profile:
            already_applied = JobApplication.objects.filter(
                student=profile,
                job=job,
            ).exists()

            student_skill_ids = set(
                profile.skills.values_list("id", flat=True)
            )

            required_skill_ids = set(
                job.required_skills.values_list("id", flat=True)
            )

            skills_match = required_skill_ids.issubset(student_skill_ids)

            can_apply = (
                not already_applied
                and job.is_active
                and job.application_deadline >= timezone.localdate()
                and profile.cgpa >= job.required_cgpa
                and skills_match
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


# =========================================================
# CREATE JOB
# =========================================================

@company_required
def job_create(request):

    profile = getattr(request.user, "company_profile", None)

    if not profile:
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    if request.method == "POST":
        form = JobForm(request.POST)

        if form.is_valid():
            job = form.save(commit=False)
            job.company = profile
            job.save()
            form.save_m2m()

            messages.success(request, "Job posted successfully.")
            return redirect("job_detail", job_id=job.id)

        messages.error(request, "Please correct the errors below.")

    else:
        form = JobForm()

    return render(request, "core/job_form.html", {"form": form})


# =========================================================
# APPLY FOR JOB
# =========================================================

@require_POST
@student_required
def job_apply(request, job_id):

    profile = getattr(request.user, "student_profile", None)

    if not profile:
        messages.info(request, "Please complete your student profile.")
        return redirect("student_profile_edit")

    job = get_object_or_404(Job, id=job_id)

    if not job.is_active:
        messages.error(request, "This job is no longer active.")
        return redirect("job_detail", job_id=job.id)

    if job.application_deadline < timezone.localdate():
        messages.error(request, "The application deadline has passed.")
        return redirect("job_detail", job_id=job.id)

    if profile.cgpa < job.required_cgpa:
        messages.error(request, "Your CGPA does not meet the requirement.")
        return redirect("job_detail", job_id=job.id)

    required_skills = set(job.required_skills.values_list("id", flat=True))
    student_skills = set(profile.skills.values_list("id", flat=True))

    if not required_skills.issubset(student_skills):
        messages.error(request, "Your skills do not meet this job's requirements.")
        return redirect("job_detail", job_id=job.id)

    try:
        with transaction.atomic():
            application = JobApplication.objects.create(
                student=profile,
                job=job,
            )

            ApplicationStatusHistory.objects.create(
                application=application,
                old_status="",
                new_status=application.status,
                changed_by=request.user,
                remarks="Application submitted.",
            )

        messages.success(request, "Application submitted successfully.")

    except IntegrityError:
        messages.error(request, "You have already applied for this job.")

    return redirect("job_detail", job_id=job.id)


# =========================================================
# COMPANY APPLICANT LIST
# =========================================================

@company_required
def applicant_list(request, job_id):

    profile = getattr(request.user, "company_profile", None)

    if not profile:
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    job = get_object_or_404(Job, id=job_id, company=profile)

    applications = (
        job.applications
        .select_related("student", "student__user")
        .prefetch_related("student__skills")
        .order_by("-applied_at")
    )

    return render(
        request,
        "core/applicant_list.html",
        {
            "job": job,
            "applications": applications,
        },
    )


# =========================================================
# ALLOWED STATUS TRANSITIONS
# =========================================================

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


# =========================================================
# APPLICATION ACCESS CHECK
# =========================================================

def _can_view_application(user, application):

    if is_officer(user):
        return True

    if (
        is_student(user)
        and application.student.user_id == user.id
    ):
        return True

    if (
        is_company(user)
        and application.job.company.user_id == user.id
    ):
        return True

    return False


# =========================================================
# APPLICATION STATUS PAGE
# =========================================================

@login_required(login_url="login")
def application_status(request, application_id):

    application = get_object_or_404(
        JobApplication.objects.select_related(
            "job",
            "job__company",
            "student",
            "student__user",
        ),
        id=application_id,
    )

    if not _can_view_application(request.user, application):
        messages.error(request, "You do not have permission to view this application.")
        return redirect("dashboard")

    history = application.status_history.select_related(
        "changed_by"
    ).order_by("changed_at")

    placement = getattr(application, "placement", None)

    can_update = (
        is_officer(request.user)
        or (
            is_company(request.user)
            and application.job.company.user_id == request.user.id
        )
    )

    status_form = ApplicationStatusForm() if can_update else None

    offer_form = None

    if (
        is_student(request.user)
        and application.student.user_id == request.user.id
        and placement
        and placement.offer_status == Placement.OfferStatus.OFFERED
    ):
        offer_form = OfferResponseForm()

    return render(
        request,
        "core/application_status.html",
        {
            "application": application,
            "history": history,
            "placement": placement,
            "status_form": status_form,
            "offer_form": offer_form,
        },
    )


# =========================================================
# APPLICATION STATUS JSON DATA
# =========================================================

@login_required(login_url="login")
def application_status_data(request, application_id):

    application = get_object_or_404(
        JobApplication.objects.select_related(
            "job__company",
            "student",
        ),
        id=application_id,
    )

    if not _can_view_application(request.user, application):
        return JsonResponse({"error": "Forbidden"}, status=403)

    placement = getattr(application, "placement", None)

    history = list(
        application.status_history.order_by("changed_at").values(
            "old_status",
            "new_status",
            "remarks",
            "changed_at",
        )
    )

    return JsonResponse({
        "status": application.status,
        "offer_status": placement.offer_status if placement else None,
        "history": history,
    })


# =========================================================
# UPDATE APPLICATION STATUS
# =========================================================

@require_POST
@login_required(login_url="login")
def application_update(request, application_id):

    application = get_object_or_404(
        JobApplication.objects.select_related("job", "job__company"),
        id=application_id,
    )

    company_owner = (
        is_company(request.user)
        and application.job.company.user_id == request.user.id
    )

    officer_user = is_officer(request.user)

    if not (company_owner or officer_user):
        messages.error(request, "You do not have permission to update this application.")
        return redirect("dashboard")

    form = ApplicationStatusForm(request.POST)

    if not form.is_valid():
        messages.error(request, "Please provide a valid status.")
        return redirect("application_status", application_id=application.id)

    new_status = form.cleaned_data["status"]
    remarks = form.cleaned_data["remarks"].strip()

    with transaction.atomic():
        application = JobApplication.objects.select_for_update().get(
            id=application_id
        )

        allowed = ALLOWED_STATUS_TRANSITIONS.get(application.status, set())

        if new_status not in allowed:
            messages.error(
                request,
                f"Cannot change status from {application.status} to {new_status}.",
            )
            return redirect("application_status", application_id=application.id)

        old_status = application.status

        application.status = new_status
        application.remarks = remarks
        application.save()

        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            changed_by=request.user,
            remarks=remarks,
        )

        if new_status == JobApplication.ApplicationStatus.SELECTED:
            Placement.objects.get_or_create(
                application=application,
                defaults={
                    "salary_package": application.job.salary_package,
                },
            )

    messages.success(request, f"Application status updated to {new_status}.")
    return redirect("application_status", application_id=application.id)


# =========================================================
# STUDENT ACCEPTS OR DECLINES OFFER
# =========================================================

@require_POST
@student_required
def offer_respond(request, application_id):

    profile = getattr(request.user, "student_profile", None)

    if not profile:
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
            student=profile,
        )

        placement = Placement.objects.select_for_update().filter(
            application=application
        ).first()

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


# =========================================================
# EDIT JOB
# =========================================================

@company_required
def job_edit(request, job_id):

    profile = getattr(request.user, "company_profile", None)

    if not profile:
        messages.info(request, "Please complete your company profile.")
        return redirect("company_profile_edit")

    job = get_object_or_404(Job, id=job_id, company=profile)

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
