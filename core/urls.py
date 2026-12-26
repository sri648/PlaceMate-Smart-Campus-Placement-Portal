from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("student/dashboard/", views.student_dashboard, name="student_dashboard"),
    path("company/dashboard/", views.company_dashboard, name="company_dashboard"),
    path("student/profile/", views.student_profile_edit, name="student_profile_edit"),
    path("company/profile/", views.company_profile_edit, name="company_profile_edit"),
    path("students/", views.student_list, name="student_list"),
    path("companies/", views.company_list, name="company_list"),
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/new/", views.job_create, name="job_create"),
    path("jobs/<int:job_id>/", views.job_detail, name="job_detail"),
    path("jobs/<int:job_id>/edit/", views.job_edit, name="job_edit"),
    path("jobs/<int:job_id>/apply/", views.job_apply, name="job_apply"),
    path("jobs/<int:job_id>/applicants/", views.applicant_list, name="applicant_list"),
    path("applications/<int:application_id>/", views.application_status, name="application_status"),
    path("applications/<int:application_id>/data/", views.application_status_data, name="application_status_data"),
    path("applications/<int:application_id>/update/", views.application_update, name="application_update"),
    path("applications/<int:application_id>/offer/", views.offer_respond, name="offer_respond"),
]
