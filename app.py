"""
Food Safety Department - Web Application Server
-----------------------------------------------
Zero-dependency Python HTTP server (works out of the box on Python 3.9 - 3.15+).
Uses ThreadingHTTPServer, SQLite database, PBKDF2 password hashing, session
cookies, local AI report checking, and printable official reports.

Run:
    python app.py
Then open:
    http://127.0.0.1:8000
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import sys
from datetime import datetime
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, quote, urlparse

sys.dont_write_bytecode = True

import database as db
import views
from ai_checker import analyze_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = BASE_DIR
ALLOWED_STATIC_FILES = {"style.css", "app.js"}
SESSION_COOKIE = "fsd_session"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))

FLASH_MESSAGES: dict[str, tuple[str, str]] = {
    "welcome": ("success", "Signed in successfully. Welcome to the Food Safety Department Portal."),
    "registered": ("success", "Account created successfully! You can now file and track food safety complaints."),
    "logged_out": ("info", "You have been signed out safely."),
    "submitted": ("success", "Complaint submitted and automatically screened by the AI Report Checker."),
    "rechecked": ("success", "AI Report Checker re-analyzed this complaint and updated the risk score."),
    "status_updated": ("success", "Official inspection verdict and inspector notes have been saved."),
    "login_required": ("info", "Please log in or create an account to file a food safety complaint."),
    "inspector_only": ("danger", "Only authorized inspectors can modify official inspection verdicts."),
}


class FoodSafetyHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {self.address_string()} - {fmt % args}")

    # ---------- Helpers ----------

    def _parsed(self):
        return urlparse(self.path)

    def _query(self) -> dict[str, str]:
        qs = parse_qs(self._parsed().query, keep_blank_values=False)
        return {k: v[0] for k, v in qs.items()}

    def _read_body_bytes(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        return self.rfile.read(min(length, 2_000_000))

    def _read_form(self) -> dict[str, str]:
        raw = self._read_body_bytes().decode("utf-8", errors="replace")
        qs = parse_qs(raw, keep_blank_values=True)
        return {k: v[0].strip() for k, v in qs.items()}

    def _read_json(self) -> dict[str, Any]:
        raw = self._read_body_bytes().decode("utf-8", errors="replace")
        try:
            data = json.loads(raw or "{}")
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}

    def _session_token(self) -> str:
        header = self.headers.get("Cookie", "")
        if not header:
            return ""
        jar = cookies.SimpleCookie()
        try:
            jar.load(header)
        except cookies.CookieError:
            return ""
        morsel = jar.get(SESSION_COOKIE)
        return morsel.value if morsel else ""

    def _current_user(self) -> dict[str, Any] | None:
        return db.get_user_by_session(self._session_token())

    def _flash(self, query: dict[str, str]) -> tuple[str, str] | None:
        key = query.get("msg", "")
        return FLASH_MESSAGES.get(key)

    def _send_html(self, html_body: str, status: int = 200, extra_headers: dict[str, str] | None = None) -> None:
        payload = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, data: dict[str, Any], status: int = 200) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _redirect(self, location: str, set_cookie: str | None = None) -> None:
        self.send_response(302)
        self.send_header("Location", location)
        if set_cookie:
            self.send_header("Set-Cookie", set_cookie)
        self.end_headers()

    def _serve_static(self, rel_path: str) -> None:
        safe_name = os.path.basename(rel_path)
        file_path = os.path.abspath(os.path.join(STATIC_DIR, safe_name))
        if (
            safe_name not in ALLOWED_STATIC_FILES
            or not file_path.startswith(os.path.abspath(STATIC_DIR))
            or not os.path.isfile(file_path)
        ):
            self._send_html(views.render_page("Not Found", '<div class="container section-space"><div class="card"><h2>404 - File Not Found</h2></div></div>'), 404)
            return
        mime, _ = mimetypes.guess_type(file_path)
        with open(file_path, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _get_complaint(self, complaint_id: int) -> dict[str, Any] | None:
        with db.get_conn() as conn:
            row = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
        return db.row_to_complaint(row) if row else None

    def _safe_next(self, candidate: str) -> str:
        if candidate and candidate.startswith("/") and not candidate.startswith("//"):
            return candidate
        return "/my-complaints"

    # ---------- GET Routes ----------

    def do_GET(self) -> None:
        parsed = self._parsed()
        path = parsed.path.rstrip("/") or "/"
        query = self._query()
        user = self._current_user()
        flash = self._flash(query)

        if path.startswith("/static/"):
            self._serve_static(path[len("/static/"):])
            return

        if path == "/":
            counts = db.get_status_counts()
            user_count = db.get_status_counts(user["id"])["total"] if user else 0
            with db.get_conn() as conn:
                rows = conn.execute("SELECT * FROM complaints ORDER BY id DESC LIMIT 6").fetchall()
            recent = [db.row_to_complaint(r) for r in rows]
            self._send_html(views.render_home(counts, recent, user, user_count=user_count, flash=flash))
            return

        if path == "/login":
            if user:
                self._redirect("/my-complaints")
                return
            self._send_html(views.render_login(next_url=self._safe_next(query.get("next", "/my-complaints")), flash=flash))
            return

        if path == "/register":
            if user:
                self._redirect("/my-complaints")
                return
            self._send_html(views.render_register())
            return

        if path == "/logout":
            db.delete_session(self._session_token())
            cookie_clear = f"{SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
            self._redirect("/?msg=logged_out", set_cookie=cookie_clear)
            return

        if path == "/dashboard":
            counts = db.get_status_counts()
            zone_stats = db.get_zone_stats()
            status_f = query.get("status", "")
            category_f = query.get("category", "")
            q_f = query.get("q", "").strip()

            clauses: list[str] = []
            params: list[Any] = []
            if status_f in views.STATUSES:
                clauses.append("status = ?")
                params.append(status_f)
            if category_f:
                clauses.append("category = ?")
                params.append(category_f)
            if q_f:
                like = f"%{q_f}%"
                clauses.append("(establishment_name LIKE ? OR reference_code LIKE ? OR address LIKE ? OR description LIKE ? OR zone LIKE ?)")
                params.extend([like, like, like, like, like])

            where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            with db.get_conn() as conn:
                rows = conn.execute(f"SELECT * FROM complaints {where_sql} ORDER BY id DESC", params).fetchall()
            complaints = [db.row_to_complaint(r) for r in rows]
            self._send_html(
                views.render_dashboard(
                    counts,
                    zone_stats,
                    complaints,
                    user,
                    filters={"status": status_f, "category": category_f, "q": q_f},
                    flash=flash,
                )
            )
            return

        if path == "/submit":
            if not user:
                self._redirect(f"/login?next={quote('/submit')}&msg=login_required")
                return
            default_data = {"incident_date": datetime.now().strftime("%Y-%m-%d")}
            self._send_html(views.render_submit(user, form_data=default_data))
            return

        if path == "/my-complaints":
            if not user:
                self._redirect(f"/login?next={quote('/my-complaints')}&msg=login_required")
                return
            if user.get("role") == "inspector":
                counts = db.get_status_counts()
                with db.get_conn() as conn:
                    rows = conn.execute("SELECT * FROM complaints ORDER BY id DESC").fetchall()
            else:
                counts = db.get_status_counts(user["id"])
                with db.get_conn() as conn:
                    rows = conn.execute("SELECT * FROM complaints WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
            complaints = [db.row_to_complaint(r) for r in rows]
            self._send_html(views.render_my_complaints(user, counts, complaints, flash=flash))
            return

        if path == "/ai-checker":
            self._send_html(views.render_ai_checker(user))
            return

        m_report = re.match(r"^/complaint/(\d+)/report$", path)
        if m_report:
            c = self._get_complaint(int(m_report.group(1)))
            if not c:
                self._send_html(views.render_page("Not Found", '<div class="container section-space"><div class="card"><h2>Complaint Not Found</h2><a href="/dashboard" class="btn btn-primary">Back to Dashboard</a></div></div>', user=user), 404)
                return
            self._send_html(views.render_printable_report(c, user))
            return

        m_detail = re.match(r"^/complaint/(\d+)$", path)
        if m_detail:
            c = self._get_complaint(int(m_detail.group(1)))
            if not c:
                self._send_html(views.render_page("Not Found", '<div class="container section-space"><div class="card"><h2>Complaint Not Found</h2><a href="/dashboard" class="btn btn-primary">Back to Dashboard</a></div></div>', user=user), 404)
                return
            self._send_html(views.render_complaint_detail(c, user, flash=flash))
            return

        self._send_html(
            views.render_page(
                "404 Not Found",
                '<div class="container section-space"><div class="card"><h1>404 - Page Not Found</h1><p class="muted">The requested page does not exist.</p><a href="/" class="btn btn-primary">Return Home</a></div></div>',
                user=user,
            ),
            404,
        )

    # ---------- POST Routes ----------

    def do_POST(self) -> None:
        parsed = self._parsed()
        path = parsed.path.rstrip("/") or "/"
        user = self._current_user()

        if path == "/api/ai-check":
            payload = self._read_json()
            text = str(payload.get("report_text", "")).strip()
            category = str(payload.get("category", "General Complaint")).strip()
            establishment = str(payload.get("establishment", "")).strip()
            result = analyze_report(text, category=category, establishment=establishment)
            self._send_json(result)
            return

        if path == "/login":
            form = self._read_form()
            email = form.get("email", "").lower()
            password = form.get("password", "")
            next_url = self._safe_next(form.get("next", "/my-complaints"))

            with db.get_conn() as conn:
                row = conn.execute("SELECT * FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
            if not row or not db.verify_password(password, row["password_hash"]):
                self._send_html(views.render_login(next_url=next_url, error="Invalid email or password. Try one of the demo accounts below."), 401)
                return

            token = db.create_session(row["id"])
            cookie_hdr = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800"
            sep = "&" if "?" in next_url else "?"
            self._redirect(f"{next_url}{sep}msg=welcome", set_cookie=cookie_hdr)
            return

        if path == "/register":
            form = self._read_form()
            full_name = form.get("full_name", "")
            email = form.get("email", "").lower()
            phone = form.get("phone", "")
            password = form.get("password", "")
            confirm = form.get("confirm_password", "")

            if not full_name or not email or "@" not in email:
                self._send_html(views.render_register(error="Please enter a valid full name and email address.", form_data=form), 400)
                return
            if len(password) < 6:
                self._send_html(views.render_register(error="Password must be at least 6 characters long.", form_data=form), 400)
                return
            if password != confirm:
                self._send_html(views.render_register(error="Passwords do not match.", form_data=form), 400)
                return

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            try:
                with db.get_conn() as conn:
                    cur = conn.execute(
                        "INSERT INTO users (full_name, email, password_hash, phone, role, created_at) VALUES (?, ?, ?, ?, 'citizen', ?)",
                        (full_name, email, db.hash_password(password), phone, now_str),
                    )
                    new_user_id = cur.lastrowid
            except Exception:
                self._send_html(views.render_register(error="An account with that email already exists.", form_data=form), 400)
                return

            token = db.create_session(new_user_id)
            cookie_hdr = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800"
            self._redirect("/my-complaints?msg=registered", set_cookie=cookie_hdr)
            return

        if path == "/submit":
            if not user:
                self._redirect(f"/login?next={quote('/submit')}&msg=login_required")
                return
            form = self._read_form()
            est_name = form.get("establishment_name", "")
            est_type = form.get("establishment_type", "Restaurant")
            address = form.get("address", "")
            zone = form.get("zone", "Central District")
            category = form.get("category", "General Complaint")
            incident_date = form.get("incident_date", "") or datetime.now().strftime("%Y-%m-%d")
            description = form.get("description", "")

            if not est_name or not address or len(description) < 10:
                self._send_html(
                    views.render_submit(
                        user,
                        error="Please complete establishment name, address, and a description of at least 10 characters.",
                        form_data=form,
                    ),
                    400,
                )
                return

            ai = analyze_report(description, category=category, establishment=est_name)
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            with db.get_conn() as conn:
                ref_code = db.generate_reference_code(conn)
                cur = conn.execute(
                    """
                    INSERT INTO complaints (
                        reference_code, user_id, complainant_name, complainant_email, complainant_phone,
                        establishment_name, establishment_type, address, zone, category, incident_date,
                        description, status, inspector_notes,
                        ai_verdict, ai_risk_score, ai_confidence, ai_summary,
                        ai_findings_json, ai_recommendations_json, ai_engine,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ref_code,
                        user["id"],
                        user["full_name"],
                        user["email"],
                        user.get("phone", ""),
                        est_name,
                        est_type,
                        address,
                        zone,
                        category,
                        incident_date,
                        description,
                        ai["verdict"],
                        "",
                        ai["verdict"],
                        ai["risk_score"],
                        ai["confidence"],
                        ai["summary"],
                        json.dumps(ai["findings"]),
                        json.dumps(ai["recommendations"]),
                        ai["engine"],
                        now_str,
                        now_str,
                    ),
                )
                new_id = cur.lastrowid

            self._redirect(f"/complaint/{new_id}?msg=submitted")
            return

        if path == "/ai-checker":
            form = self._read_form()
            text = form.get("report_text", "")
            category = form.get("category", "General Complaint")
            est = form.get("establishment", "")
            result = analyze_report(text, category=category, establishment=est)
            with db.get_conn() as conn:
                conn.execute(
                    """
                    INSERT INTO ai_checks (
                        user_id, establishment, category, report_text,
                        verdict, risk_score, confidence, summary,
                        findings_json, recommendations_json, engine, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["id"] if user else None,
                        est,
                        category,
                        text,
                        result["verdict"],
                        result["risk_score"],
                        result["confidence"],
                        result["summary"],
                        json.dumps(result["findings"]),
                        json.dumps(result["recommendations"]),
                        result["engine"],
                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                    ),
                )
            self._send_html(views.render_ai_checker(user, result=result, form_data=form))
            return

        m_recheck = re.match(r"^/complaint/(\d+)/recheck$", path)
        if m_recheck:
            cid = int(m_recheck.group(1))
            c = self._get_complaint(cid)
            if not c:
                self._redirect("/dashboard")
                return
            ai = analyze_report(c["description"], category=c["category"], establishment=c["establishment_name"])
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            with db.get_conn() as conn:
                conn.execute(
                    """
                    UPDATE complaints
                    SET ai_verdict = ?, ai_risk_score = ?, ai_confidence = ?, ai_summary = ?,
                        ai_findings_json = ?, ai_recommendations_json = ?, ai_engine = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        ai["verdict"],
                        ai["risk_score"],
                        ai["confidence"],
                        ai["summary"],
                        json.dumps(ai["findings"]),
                        json.dumps(ai["recommendations"]),
                        ai["engine"],
                        now_str,
                        cid,
                    ),
                )
            self._redirect(f"/complaint/{cid}?msg=rechecked")
            return

        m_status = re.match(r"^/complaint/(\d+)/update-status$", path)
        if m_status:
            cid = int(m_status.group(1))
            if not user or user.get("role") != "inspector":
                self._redirect(f"/complaint/{cid}?msg=inspector_only")
                return
            form = self._read_form()
            new_status = form.get("status", "Needs Improvement")
            if new_status not in views.STATUSES:
                new_status = "Needs Improvement"
            notes = form.get("inspector_notes", "")
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            with db.get_conn() as conn:
                conn.execute(
                    "UPDATE complaints SET status = ?, inspector_notes = ?, updated_at = ? WHERE id = ?",
                    (new_status, notes, now_str, cid),
                )
            self._redirect(f"/complaint/{cid}?msg=status_updated")
            return

        self._send_html(views.render_page("Not Found", '<div class="container section-space"><div class="card"><h2>Endpoint not found</h2></div></div>', user=user), 404)


def run() -> None:
    db.init_db()
    server = ThreadingHTTPServer((HOST, PORT), FoodSafetyHandler)
    print("=" * 60)
    print("  Food Safety Department Portal is running!")
    print(f"  Open: http://{HOST}:{PORT}")
    print("  Demo Citizen Login:   user@example.com / user123")
    print("  Demo Inspector Login: inspector@foodsafety.gov / inspector123")
    print("  Press Ctrl+C to stop.")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run()
