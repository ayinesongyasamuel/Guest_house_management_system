# Guesthouse Management System

A Flask + SQLite management system for a 10–30 room guesthouse: role-based
staff logins, a live room rack, reservations, fast check-in/out, unified
room folios with Cash/Mobile Money payments, a bar/kitchen POS with stock
control, daily expenses, shift handover reports, an immutable audit log,
and owner reports with CSV export.

This is the **Version 1 (MVP)** build from the functional specification:
role logins, room rack, fast check-in/out (overnight & short-stay),
cash/MoMo receipts, bar POS, expense log, shift handover, audit log,
dashboard UI, and Excel/CSV export. Version 2 items (automated WhatsApp
messages, corporate invoicing polish, AI pricing insights) are noted as
`TODO` extension points in the code and are not required for daily use.

## 1. Requirements

- Python 3.11+ (3.12 recommended)
- pip

## 2. Local setup

```bash
cd guesthouse
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then edit .env and set a real FLASK_SECRET_KEY
python run.py
```

Open **http://127.0.0.1:5000** in your browser.

On first run the app creates a default **Owner** account automatically and
writes its one-time password to `FIRST_LOGIN.txt` in the project folder.
**Log in with that username/password immediately, then change the password
from "Change password" in the top bar, and delete `FIRST_LOGIN.txt`.**

Then, as the Owner:
1. Go to **Settings** and enter your guesthouse name, phone, Wi-Fi password
   and receipt footer.
2. Go to **Rooms → Manage Rooms** and add your real rooms and rates.
3. Go to **Staff Accounts** and create one login per staff member, each
   with the correct role (Manager / Receptionist / Bar Staff /
   Housekeeper). Never share the Owner login with staff.

Optional: run `python seed.py` once to load sample rooms/products/staff
for testing before you enter your real data.

## 3. Roles & permissions

| Role | Can do |
|---|---|
| Owner/Admin | Everything, including staff accounts, settings, audit log |
| Manager | Rooms, bookings, bar, expenses, reports, maintenance sign-off |
| Receptionist | Bookings, check-in/out, guest profiles |
| Bar Staff | Bar POS sales only |
| Housekeeper | Mark rooms cleaned/ready, report faults |

Only the Owner can create staff accounts, change business settings, or
view the audit log. The audit log records every login, check-in/out,
discount, cancellation, blacklist change and settings change, and has
**no delete or edit route** — it is append-only by design.

## 4. Security notes

- Passwords are hashed with Werkzeug's `generate_password_hash` (never
  stored in plain text).
- Every sensitive action (cancellations, discounts, blacklist changes,
  settings, user management) is logged to the audit trail with the
  acting user, timestamp and IP.
- Role checks are enforced server-side with `@roles_required(...)` on
  every route — not just hidden in the UI — so a receptionist cannot
  reach owner-only pages even by typing the URL directly.
- CSRF protection is enabled globally (Flask-WTF).
- Before deploying for real guesthouse use:
  - Set a long random `FLASK_SECRET_KEY` in `.env` (never commit `.env`).
  - Put the app behind HTTPS if it will ever be reachable over the
    internet (e.g. a reverse proxy with a TLS certificate), not just on
    the local network.
  - Back up `guesthouse.db` regularly (see below).
  - Change every demo/seed password immediately.

## 5. Backups

The entire database is one file: `guesthouse.db`. Set up a scheduled
copy of this file (and the `app/static/uploads/` folder, which holds
guest photos and receipt images) to an external drive or cloud folder
daily. A simple approach on Windows is Task Scheduler running:

```
copy guesthouse.db backups\guesthouse_%date:~-4,4%%date:~-7,2%%date:~-4,2%.db
```

## 6. Tracking this project on GitHub

```bash
cd guesthouse
git init
git add .
git commit -m "Initial guesthouse management system (MVP)"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

`.gitignore` already excludes the database file, uploaded photos, and
`.env`, so guest data and secrets are never pushed to GitHub.

## 7. Running it like a desktop app (no browser tab)

`desktop_app.py` starts the server in the background and opens the app in
its own window, like any other Windows program — no typing a web address.

```bash
python desktop_app.py
```

### Building the Windows .exe (so staff don't need Python installed)

```bash
pip install pyinstaller
pyinstaller guesthouse_app.spec
```

The finished app appears as a folder: `dist/GuesthouseApp/GuesthouseApp.exe`.
Copy the **whole `GuesthouseApp` folder** (not just the .exe) to the
front-desk computer — the .exe needs the other files sitting next to it.
Double-click `GuesthouseApp.exe` to launch. The database, uploaded photos,
and `FIRST_LOGIN.txt` are created right there inside that same folder the
first time it runs, and are kept there on every run after — so back up
that folder the way section 5 describes, and never delete it to "clean up."

If the window opens blank or the exe closes immediately, open
`guesthouse_app.spec` and change `console=False` to `console=True`, rebuild,
and run the exe from a Command Prompt instead of double-clicking — the
window that stays open behind it will show the actual error.

Source code inside a compiled `.exe` is much harder to read than the raw
`.py` files, but PyInstaller bundles are not fully unreadable to someone
determined and technical. Treat the `.exe` as "not casually viewable,"
not as "unbreakable encryption" — the real protection for guesthouse data
is the server-side role checks and hashed passwords, not file obfuscation.

## 8. Project structure

```
guesthouse/
  app/
    __init__.py        # app factory, blueprint registration
    config.py
    paths.py             # finds the persistent data folder (source vs .exe)
    models.py           # all database tables
    decorators.py        # @roles_required access control
    utils.py             # bootstrap admin, uploads, receipt numbers
    help_kb.py            # Help Assistant's built-in how-to guide
    routes/              # one blueprint per module (incl. uploads.py, help.py)
    templates/
    static/css/style.css
  uploads/              # guest photos, receipts, logo - created on first run
  run.py                # run in a browser tab
  desktop_app.py        # run as its own window (see section 7)
  guesthouse_app.spec   # builds the Windows .exe
  seed.py
  requirements.txt
  .env.example
  README.md
```

## 9. Help Assistant (built-in, works offline)

Every staff member has a **❓ Help Assistant** link in the sidebar. They can
type a question in plain words - "how do I check out a guest?", "how do I
close my shift?" - and get the exact steps for that task, pulled from a
built-in guide (`app/help_kb.py`). This works with no internet connection
and no setup.

If you ever want the assistant to phrase its answers more conversationally,
add a key from `console.anthropic.com` as `ANTHROPIC_API_KEY` in `.env`.
This is entirely optional, costs a small amount of API credit per question,
and needs internet access - without it, the assistant still answers every
question correctly using the built-in guide, just in a more direct,
step-by-step style.

To teach the assistant about something new (e.g. a custom house rule), open
`app/help_kb.py` and add another entry to the `KB` list following the same
pattern - no programming knowledge beyond copying the existing format is
needed.

## 10. Known Version 2 extension points (not built yet)

- Automated WhatsApp booking confirmations and the 10 PM owner digest
  (would need a WhatsApp Business API integration).
- Full corporate/NGO branded invoice PDF generation (the data model
  already supports corporate accounts and unpaid-balance tracking).
- AI-based anomaly detection and dynamic pricing suggestions.

These are intentionally left out of the MVP so the leak-proof front-desk
workflow ships first, per the phased build roadmap.
