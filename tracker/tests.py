"""Basic tests: auth works, meals get logged, users stay separated."""

from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Meal

FAKE_ANALYSIS = {
    "calories": 420,
    "protein_g": 18.0,
    "carbs_g": 55.0,
    "fat_g": 12.0,
    "items": ["dal", "rice"],
    "confidence": "medium",
    "notes": "Estimated from the description.",
    "ok": True,
    "error": "",
}


class AuthTests(TestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_signup_creates_user_and_profile(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "nitin",
                "password1": "a-strong-pass-123",
                "password2": "a-strong-pass-123",
                "daily_goal": 2200,
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="nitin")
        self.assertEqual(user.profile.daily_goal, 2200)

    def test_logout(self):
        User.objects.create_user("bob", password="pw-12345678")
        self.client.login(username="bob", password="pw-12345678")
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 200)


class MealTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("amy", password="pw-12345678")
        self.client.login(username="amy", password="pw-12345678")

    @patch("tracker.views.analyze_meal", return_value=FAKE_ANALYSIS)
    def test_logging_a_meal_stores_the_analysis(self, mocked):
        today = timezone.localdate()
        response = self.client.post(
            reverse("dashboard"),
            {
                "date": today.isoformat(),
                "meal_type": "lunch",
                "description": "dal and rice",
                "bowls": "2",
            },
        )
        self.assertEqual(response.status_code, 302)
        meal = Meal.objects.get(user=self.user)
        self.assertEqual(meal.calories, 420)
        self.assertEqual(meal.ai_items, ["dal", "rice"])
        self.assertTrue(meal.analysis_ok)
        mocked.assert_called_once()

    @patch("tracker.views.analyze_meal", return_value=FAKE_ANALYSIS)
    def test_dashboard_shows_the_daily_total(self, _mocked):
        for _ in range(2):
            self.client.post(
                reverse("dashboard"),
                {
                    "date": timezone.localdate().isoformat(),
                    "meal_type": "lunch",
                    "description": "dal and rice",
                    "bowls": "1",
                },
            )
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "840")

    def test_users_cannot_see_each_others_meals(self):
        other = User.objects.create_user("zoe", password="pw-12345678")
        Meal.objects.create(user=other, description="secret cake", calories=900)
        response = self.client.get(reverse("history"))
        self.assertNotContains(response, "secret cake")

    def test_history_page_loads(self):
        Meal.objects.create(user=self.user, description="poha", calories=300)
        response = self.client.get(reverse("history"))
        self.assertContains(response, "300")

    def test_delete_meal(self):
        meal = Meal.objects.create(user=self.user, description="poha", calories=300)
        self.client.post(reverse("delete_meal", args=[meal.pk]))
        self.assertFalse(Meal.objects.filter(pk=meal.pk).exists())


class GeminiTests(TestCase):
    def test_missing_api_key_is_reported_gracefully(self):
        from .gemini import analyze_meal

        with self.settings(GEMINI_API_KEY=""):
            result = analyze_meal("dal and rice", 1)
        self.assertFalse(result["ok"])
        self.assertIn("GEMINI_API_KEY", result["error"])
