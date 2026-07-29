# 🥗 Diet Tracker

A small Django app for logging what you eat. You type the dish, say how many
bowls you had, optionally attach a photo — and **Gemini** estimates the
calories and macros. Everything is kept per-user in SQLite, so your whole
history stays around.

## Features

- Log in / sign up / log out, with each user seeing only their own meals
- Log a meal: date, meal type, description, bowls, optional photo
- Gemini estimates calories, protein, carbs and fat (the photo is used to
  judge portion size when you attach one)
- Today view with an animated calorie ring, remaining/over-goal and macro bars
- History page: 14-day bar chart, per-day totals, drill down into any day
- Editable daily calorie goal
- Light/dark theme, fully responsive, no JS framework or build step
- Django admin at `/admin/` for poking at the raw data

## Project layout

```
config/          Django project (settings, urls, wsgi)
tracker/         The app
  models.py      Profile + Meal (all history lives here)
  gemini.py      The only place that talks to the Gemini API
  forms.py       Login, signup, meal and goal forms
  views.py       Dashboard, history, day detail, settings
  urls.py        Routes, including login/logout
templates/       base.html + tracker/ + registration/
static/          css/app.css and js/app.js
```

## Running it locally

The virtualenv `dietenv/` already has everything installed.

1. Put your Gemini API key in `.env` (get one at
   https://aistudio.google.com/apikey):

   ```
   GEMINI_API_KEY=your-key-here
   ```

2. Apply migrations and start the server:

```bash
dietenv\Scripts\python.exe manage.py migrate
```

```bash
dietenv\Scripts\python.exe manage.py runserver
```

Then open http://127.0.0.1:8000/ and create an account.

Without a key the app still runs — meals save with 0 kcal and a "not analysed"
badge, so nothing breaks.

### Admin user

```bash
dietenv\Scripts\python.exe manage.py createsuperuser
```

### Tests

```bash
dietenv\Scripts\python.exe manage.py test
```

## Docker

```bash
docker build -t diet-tracker .
```

```bash
docker run -p 8000:8000 --env-file .env -v diet-data:/app diet-tracker
```

The container runs `collectstatic` + `migrate` and then serves with gunicorn
on port 8000. Mount a volume if you want the SQLite file and uploaded photos
to survive a rebuild.

## Configuration

All settings come from `.env` — see `.env.example` for the full list.

| Variable | What it does |
| --- | --- |
| `GEMINI_API_KEY` | Your Gemini key. Required for calorie analysis. |
| `GEMINI_MODEL` | Defaults to `gemini-2.5-flash`. |
| `DJANGO_SECRET_KEY` | Change this before deploying. |
| `DJANGO_DEBUG` | `True` locally, `False` in production. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames. |
| `DJANGO_TIME_ZONE` | Defaults to `Asia/Kolkata`. |
| `MAX_PHOTO_SIZE` | Upload limit in bytes (default 5 MB). |

## Branches

- `master` — stable code
- `develop` — where development happens
