# Food Safety Department — Python Web Portal

A complete, **zero-dependency Python web project** (runs directly with Python 3.9–3.15+ standard library — no `pip install` needed!) featuring:

- **Blue & White Official Front Page**: Clean government-style portal with live total, **Pass**, **Needs Improvement**, and **Fail** complaint counters.
- **User Complaint Login & Registration**: Secure salted PBKDF2 password hashing, session cookies, and a personal **My Complaints** page showing exactly how many complaints the logged-in user has filed.
- **Complaints Dashboard**: Interactive status breakdown cards, SVG donut chart, stacked zone bar chart, status tabs (`All`, `Pass`, `Needs Improvement`, `Fail`), search, and category filters.
- **AI Report Checker System**: Built-in local NLP hazard & compliance analyzer (`ai_checker.py`) that scores reports `0–100`, predicts `Pass` / `Needs Improvement` / `Fail`, flags hazards, lists matched terms, and generates recommended actions. Works offline with zero API keys! Optionally supports `GEMINI_API_KEY` environment variable for cloud LLM refinement.
- **Print Official Complaint Report**: Dedicated A4/Letter print-ready report view (`/complaint/<id>/report`) with department letterhead, reference code, status stamp, AI findings table, inspector determination, signature blocks, and browser print/PDF button.

## How to Run

1. Open a terminal inside this folder:
   ```powershell
   cd "C:\Users\HP\.gemini\antigravity\scratch\food-safety-dept"
   python app.py
   ```
2. Open your browser to:
   - **http://127.0.0.1:8000**

## Demo Login Credentials

| Role | Email | Password |
|------|-------|----------|
| **Citizen User** | `user@example.com` | `user123` |
| **Chief Inspector** | `inspector@foodsafety.gov` | `inspector123` |

*(Only Chief Inspector accounts can change official `Pass` / `Needs Improvement` / `Fail` decisions on existing complaints.)*

## Project Structure

- `app.py` — Threaded HTTP server, routing, authentication, and JSON API (`/api/ai-check`)
- `database.py` — SQLite schema (`food_safety.db`), password hashing, sessions, and realistic seed records
- `ai_checker.py` — Weighted NLP & hazard-risk AI report verification engine
- `views.py` — Blue-and-white HTML page renderers, inline SVG charts, and official printable report layout
- `style.css` — Blue-and-white design system + responsive rules + `@media print` stylesheet
- `app.js` — Demo login autofill, sample report loaders, and live AI preview
