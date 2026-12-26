"""
Food Safety Department - Database Layer (SQLite)
------------------------------------------------
Zero-dependency SQLite schema, password hashing (PBKDF2-HMAC-SHA256),
session storage, and realistic initial seed data.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta
from typing import Any

from ai_checker import analyze_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "food_safety.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, stored_hash)


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                phone TEXT DEFAULT '',
                role TEXT NOT NULL DEFAULT 'citizen',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference_code TEXT NOT NULL UNIQUE,
                user_id INTEGER,
                complainant_name TEXT NOT NULL,
                complainant_email TEXT NOT NULL,
                complainant_phone TEXT DEFAULT '',
                establishment_name TEXT NOT NULL,
                establishment_type TEXT NOT NULL,
                address TEXT NOT NULL,
                zone TEXT NOT NULL,
                category TEXT NOT NULL,
                incident_date TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Needs Improvement',
                inspector_notes TEXT DEFAULT '',
                ai_verdict TEXT DEFAULT '',
                ai_risk_score INTEGER DEFAULT 0,
                ai_confidence INTEGER DEFAULT 0,
                ai_summary TEXT DEFAULT '',
                ai_findings_json TEXT DEFAULT '[]',
                ai_recommendations_json TEXT DEFAULT '[]',
                ai_engine TEXT DEFAULT 'FoodSafety Local AI v1.0',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS ai_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                establishment TEXT DEFAULT '',
                category TEXT NOT NULL,
                report_text TEXT NOT NULL,
                verdict TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                confidence INTEGER NOT NULL,
                summary TEXT NOT NULL,
                findings_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                engine TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
            );
            """
        )

        # Seed demo accounts and sample complaints if database is empty
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            _seed_data(conn)


def _seed_data(conn: sqlite3.Connection) -> None:
    now = datetime.now()
    inspector_created = (now - timedelta(days=45)).strftime("%Y-%m-%d %H:%M")

    conn.execute(
        """
        INSERT INTO users (full_name, email, password_hash, phone, role, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("Dr. Maya Patel (Chief Inspector)", "inspector@foodsafety.gov", hash_password("inspector123"), "555-0100", "inspector", inspector_created),
    )
    citizen_cur = conn.execute(
        """
        INSERT INTO users (full_name, email, password_hash, phone, role, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("Alex Carter", "user@example.com", hash_password("user123"), "555-0192", "citizen", inspector_created),
    )
    citizen_id = citizen_cur.lastrowid

    other_cur = conn.execute(
        """
        INSERT INTO users (full_name, email, password_hash, phone, role, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("Priya Nair", "priya.nair@example.com", hash_password("priya123"), "555-0148", "citizen", inspector_created),
    )
    other_id = other_cur.lastrowid

    samples: list[dict[str, Any]] = [
        {
            "user_id": citizen_id,
            "name": "Alex Carter",
            "email": "user@example.com",
            "phone": "555-0192",
            "establishment": "Metro Spice Diner",
            "est_type": "Restaurant",
            "address": "142 Market Street, Downtown",
            "zone": "Central District",
            "category": "Pest Infestation",
            "days_ago": 2,
            "description": "Observed two cockroaches near the open kitchen counter and dirty kitchen floor with grease buildup. Garbage bin had no lid next to food prep area.",
            "status": "Fail",
            "notes": "Immediate abatement order issued. Kitchen suspended for 48 hours pending certified pest treatment and deep clean.",
        },
        {
            "user_id": citizen_id,
            "name": "Alex Carter",
            "email": "user@example.com",
            "phone": "555-0192",
            "establishment": "Blue Harbor Fresh Bakery",
            "est_type": "Bakery",
            "address": "88 Pier Avenue",
            "zone": "Harbor Zone",
            "category": "Routine Inspection",
            "days_ago": 4,
            "description": "Follow-up visit showed a clean kitchen, spotless display counters, proper temperature maintained in pastry chillers, valid license displayed, and staff wearing gloves and hairnets. No issues found.",
            "status": "Pass",
            "notes": "Passed full inspection with A-grade hygiene rating. Next routine check in 6 months.",
        },
        {
            "user_id": other_id,
            "name": "Priya Nair",
            "email": "priya.nair@example.com",
            "phone": "555-0148",
            "establishment": "GreenLeaf Market & Deli",
            "est_type": "Grocery Store",
            "address": "310 Oakwood Blvd",
            "zone": "North Ward",
            "category": "Temperature / Storage",
            "days_ago": 6,
            "description": "Dairy display fridge felt slightly warm and milk cartons were lukewarm. Missing temperature log sheet for the morning shift and minor clutter near storage shelves. Needs improvement before next audit.",
            "status": "Needs Improvement",
            "notes": "Store manager instructed to service chiller thermostat and submit daily temperature logs within 10 days.",
        },
        {
            "user_id": other_id,
            "name": "Priya Nair",
            "email": "priya.nair@example.com",
            "phone": "555-0148",
            "establishment": "Sunset Express Grill",
            "est_type": "Fast Food",
            "address": "519 Station Road",
            "zone": "West End",
            "category": "Foodborne Illness",
            "days_ago": 1,
            "description": "Multiple customers reported vomiting and food poisoning symptoms after eating undercooked chicken wraps. Possible cross-contamination observed on prep board.",
            "status": "Fail",
            "notes": "Samples sent to Public Health Lab. Urgent emergency inspection completed; stop-service notice active.",
        },
        {
            "user_id": citizen_id,
            "name": "Alex Carter",
            "email": "user@example.com",
            "phone": "555-0192",
            "establishment": "Oak Terrace Cafe",
            "est_type": "Cafe",
            "address": "74 Elm Street",
            "zone": "Central District",
            "category": "Hygiene & Sanitation",
            "days_ago": 9,
            "description": "Soap dispenser at handwashing station was empty and two plates had minor chips. Peeling paint observed near back storage door. Otherwise dining area was tidy.",
            "status": "Needs Improvement",
            "notes": "Minor operational deficiencies logged. 14-day compliance window granted.",
        },
        {
            "user_id": other_id,
            "name": "Priya Nair",
            "email": "priya.nair@example.com",
            "phone": "555-0148",
            "establishment": "PureValley Dairy Co.",
            "est_type": "Food Processor",
            "address": "12 Industrial Park Way",
            "zone": "East Park",
            "category": "Routine Inspection",
            "days_ago": 11,
            "description": "All pasteurization records verified, cold chain intact, sanitary stainless steel lines, staff trained and compliant, valid license and up-to-date permit confirmed. Passed inspection.",
            "status": "Pass",
            "notes": "Exemplary documentation and sanitation standards. Certificate renewed.",
        },
        {
            "user_id": citizen_id,
            "name": "Alex Carter",
            "email": "user@example.com",
            "phone": "555-0192",
            "establishment": "Corner Stop Minimart",
            "est_type": "Grocery Store",
            "address": "204 Pine Avenue",
            "zone": "South Side",
            "category": "Expired / Spoiled Food",
            "days_ago": 5,
            "description": "Found expired yogurt packs and mold on packaged bread loaves still placed on retail shelves. Some products had sell-by date passed by over a week.",
            "status": "Fail",
            "notes": "Expired stock immediately seized and destroyed. Written warning and penalty assessment issued.",
        },
        {
            "user_id": other_id,
            "name": "Priya Nair",
            "email": "priya.nair@example.com",
            "phone": "555-0148",
            "establishment": "Silver Spoon Catering",
            "est_type": "Catering Service",
            "address": "901 Civic Plaza",
            "zone": "Central District",
            "category": "Allergen / Labeling",
            "days_ago": 8,
            "description": "Bulk sandwich trays were missing allergen labels and nut warning signage. Staff followed hygiene protocol otherwise and food looked fresh and properly stored.",
            "status": "Needs Improvement",
            "notes": "Required to print standardized allergen tags for all catered orders before closing ticket.",
        },
        {
            "user_id": other_id,
            "name": "Priya Nair",
            "email": "priya.nair@example.com",
            "phone": "555-0148",
            "establishment": "Oceanview Family Diner",
            "est_type": "Restaurant",
            "address": "16 Beachfront Road",
            "zone": "Harbor Zone",
            "category": "Routine Inspection",
            "days_ago": 14,
            "description": "Clean kitchen, fresh ingredients properly stored and labeled correctly, pest-free storage room, and handwashing station stocked. Satisfactory and compliant.",
            "status": "Pass",
            "notes": "No violations noted during quarterly review.",
        },
    ]

    for idx, item in enumerate(samples, start=1):
        created_dt = now - timedelta(days=item["days_ago"], hours=idx * 2)
        created_str = created_dt.strftime("%Y-%m-%d %H:%M")
        incident_str = created_dt.strftime("%Y-%m-%d")
        ref_code = f"FSD-{created_dt.year}-{1000 + idx}"

        ai = analyze_report(item["description"], item["category"], item["establishment"])

        conn.execute(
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
                item["user_id"],
                item["name"],
                item["email"],
                item["phone"],
                item["establishment"],
                item["est_type"],
                item["address"],
                item["zone"],
                item["category"],
                incident_str,
                item["description"],
                item["status"],
                item["notes"],
                ai["verdict"],
                ai["risk_score"],
                ai["confidence"],
                ai["summary"],
                json.dumps(ai["findings"]),
                json.dumps(ai["recommendations"]),
                ai["engine"],
                created_str,
                created_str,
            ),
        )


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
            (token, user_id, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
    return token


def delete_session(token: str) -> None:
    if not token:
        return
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def get_user_by_session(token: str) -> dict[str, Any] | None:
    if not token:
        return None
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.full_name, u.email, u.phone, u.role, u.created_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        return dict(row) if row else None


def get_status_counts(user_id: int | None = None) -> dict[str, int]:
    where = "WHERE user_id = ?" if user_id is not None else ""
    params = (user_id,) if user_id is not None else ()
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT status, COUNT(*) as cnt FROM complaints {where} GROUP BY status",
            params,
        ).fetchall()
    counts = {"total": 0, "Pass": 0, "Needs Improvement": 0, "Fail": 0}
    for r in rows:
        counts[r["status"]] = r["cnt"]
        counts["total"] += r["cnt"]
    return counts


def get_zone_stats() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT zone,
                   COUNT(*) AS total,
                   SUM(CASE WHEN status='Pass' THEN 1 ELSE 0 END) AS pass_cnt,
                   SUM(CASE WHEN status='Needs Improvement' THEN 1 ELSE 0 END) AS improve_cnt,
                   SUM(CASE WHEN status='Fail' THEN 1 ELSE 0 END) AS fail_cnt
            FROM complaints
            GROUP BY zone
            ORDER BY total DESC, zone ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def generate_reference_code(conn: sqlite3.Connection) -> str:
    year = datetime.now().year
    max_id = conn.execute("SELECT COALESCE(MAX(id), 0) FROM complaints").fetchone()[0]
    return f"FSD-{year}-{1001 + max_id}"


def row_to_complaint(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    try:
        item["ai_findings"] = json.loads(item.get("ai_findings_json") or "[]")
    except json.JSONDecodeError:
        item["ai_findings"] = []
    try:
        item["ai_recommendations"] = json.loads(item.get("ai_recommendations_json") or "[]")
    except json.JSONDecodeError:
        item["ai_recommendations"] = []
    return item
