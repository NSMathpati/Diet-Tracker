"""Views for the diet tracker.

Every view below (except signup/login) requires a logged-in user and only
ever touches that user's own rows, so users never see each other's data.
"""

import datetime

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import GoalForm, MealForm, SignupForm
from .gemini import analyze_meal
from .models import Meal, Profile


def get_profile(user):
    """Return the user's profile, creating a default one if missing."""
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def parse_date(value, default):
    """Parse a YYYY-MM-DD string, falling back to `default`."""
    try:
        return datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return default


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome aboard! Log your first meal below.")
        return redirect("dashboard")

    return render(request, "registration/signup.html", {"form": form})


@login_required
def dashboard(request):
    """Today's (or a chosen day's) meals plus the running totals."""
    profile = get_profile(request.user)
    day = parse_date(request.GET.get("date"), timezone.localdate())

    if request.method == "POST":
        form = MealForm(request.POST, request.FILES)
        if form.is_valid():
            meal = form.save(commit=False)
            meal.user = request.user

            image_bytes = image_mime = None
            if meal.photo:
                image_mime = getattr(meal.photo.file, "content_type", None)
                meal.photo.open()
                image_bytes = meal.photo.read()
                meal.photo.seek(0)

            result = analyze_meal(meal.description, meal.bowls, image_bytes, image_mime)
            meal.calories = result["calories"]
            meal.protein_g = result["protein_g"]
            meal.carbs_g = result["carbs_g"]
            meal.fat_g = result["fat_g"]
            meal.ai_items = result["items"]
            meal.ai_confidence = result["confidence"]
            meal.ai_notes = result["notes"]
            meal.analysis_ok = result["ok"]
            meal.analysis_error = result["error"]
            meal.save()

            if result["ok"]:
                messages.success(request, f"Logged - about {meal.calories} kcal added.")
            else:
                messages.warning(
                    request,
                    f"Meal saved, but Gemini could not analyse it: {result['error']}",
                )
            return redirect(f"{request.path}?date={meal.date.isoformat()}")
        messages.error(request, "Please fix the errors below.")
    else:
        form = MealForm(initial={"date": day})

    meals = Meal.objects.filter(user=request.user, date=day)
    totals = meals.aggregate(
        calories=Sum("calories"),
        protein=Sum("protein_g"),
        carbs=Sum("carbs_g"),
        fat=Sum("fat_g"),
    )
    eaten = totals["calories"] or 0
    goal = profile.daily_goal or 1
    percent = min(round(eaten / goal * 100), 100)

    protein = totals["protein"] or 0
    carbs = totals["carbs"] or 0
    fat = totals["fat"] or 0
    # Macro bars are drawn relative to the biggest macro of the day.
    biggest = max(protein, carbs, fat, 1)

    context = {
        "form": form,
        "day": day,
        "is_today": day == timezone.localdate(),
        "prev_day": day - datetime.timedelta(days=1),
        "next_day": day + datetime.timedelta(days=1),
        "meals": meals,
        "eaten": eaten,
        "goal": profile.daily_goal,
        "remaining": max(profile.daily_goal - eaten, 0),
        "over_by": max(eaten - profile.daily_goal, 0),
        "percent": percent,
        # SVG ring uses pathLength=100, so the offset is simply 100 - percent.
        "ring_offset": 100 - percent,
        "protein": protein,
        "carbs": carbs,
        "fat": fat,
        "protein_pct": round(protein / biggest * 100),
        "carbs_pct": round(carbs / biggest * 100),
        "fat_pct": round(fat / biggest * 100),
    }
    return render(request, "tracker/dashboard.html", context)


@login_required
def history(request):
    """Every day the user has logged, newest first, with per-day totals."""
    profile = get_profile(request.user)

    days = list(
        Meal.objects.filter(user=request.user)
        .values("date")
        .annotate(
            calories=Sum("calories"),
            protein=Sum("protein_g"),
            carbs=Sum("carbs_g"),
            fat=Sum("fat_g"),
        )
        .order_by("-date")
    )

    for entry in days:
        entry["over"] = entry["calories"] > profile.daily_goal
        entry["percent"] = min(
            round(entry["calories"] / (profile.daily_goal or 1) * 100), 100
        )

    # Last 14 logged days, oldest first, for the little bar chart.
    chart = list(reversed(days[:14]))
    chart_max = max([d["calories"] for d in chart] + [profile.daily_goal, 1])
    for entry in chart:
        entry["height"] = max(round(entry["calories"] / chart_max * 100), 2)

    total_calories = sum(d["calories"] for d in days)
    context = {
        "days": days,
        "chart": chart,
        "goal": profile.daily_goal,
        "total_calories": total_calories,
        "total_meals": Meal.objects.filter(user=request.user).count(),
        "average": round(total_calories / len(days)) if days else 0,
    }
    return render(request, "tracker/history.html", context)


@login_required
def day_detail(request, date):
    """All meals logged on one specific day."""
    day = parse_date(date, timezone.localdate())
    meals = Meal.objects.filter(user=request.user, date=day)
    totals = meals.aggregate(
        calories=Sum("calories"),
        protein=Sum("protein_g"),
        carbs=Sum("carbs_g"),
        fat=Sum("fat_g"),
    )
    context = {
        "day": day,
        "meals": meals,
        "eaten": totals["calories"] or 0,
        "protein": totals["protein"] or 0,
        "carbs": totals["carbs"] or 0,
        "fat": totals["fat"] or 0,
        "goal": get_profile(request.user).daily_goal,
    }
    return render(request, "tracker/day_detail.html", context)


@login_required
def delete_meal(request, pk):
    meal = get_object_or_404(Meal, pk=pk, user=request.user)
    if request.method == "POST":
        day = meal.date
        meal.delete()
        messages.success(request, "Meal removed.")
        return redirect(f"/?date={day.isoformat()}")
    return redirect("dashboard")


@login_required
def settings_view(request):
    profile = get_profile(request.user)
    form = GoalForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Daily goal updated.")
        return redirect("settings")
    return render(request, "tracker/settings.html", {"form": form})
