from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import CompanyProfile, Job, JobApplication, Placement, StudentProfile


def fake_render(request, template_name, context=None):
    return HttpResponse(template_name)


@override_settings(ROOT_URLCONF="core.urls")
class PlaceMateBackendTests(TestCase):
    def setUp(self):
        self.student_group, _ = Group.objects.get_or_create(name="student")
        self.company_group, _ = Group.objects.get_or_create(name="company")

    def _make_student(self, email="stu@example.com", cgpa="8.50", reg="REG001"):
        user = User.objects.create_user(
            username=email, email=email, password="Password123!", first_name="Student"
        )
        user.groups.add(self.student_group)
        profile = StudentProfile.objects.create(
            user=user,
            register_number=reg,
            department="CSE",
            graduation_year=2026,
            cgpa=Decimal(cgpa),
            phone_number="9999999999",
        )
        return user, profile

    def _make_company(self, email="comp@example.com", name="Acme Corp"):
        user = User.objects.create_user(
            username=email, email=email, password="Password123!", first_name=name
        )
        user.groups.add(self.company_group)
        profile = CompanyProfile.objects.create(
            user=user,
            company_name=name,
            industry="Software",
            location="Bengaluru",
            contact_email=email,
        )
        return user, profile

    def _make_job(self, company, title="Backend Dev", cgpa="7.00", days=10, active=True):
        return Job.objects.create(
            company=company,
            job_title=title,
            job_description="Build APIs",
            eligibility_criteria="B.Tech",
            required_cgpa=Decimal(cgpa),
            salary_package=Decimal("10.00"),
            location="Bengaluru",
            application_deadline=timezone.localdate() + timedelta(days=days),
            is_active=active,
        )

    @patch("core.views.render", side_effect=fake_render)
    def test_register_student_creates_user_and_group(self, _):
        resp = self.client.post(
            reverse("register"),
            {
                "role": "student",
                "name": "Yaadhish",
                "email": "YAADHISH@Example.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertRedirects(resp, reverse("login"), fetch_redirect_response=False)
        user = User.objects.get(username="yaadhish@example.com")
        self.assertEqual(user.first_name, "Yaadhish")
        self.assertTrue(user.groups.filter(name="student").exists())

    @patch("core.views.render", side_effect=fake_render)
    def test_register_company_creates_user_and_group(self, _):
        resp = self.client.post(
            reverse("register"),
            {
                "role": "company",
                "name": "TechCorp",
                "email": "hr@techcorp.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertRedirects(resp, reverse("login"), fetch_redirect_response=False)
        user = User.objects.get(username="hr@techcorp.com")
        self.assertTrue(user.groups.filter(name="company").exists())

    @patch("core.views.render", side_effect=fake_render)
    def test_register_duplicate_email_fails(self, _):
        User.objects.create_user(username="dup@example.com", password="Password123!")
        resp = self.client.post(
            reverse("register"),
            {
                "role": "student",
                "name": "Dup",
                "email": "dup@example.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(User.objects.filter(username="dup@example.com").count(), 1)

    @patch("core.views.render", side_effect=fake_render)
    def test_login_matching_role_and_logout_post_only(self, _):
        self._make_student("s1@example.com")
        resp = self.client.post(
            reverse("login"),
            {"email": "s1@example.com", "password": "Password123!", "role": "student"},
        )
        self.assertRedirects(resp, reverse("dashboard"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        resp_out = self.client.post(reverse("logout"))
        self.assertRedirects(resp_out, reverse("login"), fetch_redirect_response=False)

    @patch("core.views.render", side_effect=fake_render)
    def test_login_wrong_role_fails(self, _):
        self._make_student("s2@example.com")
        resp = self.client.post(
            reverse("login"),
            {"email": "s2@example.com", "password": "Password123!", "role": "company"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_dashboard_redirects_users_without_profile(self):
        stu = User.objects.create_user(username="noprof@example.com", password="Password123!")
        stu.groups.add(self.student_group)
        self.client.force_login(stu)
        self.assertRedirects(
            self.client.get(reverse("dashboard")),
            reverse("student_profile_edit"),
            fetch_redirect_response=False,
        )

        comp = User.objects.create_user(username="nocomp@example.com", password="Password123!")
        comp.groups.add(self.company_group)
        self.client.force_login(comp)
        self.assertRedirects(
            self.client.get(reverse("dashboard")),
            reverse("company_profile_edit"),
            fetch_redirect_response=False,
        )

    @patch("core.views.render", side_effect=fake_render)
    def test_student_profile_create_and_dashboard(self, mock_render):
        user = User.objects.create_user(username="newstu@example.com", password="Password123!")
        user.groups.add(self.student_group)
        self.client.force_login(user)

        resp = self.client.post(
            reverse("student_profile_edit"),
            {
                "register_number": "REG999",
                "department": "IT",
                "graduation_year": 2026,
                "cgpa": "8.75",
                "phone_number": "9876543210",
            },
        )
        self.assertRedirects(resp, reverse("student_dashboard"), fetch_redirect_response=False)
        self.assertTrue(StudentProfile.objects.filter(user=user).exists())

        self.client.get(reverse("student_dashboard"))
        ctx = mock_render.call_args[0][2]
        self.assertIn("profile", ctx)
        self.assertIn("applications", ctx)
        self.assertIn("eligible_jobs", ctx)

    @patch("core.views.render", side_effect=fake_render)
    def test_company_profile_create_and_dashboard(self, mock_render):
        user = User.objects.create_user(username="newcomp@example.com", password="Password123!")
        user.groups.add(self.company_group)
        self.client.force_login(user)

        resp = self.client.post(
            reverse("company_profile_edit"),
            {
                "company_name": "Beta Ltd",
                "industry": "FinTech",
                "location": "Chennai",
                "contact_email": "hr@beta.com",
            },
        )
        self.assertRedirects(resp, reverse("company_dashboard"), fetch_redirect_response=False)
        self.assertTrue(CompanyProfile.objects.filter(user=user).exists())

        self.client.get(reverse("company_dashboard"))
        ctx = mock_render.call_args[0][2]
        self.assertIn("profile", ctx)
        self.assertIn("jobs", ctx)

    @patch("core.views.render", side_effect=fake_render)
    def test_student_list_company_and_admin_only(self, _):
        stu_user, _ = self._make_student("stu_list@example.com", reg="REG101")
        comp_user, _ = self._make_company("comp_list@example.com")
        admin_user = User.objects.create_user(
            username="admin@example.com", password="Password123!", is_staff=True
        )

        self.client.force_login(stu_user)
        self.assertRedirects(
            self.client.get(reverse("student_list")),
            reverse("home"),
            fetch_redirect_response=False,
        )

        self.client.force_login(comp_user)
        self.assertEqual(self.client.get(reverse("student_list")).status_code, 200)

        self.client.force_login(admin_user)
        self.assertEqual(self.client.get(reverse("student_list")).status_code, 200)

    @patch("core.views.render", side_effect=fake_render)
    def test_job_create_edit_and_company_ownership(self, _):
        c1_user, c1 = self._make_company("c1@example.com", "C1")
        c2_user, _ = self._make_company("c2@example.com", "C2")

        self.client.force_login(c1_user)
        resp = self.client.post(
            reverse("job_create"),
            {
                "job_title": "Python Dev",
                "job_description": "Django work",
                "eligibility_criteria": "CS/IT",
                "required_cgpa": "7.50",
                "salary_package": "12.00",
                "location": "Hyderabad",
                "application_deadline": (timezone.localdate() + timedelta(days=5)).isoformat(),
                "is_active": True,
            },
        )
        job = Job.objects.get(job_title="Python Dev")
        self.assertRedirects(
            resp, reverse("job_detail", args=[job.id]), fetch_redirect_response=False
        )

        self.client.force_login(c2_user)
        self.assertEqual(self.client.get(reverse("job_edit", args=[job.id])).status_code, 404)

    @patch("core.views.render", side_effect=fake_render)
    def test_job_list_search_and_location_filter(self, mock_render):
        stu_user, _ = self._make_student("search@example.com", reg="REG102")
        _, comp = self._make_company("searchcomp@example.com")
        self._make_job(comp, title="Django Engineer")
        j2 = self._make_job(comp, title="Java Engineer")
        j2.location = "Mumbai"
        j2.save()

        self.client.force_login(stu_user)
        self.client.get(reverse("job_list"), {"q": "Django", "location": "Bengaluru"})
        ctx = mock_render.call_args[0][2]
        self.assertEqual(list(ctx["jobs"].values_list("job_title", flat=True)), ["Django Engineer"])
        self.assertEqual(ctx["q"], "Django")
        self.assertEqual(ctx["location"], "Bengaluru")

    def test_job_apply_success_and_duplicate_blocked(self):
        stu_user, stu = self._make_student("apply@example.com", cgpa="8.00", reg="REG103")
        _, comp = self._make_company("applycomp@example.com")
        job = self._make_job(comp, cgpa="7.50")

        self.client.force_login(stu_user)
        self.client.post(reverse("job_apply", args=[job.id]))
        self.assertEqual(JobApplication.objects.filter(student=stu, job=job).count(), 1)

        self.client.post(reverse("job_apply", args=[job.id]))
        self.assertEqual(JobApplication.objects.filter(student=stu, job=job).count(), 1)

    def test_job_apply_ineligible_cases_blocked(self):
        stu_user, stu = self._make_student("low@example.com", cgpa="6.00", reg="REG104")
        _, comp = self._make_company("lowcomp@example.com")
        low_cgpa_job = self._make_job(comp, title="High CGPA", cgpa="8.00")
        expired_job = self._make_job(comp, title="Expired", cgpa="5.00", days=-1)
        inactive_job = self._make_job(comp, title="Inactive", cgpa="5.00", active=False)

        self.client.force_login(stu_user)
        for job in (low_cgpa_job, expired_job, inactive_job):
            self.client.post(reverse("job_apply", args=[job.id]))
        self.assertEqual(JobApplication.objects.filter(student=stu).count(), 0)

    @patch("core.views.render", side_effect=fake_render)
    def test_applicant_list_company_ownership(self, _):
        c1_user, c1 = self._make_company("appc1@example.com", "AppC1")
        c2_user, _ = self._make_company("appc2@example.com", "AppC2")
        job = self._make_job(c1)

        self.client.force_login(c1_user)
        self.assertEqual(self.client.get(reverse("applicant_list", args=[job.id])).status_code, 200)

        self.client.force_login(c2_user)
        self.assertEqual(self.client.get(reverse("applicant_list", args=[job.id])).status_code, 404)

    def test_application_status_transitions_and_placement_created(self):
        _, stu = self._make_student("flow@example.com", reg="REG105")
        c_user, comp = self._make_company("flowcomp@example.com")
        job = self._make_job(comp)
        app = JobApplication.objects.create(student=stu, job=job)

        self.client.force_login(c_user)
        for next_status in ("Shortlisted", "Interview", "Selected"):
            self.client.post(
                reverse("application_update", args=[app.id]),
                {"status": next_status, "remarks": f"Moved to {next_status}"},
            )
            app.refresh_from_db()
            self.assertEqual(app.status, next_status)

        placement = Placement.objects.get(application=app)
        self.assertEqual(placement.salary_package, job.salary_package)
        self.assertEqual(placement.offer_status, Placement.OfferStatus.OFFERED)

    def test_application_status_invalid_skip_and_final_state_blocked(self):
        _, stu = self._make_student("badflow@example.com", reg="REG106")
        c_user, comp = self._make_company("badcomp@example.com")
        job = self._make_job(comp)
        app = JobApplication.objects.create(student=stu, job=job)

        self.client.force_login(c_user)
        self.client.post(reverse("application_update", args=[app.id]), {"status": "Selected"})
        app.refresh_from_db()
        self.assertEqual(app.status, JobApplication.ApplicationStatus.APPLIED)

        self.client.post(reverse("application_update", args=[app.id]), {"status": "Rejected"})
        self.client.post(reverse("application_update", args=[app.id]), {"status": "Shortlisted"})
        app.refresh_from_db()
        self.assertEqual(app.status, JobApplication.ApplicationStatus.REJECTED)

    def test_application_status_data_json_and_access_control(self):
        s1_user, s1 = self._make_student("json1@example.com", reg="REG107")
        s2_user, _ = self._make_student("json2@example.com", reg="REG108")
        _, comp = self._make_company("jsoncomp@example.com")
        job = self._make_job(comp)
        app = JobApplication.objects.create(
            student=s1, job=job, status=JobApplication.ApplicationStatus.SELECTED
        )
        Placement.objects.create(application=app, salary_package=job.salary_package)

        self.client.force_login(s1_user)
        resp = self.client.get(reverse("application_status_data", args=[app.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "Selected", "offer_status": "Offered"})

        self.client.force_login(s2_user)
        self.assertEqual(
            self.client.get(reverse("application_status_data", args=[app.id])).status_code, 403
        )

    def test_offer_respond_accept_once_only(self):
        s_user, stu = self._make_student("offer@example.com", reg="REG109")
        other_user, _ = self._make_student("other_offer@example.com", reg="REG110")
        _, comp = self._make_company("offercomp@example.com")
        job = self._make_job(comp)
        app = JobApplication.objects.create(
            student=stu, job=job, status=JobApplication.ApplicationStatus.SELECTED
        )
        placement = Placement.objects.create(application=app, salary_package=job.salary_package)

        self.client.force_login(other_user)
        self.assertEqual(
            self.client.post(
                reverse("offer_respond", args=[app.id]), {"offer_status": "Accepted"}
            ).status_code,
            404,
        )

        self.client.force_login(s_user)
        self.client.post(reverse("offer_respond", args=[app.id]), {"offer_status": "Accepted"})
        placement.refresh_from_db()
        self.assertEqual(placement.offer_status, Placement.OfferStatus.ACCEPTED)

        self.client.post(reverse("offer_respond", args=[app.id]), {"offer_status": "Declined"})
        placement.refresh_from_db()
        self.assertEqual(placement.offer_status, Placement.OfferStatus.ACCEPTED)

    @patch("core.views.render", side_effect=fake_render)
    def test_student_full_onboarding_flow(self, _):
        # 1. Register
        reg_resp = self.client.post(
            reverse("register"),
            {
                "role": "student",
                "name": "Asha",
                "email": "asha@example.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertRedirects(reg_resp, reverse("login"), fetch_redirect_response=False)

        # 2. Login -> dashboard
        login_resp = self.client.post(
            reverse("login"),
            {"email": "asha@example.com", "password": "Password123!", "role": "student"},
        )
        self.assertRedirects(login_resp, reverse("dashboard"), fetch_redirect_response=False)

        # 3. Dashboard without profile -> student_profile_edit
        dash_resp = self.client.get(reverse("dashboard"))
        self.assertRedirects(
            dash_resp, reverse("student_profile_edit"), fetch_redirect_response=False
        )

        # 4. Complete profile -> student_dashboard
        prof_resp = self.client.post(
            reverse("student_profile_edit"),
            {
                "register_number": "REG201",
                "department": "ECE",
                "graduation_year": 2026,
                "cgpa": "8.90",
                "phone_number": "9123456780",
            },
        )
        self.assertRedirects(
            prof_resp, reverse("student_dashboard"), fetch_redirect_response=False
        )

        # 5. Dashboard with profile -> student_dashboard (200)
        self.assertRedirects(
            self.client.get(reverse("dashboard")),
            reverse("student_dashboard"),
            fetch_redirect_response=False,
        )
        self.assertEqual(self.client.get(reverse("student_dashboard")).status_code, 200)

    @patch("core.views.render", side_effect=fake_render)
    def test_company_full_onboarding_flow(self, _):
        # 1. Register
        reg_resp = self.client.post(
            reverse("register"),
            {
                "role": "company",
                "name": "Initech",
                "email": "hr@initech.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertRedirects(reg_resp, reverse("login"), fetch_redirect_response=False)

        # 2. Login -> dashboard
        login_resp = self.client.post(
            reverse("login"),
            {"email": "hr@initech.com", "password": "Password123!", "role": "company"},
        )
        self.assertRedirects(login_resp, reverse("dashboard"), fetch_redirect_response=False)

        # 3. Dashboard without profile -> company_profile_edit
        dash_resp = self.client.get(reverse("dashboard"))
        self.assertRedirects(
            dash_resp, reverse("company_profile_edit"), fetch_redirect_response=False
        )

        # 4. Complete profile -> company_dashboard
        prof_resp = self.client.post(
            reverse("company_profile_edit"),
            {
                "company_name": "Initech",
                "industry": "Software",
                "location": "Pune",
                "contact_email": "hr@initech.com",
            },
        )
        self.assertRedirects(
            prof_resp, reverse("company_dashboard"), fetch_redirect_response=False
        )

        # 5. Dashboard with profile -> company_dashboard (200)
        self.assertRedirects(
            self.client.get(reverse("dashboard")),
            reverse("company_dashboard"),
            fetch_redirect_response=False,
        )
        self.assertEqual(self.client.get(reverse("company_dashboard")).status_code, 200)
