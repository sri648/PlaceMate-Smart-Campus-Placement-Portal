from django import forms
from django.contrib.auth.models import User

from .models import (
    CompanyProfile,
    Job,
    JobApplication,
    Placement,
    StudentProfile,
)


class RegisterForm(forms.Form):
    ROLE_CHOICES = [
        ("student", "Student"),
        ("company", "Company"),
    ]

    role = forms.ChoiceField(choices=ROLE_CHOICES)
    name = forms.CharField(max_length=150)
    email = forms.EmailField()
    password = forms.CharField(
        widget=forms.PasswordInput,
        min_length=8
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(username=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error(
                "confirm_password",
                "Passwords do not match."
            )

        return cleaned_data


class LoginForm(forms.Form):
    ROLE_CHOICES = [
        ("student", "Student"),
        ("company", "Company"),
        ("officer", "Placement Officer"),
        ("admin", "Admin"),
    ]

    email = forms.EmailField()
    password = forms.CharField(
        widget=forms.PasswordInput
    )
    role = forms.ChoiceField(choices=ROLE_CHOICES)


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "register_number",
            "department",
            "graduation_year",
            "cgpa",
            "phone_number",
            "resume",
            "skills",
        ]


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = [
            "company_name",
            "industry",
            "website",
            "location",
            "description",
            "contact_email",
        ]


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            "job_title",
            "job_description",
            "eligibility_criteria",
            "required_cgpa",
            "salary_package",
            "location",
            "application_deadline",
            "is_active",
            "required_skills",
        ]

        widgets = {
            "application_deadline": forms.DateInput(
                attrs={"type": "date"}
            ),
        }


class ApplicationStatusForm(forms.Form):
    status = forms.ChoiceField(
        choices=JobApplication.ApplicationStatus.choices
    )

    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3})
    )


class OfferResponseForm(forms.Form):
    offer_status = forms.ChoiceField(
        choices=[
            (Placement.OfferStatus.ACCEPTED, "Accepted"),
            (Placement.OfferStatus.DECLINED, "Declined"),
        ]
    )