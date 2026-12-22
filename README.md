# SpamShield AI - Spam Detection Website
Flask + PostgreSQL + HTML/CSS/JS. Pages: Login, Dashboard, History, Project Status.

## Run locally (Windows / VS Code)
1. Create a database named `spamshield` in PostgreSQL (pgAdmin or VS Code database panel).
2. Copy `.env.example` to a file named `.env` and put your real password in DATABASE_URL.
3. Terminal (inside this folder):
   pip install -r requirements.txt
   py setup_db.py        (creates the tables)
   py app.py             (starts the site)
4. Open http://127.0.0.1:5000  -> Create an account -> Log in.

## See the stored data
   py show_data.py       or run history_query.sql in your SQL tool

## Deploy (free)
GitHub -> Render (Web Service) + Neon (PostgreSQL).
Build: pip install -r requirements.txt   Start: gunicorn app:app
Env vars: DATABASE_URL (Neon string with ?sslmode=require), SECRET_KEY, PYTHON_VERSION=3.12.3
Run `py setup_db.py` once with the Neon URL in .env to create the tables.

## Forgot password
Click "Forgot password?" on the login/sign-up page, enter your email.
- Demo mode (default, no SMTP set): the reset link appears on the page and in the Flask terminal.
- Real emails: set the SMTP_* variables in .env (see .env.example) and BASE_URL when deployed.
The link is valid for 30 minutes and works once. Tables are created automatically on start.
