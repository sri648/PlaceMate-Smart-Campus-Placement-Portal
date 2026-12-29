from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def is_student(user):
    return user.is_authenticated and user.groups.filter(name="student").exists()


def is_company(user):
    return user.is_authenticated and user.groups.filter(name="company").exists()


def student_required(view_func):
    @login_required(login_url="login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_student(request.user):
            messages.error(request, "Student access required.")
            return redirect("home")
        return view_func(request, *args, **kwargs)

    return wrapper


def company_required(view_func):
    @login_required(login_url="login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_company(request.user):
            messages.error(request, "Company access required.")
            return redirect("home")
        return view_func(request, *args, **kwargs)

    return wrapper


def company_or_admin_required(view_func):
    @login_required(login_url="login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not (request.user.is_staff or is_company(request.user)):
            messages.error(request, "Company or admin access required.")
            return redirect("home")
        return view_func(request, *args, **kwargs)

    return wrapper

from django.contrib.auth.decorators import user_passes_test


def is_officer(user):
    return (
        user.is_authenticated
        and (
            user.groups.filter(name="officer").exists()
            or user.is_staff
        )
    )


def officer_required(view_func):
    return user_passes_test(
        is_officer,
        login_url="login"
    )(view_func)