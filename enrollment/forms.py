from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from .models import Department, Student

class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    email = forms.EmailField(max_length=254)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is already registered.")
        return email


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField()
    roll_number = forms.CharField(max_length=30)
    department = forms.ModelChoiceField(queryset=Department.objects.all())

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email",
                  "roll_number", "department", "password1", "password2")

    def clean_roll_number(self):
        roll = self.cleaned_data["roll_number"].strip().upper()
        if Student.objects.filter(roll_number=roll).exists():
            raise forms.ValidationError("This roll number is already registered.")
        return roll

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        # Registering always creates both rows together.
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            Student.objects.create(user=user, roll_number=self.cleaned_data["roll_number"],
                                   department=self.cleaned_data["department"])
        return user
