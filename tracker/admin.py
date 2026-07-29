from django.contrib import admin

from .models import Meal, Profile


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ("date", "user", "meal_type", "description", "bowls", "calories")
    list_filter = ("date", "meal_type", "analysis_ok", "user")
    search_fields = ("description", "ai_notes")
    date_hierarchy = "date"


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "daily_goal")
