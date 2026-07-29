"""Forms used by the tracker app."""

from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Meal, Profile


class StyledFormMixin:
    """Give every widget the same CSS class so the templates stay clean."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "input"
            if isinstance(field.widget, forms.Select):
                css = "input select"
            elif isinstance(field.widget, forms.ClearableFileInput):
                css = "file-input"
            field.widget.attrs.setdefault("class", css)


class LoginForm(StyledFormMixin, AuthenticationForm):
    pass


class SignupForm(StyledFormMixin, UserCreationForm):
    daily_goal = forms.IntegerField(
        min_value=800,
        max_value=8000,
        initial=2000,
        label="Daily calorie goal",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username"]

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Profile.objects.update_or_create(
                user=user,
                defaults={"daily_goal": self.cleaned_data["daily_goal"]},
            )
        return user


class MealForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Meal
        fields = ["date", "meal_type", "description", "bowls", "photo"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.TextInput(
                attrs={"placeholder": "e.g. dal, rice and a bowl of curd"}
            ),
            "bowls": forms.NumberInput(attrs={"step": "0.25", "min": "0.25"}),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_bowls(self):
        bowls = self.cleaned_data["bowls"]
        if bowls <= 0:
            raise forms.ValidationError("Enter at least a quarter bowl.")
        return bowls

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > settings.MAX_PHOTO_SIZE:
            limit = settings.MAX_PHOTO_SIZE // (1024 * 1024)
            raise forms.ValidationError(f"Photo must be smaller than {limit} MB.")
        return photo


class GoalForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["daily_goal"]
