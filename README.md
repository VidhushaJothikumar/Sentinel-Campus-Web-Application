# Sentinel Campus
**AI-Powered Smart Campus Safety & Issue Management Portal**

A Flask + SQLite hackathon prototype for campus issue reporting, AI-assisted triage, status tracking and administration.

## Features
- Student registration and login with hashed passwords
- Role-based student/admin access
- Campus issue reporting with optional image upload
- Local rule-based category and priority suggestions
- Complaint reference IDs and status history
- Admin dashboard with category analytics
- Searchable report table
- Responsive UI

## Requirements
- Python 3.10+
- Windows, macOS or Linux

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `Sentinel_Campus` folder in VS Code.
3. Open Terminal > New Terminal.
4. Run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

5. Open http://127.0.0.1:5000

You can also double-click `run.bat` on Windows.

## Demo admin login
- Email: `admin@sentinelcampus.demo`
- Password: `Admin@123`

Register a student account from the website to test the student workflow.

**Important:** Change the demo admin password and `SECRET_KEY` before deploying publicly. This is a hackathon demonstration prototype, not an emergency response service or production campus security system.

## AI note
`ai_engine.py` implements a transparent local keyword-based classifier to suggest a category and priority. It does not call a paid AI API or train a machine-learning model. Predictions are suggestions and must be reviewed by campus staff.

## Database
SQLite database is created automatically at `instance/sentinel_campus.db` on first run.

## Uploads
Images are stored under `static/uploads/`. Only PNG, JPG, JPEG and WEBP are accepted; maximum upload size is 5 MB.

## GitHub submission
Do not upload your `venv/`, local database, or real user uploads. Add a `.gitignore` before pushing.
