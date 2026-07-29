"""Database models for the diet tracker.

Everything is stored in SQLite (see config/settings.py), so the full
history of every meal a user logs stays on disk and can be queried later.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Profile(models.Model):
    """Per-user settings, mainly the daily calorie goal."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    daily_goal = models.PositiveIntegerField(
        default=2000,
        help_text="Target calories per day.",
    )

    def __str__(self):
        return f"{self.user.username}'s profile"


class Meal(models.Model):
    """One thing the user ate, on one day."""

    MEAL_TYPES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("snack", "Snack"),
        ("dinner", "Dinner"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="meals",
    )
    date = models.DateField(default=timezone.localdate)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPES, default="lunch")

    description = models.CharField(
        max_length=255,
        help_text="What you ate, e.g. 'dal, rice and a bowl of curd'.",
    )
    bowls = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=1,
        help_text="How many bowls / servings.",
    )
    photo = models.ImageField(upload_to="meals/%Y/%m/", blank=True, null=True)

    # --- Filled in by Gemini ---
    calories = models.PositiveIntegerField(default=0)
    protein_g = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    carbs_g = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    fat_g = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    ai_notes = models.TextField(blank=True)
    ai_items = models.JSONField(default=list, blank=True)
    ai_confidence = models.CharField(max_length=20, blank=True)
    analysis_ok = models.BooleanField(default=False)
    analysis_error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        indexes = [models.Index(fields=["user", "date"])]

    def __str__(self):
        return f"{self.date} - {self.description[:40]} ({self.calories} kcal)"
