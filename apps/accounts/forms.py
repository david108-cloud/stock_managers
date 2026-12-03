from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.core.forms import BootstrapMixin

from .models import User


class LoginForm(BootstrapMixin, AuthenticationForm):
    pass


class UserCreateForm(BootstrapMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "role", "phone")


class UserUpdateForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "role", "phone", "is_active")
