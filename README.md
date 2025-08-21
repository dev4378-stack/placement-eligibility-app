# placement-eligibility-app

Simple Flask web app to check placement eligibility based on CGPA, attendance, and active backlogs.

## Run locally

1) Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

2) Install dependencies

```bash
pip install -r requirements.txt
```

3) Start the server

```bash
python app.py
```

The app will run on http://localhost:5173

## API

POST `/api/check`

Body (JSON):

```json
{ "cgpa": 7.2, "attendance_percent": 80, "active_backlogs": 0 }
```

Response:

```json
{ "eligible": true, "reasons": [], "criteria": {"min_cgpa": ">= 6.5", "min_attendance_percent": ">= 75.0%", "max_active_backlogs": "<= 0"} }
```
