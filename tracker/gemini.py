"""Thin wrapper around the Gemini API for estimating meal nutrition.

The only public function is `analyze_meal()`. It always returns a plain
dict so the views never have to care about API errors.
"""

import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

PROMPT = """You are a nutrition estimation assistant for Indian and global home food.

Estimate the nutrition for this meal:
- Description: {description}
- Servings / bowls eaten: {bowls}
{photo_note}

One "bowl" means a standard home katori/bowl of about 200 ml unless the photo
clearly shows otherwise. Multiply your per-serving estimate by the number of
servings so the totals below are for everything the person actually ate.

Reply with ONLY a JSON object, no markdown fence, in exactly this shape:
{{
  "calories": <integer, total kcal>,
  "protein_g": <number>,
  "carbs_g": <number>,
  "fat_g": <number>,
  "items": ["short name of each food item you identified"],
  "confidence": "low" | "medium" | "high",
  "notes": "<one or two short sentences explaining the estimate>"
}}
"""

FALLBACK = {
    "calories": 0,
    "protein_g": 0,
    "carbs_g": 0,
    "fat_g": 0,
    "items": [],
    "confidence": "",
    "notes": "",
    "ok": False,
    "error": "",
}


def _extract_json(text):
    """Pull the JSON object out of the model's reply."""
    text = text.strip()
    if text.startswith("```"):
        # Strip a ```json ... ``` fence if the model added one.
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in the model reply.")
    return json.loads(text[start : end + 1])


def analyze_meal(description, bowls, image_bytes=None, image_mime=None):
    """Ask Gemini to estimate calories and macros for one meal.

    Returns a dict with the keys shown in FALLBACK. `ok` is False when
    anything went wrong, and `error` then holds a readable message.
    """
    result = dict(FALLBACK)

    if not settings.GEMINI_API_KEY:
        result["error"] = "GEMINI_API_KEY is not set - add it to your .env file."
        return result

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        photo_note = (
            "- A photo of the meal is attached; use it to judge portion size."
            if image_bytes
            else "- No photo was provided; estimate from the description alone."
        )
        parts = [PROMPT.format(description=description, bowls=bowls, photo_note=photo_note)]
        if image_bytes:
            parts.append(
                types.Part.from_bytes(
                    data=image_bytes, mime_type=image_mime or "image/jpeg"
                )
            )

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=parts,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        data = _extract_json(response.text or "")

        result.update(
            calories=max(0, int(round(float(data.get("calories", 0))))),
            protein_g=round(float(data.get("protein_g", 0)), 1),
            carbs_g=round(float(data.get("carbs_g", 0)), 1),
            fat_g=round(float(data.get("fat_g", 0)), 1),
            items=[str(i) for i in data.get("items", [])][:12],
            confidence=str(data.get("confidence", ""))[:20],
            notes=str(data.get("notes", ""))[:500],
            ok=True,
        )
    except Exception as exc:  # noqa: BLE001 - never let the UI break on API errors
        logger.exception("Gemini analysis failed")
        result["error"] = f"{type(exc).__name__}: {exc}"

    return result
