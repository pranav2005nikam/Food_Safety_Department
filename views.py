"""
Food Safety Department - HTML View Renderer
-------------------------------------------
Clean blue-and-white government portal templates with safe HTML escaping,
custom inline SVG charts (zero CDN dependencies), and print-ready reports.
"""

from __future__ import annotations

import html
from typing import Any

CATEGORIES = [
    "Foodborne Illness",
    "Pest Infestation",
    "Expired / Spoiled Food",
    "Contamination / Foreign Object",
    "Hygiene & Sanitation",
    "Temperature / Storage",
    "Allergen / Labeling",
    "Licensing / Permit",
    "Routine Inspection",
    "General Complaint",
]

ESTABLISHMENT_TYPES = [
    "Restaurant",
    "Fast Food",
    "Cafe",
    "Bakery",
    "Grocery Store",
    "Catering Service",
    "Food Processor",
    "Street Food Vendor",
    "Hotel Kitchen",
]

ZONES = [
    "Central District",
    "Harbor Zone",
    "North Ward",
    "South Side",
    "East Park",
    "West End",
]

STATUSES = ["Pass", "Needs Improvement", "Fail"]


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def status_slug(status: str) -> str:
    s = (status or "").lower()
    if s == "pass":
        return "pass"
    if s == "fail":
        return "fail"
    return "improve"


def status_badge(status: str) -> str:
    slug = status_slug(status)
    return f'<span class="badge badge-{slug}">{esc(status or "Needs Improvement")}</span>'


def risk_color(score: int) -> str:
    if score >= 62:
        return "#dc2626"
    if score >= 30:
        return "#d97706"
    return "#059669"


def mask_email(email: str) -> str:
    if "@" not in email:
        return "Protected"
    name, domain = email.split("@", 1)
    prefix = name[:2] if len(name) >= 2 else name[:1]
    return f"{prefix}***@{domain}"


def shield_svg(size: int = 34) -> str:
    return f"""
    <svg width="{size}" height="{size}" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M20 3L6 8.5V19.2C6 28.4 11.9 35.9 20 38C28.1 35.9 34 28.4 34 19.2V8.5L20 3Z" fill="#ffffff" fill-opacity="0.18" stroke="#ffffff" stroke-width="2.2"/>
      <path d="M14 20.5L18.2 24.7L26.5 15.5" stroke="#ffffff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    """


def donut_svg(pass_cnt: int, improve_cnt: int, fail_cnt: int) -> str:
    total = pass_cnt + improve_cnt + fail_cnt
    radius = 68
    circumference = 2 * 3.14159265 * radius
    if total == 0:
        return f"""
        <svg viewBox="0 0 180 180" class="donut-svg" role="img" aria-label="No complaint data yet">
          <circle cx="90" cy="90" r="{radius}" fill="none" stroke="#dbeafe" stroke-width="22"/>
          <text x="90" y="88" text-anchor="middle" class="donut-num">0</text>
          <text x="90" y="108" text-anchor="middle" class="donut-label">Total</text>
        </svg>
        """

    p_len = (pass_cnt / total) * circumference
    i_len = (improve_cnt / total) * circumference
    f_len = (fail_cnt / total) * circumference

    p_offset = 0
    i_offset = -p_len
    f_offset = -(p_len + i_len)

    return f"""
    <svg viewBox="0 0 180 180" class="donut-svg" role="img" aria-label="Complaints breakdown: {pass_cnt} pass, {improve_cnt} needs improvement, {fail_cnt} fail">
      <circle cx="90" cy="90" r="{radius}" fill="none" stroke="#e2e8f0" stroke-width="22"/>
      <circle cx="90" cy="90" r="{radius}" fill="none" stroke="#10b981" stroke-width="22"
              stroke-dasharray="{p_len:.2f} {circumference:.2f}" stroke-dashoffset="{p_offset:.2f}"
              transform="rotate(-90 90 90)"/>
      <circle cx="90" cy="90" r="{radius}" fill="none" stroke="#f59e0b" stroke-width="22"
              stroke-dasharray="{i_len:.2f} {circumference:.2f}" stroke-dashoffset="{i_offset:.2f}"
              transform="rotate(-90 90 90)"/>
      <circle cx="90" cy="90" r="{radius}" fill="none" stroke="#ef4444" stroke-width="22"
              stroke-dasharray="{f_len:.2f} {circumference:.2f}" stroke-dashoffset="{f_offset:.2f}"
              transform="rotate(-90 90 90)"/>
      <text x="90" y="88" text-anchor="middle" class="donut-num">{total}</text>
      <text x="90" y="108" text-anchor="middle" class="donut-label">Complaints</text>
    </svg>
    """


def render_page(
    title: str,
    body_html: str,
    user: dict[str, Any] | None = None,
    active_nav: str = "",
    flash: tuple[str, str] | None = None,
    body_class: str = "",
) -> str:
    def nav_cls(key: str) -> str:
        return "nav-link active" if active_nav == key else "nav-link"

    if user:
        role_label = "Inspector" if user.get("role") == "inspector" else "Citizen"
        auth_html = f"""
          <a href="/my-complaints" class="{nav_cls('my')}">My Complaints</a>
          <div class="nav-user">
            <span class="user-pill">{esc(role_label)}</span>
            <span class="user-name">{esc(user['full_name'].split(' ')[0])}</span>
            <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
          </div>
        """
    else:
        auth_html = """
          <a href="/login" class="btn btn-outline-light btn-sm">Complaint Login</a>
          <a href="/register" class="btn btn-white btn-sm">Register</a>
        """

    flash_html = ""
    if flash:
        kind, msg = flash
        flash_html = f'<div class="container"><div class="alert alert-{esc(kind)}">{esc(msg)}</div></div>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)} | Food Safety Department</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body class="{esc(body_class)}">
  <header class="site-header no-print">
    <div class="gov-strip">
      <div class="container gov-strip-inner">
        <span>Official Public Health &amp; Food Safety Inspection Portal</span>
        <span>24/7 Food Safety Helpline: <strong>1800-555-FOOD</strong></span>
      </div>
    </div>
    <nav class="navbar">
      <div class="container nav-inner">
        <a href="/" class="brand">
          {shield_svg(36)}
          <div class="brand-text">
            <strong>Food Safety Department</strong>
            <small>Public Inspection &amp; Complaint Portal</small>
          </div>
        </a>
        <div class="nav-links">
          <a href="/" class="{nav_cls('home')}">Home</a>
          <a href="/dashboard" class="{nav_cls('dashboard')}">Dashboard</a>
          <a href="/ai-checker" class="{nav_cls('ai')}">AI Checker</a>
          <a href="/submit" class="{nav_cls('submit')}">File Complaint</a>
          {auth_html}
        </div>
      </div>
    </nav>
  </header>

  {flash_html}

  <main class="main-content">
    {body_html}
  </main>

  <footer class="site-footer no-print">
    <div class="container footer-inner">
      <div>
        <strong>Food Safety Department</strong>
        <p>Protecting public health through transparent food inspections, citizen complaints, and AI-assisted report verification.</p>
      </div>
      <div class="footer-links">
        <a href="/">Home</a>
        <a href="/dashboard">Complaints Dashboard</a>
        <a href="/ai-checker">AI Report Checker</a>
        <a href="/submit">Submit Complaint</a>
        <a href="/login">User Login</a>
      </div>
    </div>
    <div class="footer-bottom">
      <div class="container">&copy; 2026 Food Safety Department &middot; Built with Python &amp; SQLite</div>
    </div>
  </footer>

  <script src="/static/app.js"></script>
</body>
</html>"""


def render_home(
    counts: dict[str, int],
    recent_complaints: list[dict[str, Any]],
    user: dict[str, Any] | None,
    user_count: int = 0,
    flash: tuple[str, str] | None = None,
) -> str:
    total = counts["total"]
    pass_cnt = counts["Pass"]
    imp_cnt = counts["Needs Improvement"]
    fail_cnt = counts["Fail"]

    pass_pct = round((pass_cnt / total) * 100) if total else 0
    imp_pct = round((imp_cnt / total) * 100) if total else 0
    fail_pct = round((fail_cnt / total) * 100) if total else 0

    user_banner = ""
    if user:
        user_banner = f"""
        <div class="user-summary-strip">
          <div>
            <strong>Welcome back, {esc(user['full_name'])}!</strong>
            <span>You have filed <strong>{user_count}</strong> complaint(s) under your account.</span>
          </div>
          <div class="strip-actions">
            <a href="/my-complaints" class="btn btn-primary btn-sm">View My Complaints ({user_count})</a>
            <a href="/submit" class="btn btn-outline-blue btn-sm">+ New Complaint</a>
          </div>
        </div>
        """

    recent_rows = ""
    for c in recent_complaints:
        recent_rows += f"""
        <tr>
          <td><a href="/complaint/{c['id']}" class="ref-link">{esc(c['reference_code'])}</a></td>
          <td><strong>{esc(c['establishment_name'])}</strong><div class="subtext">{esc(c['zone'])}</div></td>
          <td>{esc(c['category'])}</td>
          <td>{status_badge(c['status'])}</td>
          <td><span class="risk-chip" style="color:{risk_color(c['ai_risk_score'])}">{c['ai_risk_score']}/100</span></td>
          <td class="text-right">
            <a href="/complaint/{c['id']}/report" class="btn btn-outline-blue btn-xs">Print</a>
          </td>
        </tr>
        """

    body = f"""
    <section class="hero-section">
      <div class="container hero-grid">
        <div class="hero-copy">
          <div class="eyebrow-pill">Official Food Safety Portal</div>
          <h1>Ensuring Safe Food for Every Community</h1>
          <p class="hero-subtitle">
            File citizen food safety complaints, track how many complaints are registered,
            inspect <strong>Pass</strong>, <strong>Needs Improvement</strong>, and <strong>Fail</strong>
            dashboard metrics, verify reports with our built-in <strong>AI Checker</strong>,
            and print official complaint reports instantly.
          </p>
          <div class="hero-actions">
            <a href="/submit" class="btn btn-white btn-lg">File a Complaint</a>
            <a href="/login" class="btn btn-outline-light btn-lg">User Complaint Login</a>
            <a href="/dashboard" class="btn btn-glass btn-lg">Open Dashboard</a>
          </div>
          <div class="hero-trust">
            <span>&#10003; Real-Time Complaint Counter</span>
            <span>&#10003; AI Risk Analysis</span>
            <span>&#10003; Printable Official Reports</span>
          </div>
        </div>

        <div class="hero-panel">
          <div class="panel-header">
            <span>Live Complaint Registry</span>
            <span class="live-dot">LIVE</span>
          </div>
          <div class="hero-total">
            <span class="hero-total-num">{total}</span>
            <span class="hero-total-label">Total Complaints Recorded</span>
          </div>
          <div class="hero-mini-grid">
            <a href="/dashboard?status=Pass" class="mini-stat mini-pass">
              <strong>{pass_cnt}</strong>
              <span>Pass ({pass_pct}%)</span>
            </a>
            <a href="/dashboard?status=Needs+Improvement" class="mini-stat mini-improve">
              <strong>{imp_cnt}</strong>
              <span>Needs Improvement ({imp_pct}%)</span>
            </a>
            <a href="/dashboard?status=Fail" class="mini-stat mini-fail">
              <strong>{fail_cnt}</strong>
              <span>Fail ({fail_pct}%)</span>
            </a>
          </div>
          <a href="/ai-checker" class="hero-ai-link">
            Run AI Report Verification System &rarr;
          </a>
        </div>
      </div>
    </section>

    <div class="container section-space">
      {user_banner}

      <div class="stats-grid-4">
        <div class="stat-card stat-blue">
          <span class="stat-label">Total Complaints</span>
          <strong class="stat-value">{total}</strong>
          <small>Registered in system</small>
        </div>
        <div class="stat-card stat-green">
          <span class="stat-label">Pass / Compliant</span>
          <strong class="stat-value">{pass_cnt}</strong>
          <small>{pass_pct}% of all reports</small>
        </div>
        <div class="stat-card stat-amber">
          <span class="stat-label">Needs Improvement</span>
          <strong class="stat-value">{imp_cnt}</strong>
          <small>{imp_pct}% require follow-up</small>
        </div>
        <div class="stat-card stat-red">
          <span class="stat-label">Fail / Action Required</span>
          <strong class="stat-value">{fail_cnt}</strong>
          <small>{fail_pct}% critical violations</small>
        </div>
      </div>

      <section class="features-grid">
        <article class="feature-card">
          <div class="feature-icon">&#128100;</div>
          <h3>User Complaint Login</h3>
          <p>Sign in to file new complaints, view exactly how many complaints you have submitted, and monitor inspection outcomes.</p>
          <a href="/login" class="feature-link">Login to Portal &rarr;</a>
        </article>
        <article class="feature-card">
          <div class="feature-icon">&#128202;</div>
          <h3>Pass / Fail Dashboard</h3>
          <p>Visual breakdown of Pass, Needs Improvement, and Fail cases with zone analytics, search, and instant status filters.</p>
          <a href="/dashboard" class="feature-link">View Dashboard &rarr;</a>
        </article>
        <article class="feature-card">
          <div class="feature-icon">&#129302;</div>
          <h3>AI Report Checker</h3>
          <p>Automated NLP hazard analysis scores report risk (0–100), detects violations, and suggests inspector actions immediately.</p>
          <a href="/ai-checker" class="feature-link">Check a Report &rarr;</a>
        </article>
        <article class="feature-card">
          <div class="feature-icon">&#128424;</div>
          <h3>Printable Official Report</h3>
          <p>Generate clean, formatted Food Safety Department complaint reports ready to print or save as PDF with one click.</p>
          <a href="/dashboard" class="feature-link">Print Reports &rarr;</a>
        </article>
      </section>

      <section class="card">
        <div class="card-header">
          <div>
            <h2>Recent Food Safety Complaints</h2>
            <p class="muted">Latest entries verified by the department and AI screening engine.</p>
          </div>
          <a href="/dashboard" class="btn btn-primary btn-sm">View All ({total})</a>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Ref ID</th>
                <th>Establishment</th>
                <th>Category</th>
                <th>Status</th>
                <th>AI Risk</th>
                <th class="text-right">Report</th>
              </tr>
            </thead>
            <tbody>
              {recent_rows or '<tr><td colspan="6" class="empty-cell">No complaints recorded yet.</td></tr>'}
            </tbody>
          </table>
        </div>
      </section>
    </div>
    """
    return render_page("Home", body, user=user, active_nav="home", flash=flash)


def render_login(next_url: str = "/my-complaints", error: str = "", flash: tuple[str, str] | None = None) -> str:
    err_html = f'<div class="alert alert-danger">{esc(error)}</div>' if error else ""
    body = f"""
    <div class="container auth-wrap">
      <div class="auth-card">
        <div class="auth-header">
          <h2>Complaint Portal Login</h2>
          <p>Sign in to file complaints, check your complaint count, or manage inspections.</p>
        </div>
        {err_html}
        <form method="POST" action="/login" class="form-stack">
          <input type="hidden" name="next" value="{esc(next_url)}">
          <div class="form-group">
            <label for="email">Email Address</label>
            <input type="email" id="email" name="email" required placeholder="you@example.com" autofocus>
          </div>
          <div class="form-group">
            <label for="password">Password</label>
            <input type="password" id="password" name="password" required placeholder="Enter your password">
          </div>
          <button type="submit" class="btn btn-primary btn-block btn-lg">Sign In</button>
        </form>
        <p class="auth-switch">Don't have an account? <a href="/register">Create a Citizen Account</a></p>

        <div class="demo-box">
          <div class="demo-title">Demo Accounts (Click to Autofill)</div>
          <div class="demo-grid">
            <button type="button" class="demo-btn" data-fill-email="user@example.com" data-fill-pass="user123">
              <strong>Citizen User</strong>
              <span>user@example.com / user123</span>
            </button>
            <button type="button" class="demo-btn" data-fill-email="inspector@foodsafety.gov" data-fill-pass="inspector123">
              <strong>Chief Inspector</strong>
              <span>inspector@foodsafety.gov / inspector123</span>
            </button>
          </div>
        </div>
      </div>
    </div>
    """
    return render_page("Login", body, active_nav="login", flash=flash)


def render_register(error: str = "", form_data: dict[str, str] | None = None) -> str:
    d = form_data or {}
    err_html = f'<div class="alert alert-danger">{esc(error)}</div>' if error else ""
    body = f"""
    <div class="container auth-wrap">
      <div class="auth-card">
        <div class="auth-header">
          <h2>Register Citizen Account</h2>
          <p>Create an account to submit food safety complaints and track status updates.</p>
        </div>
        {err_html}
        <form method="POST" action="/register" class="form-stack">
          <div class="form-group">
            <label for="full_name">Full Name</label>
            <input type="text" id="full_name" name="full_name" required value="{esc(d.get('full_name', ''))}" placeholder="e.g., Jordan Lee">
          </div>
          <div class="form-group">
            <label for="email">Email Address</label>
            <input type="email" id="email" name="email" required value="{esc(d.get('email', ''))}" placeholder="jordan@example.com">
          </div>
          <div class="form-group">
            <label for="phone">Phone Number (optional)</label>
            <input type="text" id="phone" name="phone" value="{esc(d.get('phone', ''))}" placeholder="555-0199">
          </div>
          <div class="form-row-2">
            <div class="form-group">
              <label for="password">Password</label>
              <input type="password" id="password" name="password" required minlength="6" placeholder="Min. 6 characters">
            </div>
            <div class="form-group">
              <label for="confirm_password">Confirm Password</label>
              <input type="password" id="confirm_password" name="confirm_password" required minlength="6" placeholder="Repeat password">
            </div>
          </div>
          <button type="submit" class="btn btn-primary btn-block btn-lg">Create Account</button>
        </form>
        <p class="auth-switch">Already registered? <a href="/login">Sign In here</a></p>
      </div>
    </div>
    """
    return render_page("Register", body, active_nav="login")


def render_dashboard(
    counts: dict[str, int],
    zone_stats: list[dict[str, Any]],
    complaints: list[dict[str, Any]],
    user: dict[str, Any] | None,
    filters: dict[str, str],
    flash: tuple[str, str] | None = None,
) -> str:
    total = counts["total"]
    pass_cnt = counts["Pass"]
    imp_cnt = counts["Needs Improvement"]
    fail_cnt = counts["Fail"]

    pass_pct = round((pass_cnt / total) * 100) if total else 0
    imp_pct = round((imp_cnt / total) * 100) if total else 0
    fail_pct = round((fail_cnt / total) * 100) if total else 0

    zone_bars_html = ""
    for z in zone_stats:
        zt = z["total"] or 1
        pw = (z["pass_cnt"] / zt) * 100
        iw = (z["improve_cnt"] / zt) * 100
        fw = (z["fail_cnt"] / zt) * 100
        zone_bars_html += f"""
        <div class="zone-row">
          <div class="zone-meta">
            <strong>{esc(z['zone'])}</strong>
            <span>{z['total']} complaint(s) &middot; {z['pass_cnt']}P / {z['improve_cnt']}I / {z['fail_cnt']}F</span>
          </div>
          <div class="stacked-bar">
            <span class="seg-pass" style="width:{pw:.1f}%" title="Pass: {z['pass_cnt']}"></span>
            <span class="seg-improve" style="width:{iw:.1f}%" title="Needs Improvement: {z['improve_cnt']}"></span>
            <span class="seg-fail" style="width:{fw:.1f}%" title="Fail: {z['fail_cnt']}"></span>
          </div>
        </div>
        """

    cur_status = filters.get("status", "")
    cur_cat = filters.get("category", "")
    cur_q = filters.get("q", "")

    status_options = '<option value="">All Statuses</option>' + "".join(
        f'<option value="{esc(s)}" {"selected" if cur_status == s else ""}>{esc(s)}</option>'
        for s in STATUSES
    )
    cat_options = '<option value="">All Categories</option>' + "".join(
        f'<option value="{esc(c)}" {"selected" if cur_cat == c else ""}>{esc(c)}</option>'
        for c in CATEGORIES
    )

    def tab_cls(val: str) -> str:
        return "filter-tab active" if cur_status == val else "filter-tab"

    rows_html = ""
    for c in complaints:
        r_score = int(c.get("ai_risk_score") or 0)
        rows_html += f"""
        <tr>
          <td>
            <a href="/complaint/{c['id']}" class="ref-link">{esc(c['reference_code'])}</a>
            <div class="subtext">{esc(c['incident_date'])}</div>
          </td>
          <td>
            <strong>{esc(c['establishment_name'])}</strong>
            <div class="subtext">{esc(c['establishment_type'])} &middot; {esc(c['zone'])}</div>
          </td>
          <td>{esc(c['category'])}</td>
          <td>{status_badge(c['status'])}</td>
          <td>
            <div class="ai-cell">
              {status_badge(c['ai_verdict'] or 'Needs Improvement')}
              <div class="mini-risk-bar">
                <span style="width:{r_score}%; background:{risk_color(r_score)}"></span>
              </div>
              <small>{r_score}/100 risk</small>
            </div>
          </td>
          <td class="text-right action-cell">
            <a href="/complaint/{c['id']}" class="btn btn-primary btn-xs">Inspect</a>
            <a href="/complaint/{c['id']}/report" class="btn btn-outline-blue btn-xs">Print</a>
          </td>
        </tr>
        """

    body = f"""
    <div class="container section-space">
      <div class="page-heading">
        <div>
          <h1>Complaints Dashboard</h1>
          <p class="muted">Real-time overview of Pass, Needs Improvement, and Fail inspection outcomes.</p>
        </div>
        <div class="heading-actions">
          <a href="/ai-checker" class="btn btn-outline-blue">AI Report Checker</a>
          <a href="/submit" class="btn btn-primary">+ File Complaint</a>
        </div>
      </div>

      <div class="stats-grid-4">
        <a href="/dashboard" class="stat-card stat-blue">
          <span class="stat-label">Total Complaints</span>
          <strong class="stat-value">{total}</strong>
          <small>Click to show all</small>
        </a>
        <a href="/dashboard?status=Pass" class="stat-card stat-green">
          <span class="stat-label">Pass</span>
          <strong class="stat-value">{pass_cnt}</strong>
          <small>{pass_pct}% compliant</small>
        </a>
        <a href="/dashboard?status=Needs+Improvement" class="stat-card stat-amber">
          <span class="stat-label">Needs Improvement</span>
          <strong class="stat-value">{imp_cnt}</strong>
          <small>{imp_pct}% follow-up needed</small>
        </a>
        <a href="/dashboard?status=Fail" class="stat-card stat-red">
          <span class="stat-label">Fail</span>
          <strong class="stat-value">{fail_cnt}</strong>
          <small>{fail_pct}% violations</small>
        </a>
      </div>

      <div class="dashboard-charts-grid">
        <div class="card chart-card">
          <h2>Status Distribution</h2>
          <div class="donut-layout">
            {donut_svg(pass_cnt, imp_cnt, fail_cnt)}
            <div class="legend-list">
              <div class="legend-item">
                <span class="dot dot-green"></span>
                <div><strong>Pass</strong><small>{pass_cnt} ({pass_pct}%)</small></div>
              </div>
              <div class="legend-item">
                <span class="dot dot-amber"></span>
                <div><strong>Needs Improvement</strong><small>{imp_cnt} ({imp_pct}%)</small></div>
              </div>
              <div class="legend-item">
                <span class="dot dot-red"></span>
                <div><strong>Fail</strong><small>{fail_cnt} ({fail_pct}%)</small></div>
              </div>
            </div>
          </div>
        </div>

        <div class="card chart-card">
          <h2>Complaints by Zone</h2>
          <div class="zone-list">
            {zone_bars_html or '<p class="muted">No zone data yet.</p>'}
          </div>
          <div class="inline-legend">
            <span><i class="dot dot-green"></i> Pass</span>
            <span><i class="dot dot-amber"></i> Needs Improvement</span>
            <span><i class="dot dot-red"></i> Fail</span>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div class="filter-tabs">
            <a href="/dashboard" class="{tab_cls('')}">All ({total})</a>
            <a href="/dashboard?status=Pass" class="{tab_cls('Pass')}">Pass ({pass_cnt})</a>
            <a href="/dashboard?status=Needs+Improvement" class="{tab_cls('Needs Improvement')}">Needs Improvement ({imp_cnt})</a>
            <a href="/dashboard?status=Fail" class="{tab_cls('Fail')}">Fail ({fail_cnt})</a>
          </div>
          <button type="button" class="btn btn-outline-blue btn-sm no-print" onclick="window.print()">Print Summary</button>
        </div>

        <form method="GET" action="/dashboard" class="search-bar no-print">
          <input type="text" name="q" value="{esc(cur_q)}" placeholder="Search by establishment, Ref ID, address, or description...">
          <select name="status">{status_options}</select>
          <select name="category">{cat_options}</select>
          <button type="submit" class="btn btn-primary">Filter</button>
          <a href="/dashboard" class="btn btn-ghost">Reset</a>
        </form>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Ref / Date</th>
                <th>Establishment</th>
                <th>Category</th>
                <th>Status</th>
                <th>AI Check</th>
                <th class="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows_html or '<tr><td colspan="6" class="empty-cell">No complaints match your filters.</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """
    return render_page("Dashboard", body, user=user, active_nav="dashboard", flash=flash)


def render_submit(user: dict[str, Any], error: str = "", form_data: dict[str, str] | None = None) -> str:
    d = form_data or {}
    err_html = f'<div class="alert alert-danger">{esc(error)}</div>' if error else ""

    cat_opts = "".join(
        f'<option value="{esc(c)}" {"selected" if d.get("category") == c else ""}>{esc(c)}</option>'
        for c in CATEGORIES
    )
    type_opts = "".join(
        f'<option value="{esc(t)}" {"selected" if d.get("establishment_type") == t else ""}>{esc(t)}</option>'
        for t in ESTABLISHMENT_TYPES
    )
    zone_opts = "".join(
        f'<option value="{esc(z)}" {"selected" if d.get("zone") == z else ""}>{esc(z)}</option>'
        for z in ZONES
    )

    body = f"""
    <div class="container section-space narrow-container">
      <div class="page-heading">
        <div>
          <h1>File a Food Safety Complaint</h1>
          <p class="muted">Our AI Checker automatically screens your report upon submission to help prioritize inspections.</p>
        </div>
      </div>

      {err_html}

      <div class="card">
        <form method="POST" action="/submit" id="complaintForm" class="form-stack">
          <div class="form-section-title">1. Establishment Details</div>
          <div class="form-row-2">
            <div class="form-group">
              <label for="establishment_name">Establishment Name *</label>
              <input type="text" id="establishment_name" name="establishment_name" required
                     value="{esc(d.get('establishment_name', ''))}" placeholder="e.g., Sunny Side Bistro">
            </div>
            <div class="form-group">
              <label for="establishment_type">Establishment Type *</label>
              <select id="establishment_type" name="establishment_type">{type_opts}</select>
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label for="address">Street Address *</label>
              <input type="text" id="address" name="address" required
                     value="{esc(d.get('address', ''))}" placeholder="e.g., 210 Main Street">
            </div>
            <div class="form-group">
              <label for="zone">District / Zone *</label>
              <select id="zone" name="zone">{zone_opts}</select>
            </div>
          </div>

          <div class="form-section-title">2. Complaint &amp; Incident Information</div>
          <div class="form-row-2">
            <div class="form-group">
              <label for="category">Violation Category *</label>
              <select id="category" name="category">{cat_opts}</select>
            </div>
            <div class="form-group">
              <label for="incident_date">Date Observed *</label>
              <input type="date" id="incident_date" name="incident_date" required value="{esc(d.get('incident_date', ''))}">
            </div>
          </div>

          <div class="form-group">
            <label for="description">Detailed Report Description *</label>
            <textarea id="description" name="description" rows="6" required
                      placeholder="Describe what you observed (food condition, hygiene, pests, expired items, temperature, staff practices, etc.)...">{esc(d.get('description', ''))}</textarea>
            <small class="help-text">Tip: Click "Preview AI Check" below to see the predicted Pass / Needs Improvement / Fail risk score before submitting.</small>
          </div>

          <div class="inline-ai-actions">
            <button type="button" class="btn btn-outline-blue" id="previewAiBtn">Preview AI Check</button>
            <span id="previewAiStatus" class="muted"></span>
          </div>

          <div id="previewAiResult" class="ai-preview-box hidden"></div>

          <div class="form-section-title">3. Complainant Details (From Your Account)</div>
          <div class="form-row-2">
            <div class="form-group">
              <label>Full Name</label>
              <input type="text" value="{esc(user['full_name'])}" disabled>
            </div>
            <div class="form-group">
              <label>Email Address</label>
              <input type="text" value="{esc(user['email'])}" disabled>
            </div>
          </div>

          <div class="form-actions">
            <button type="submit" class="btn btn-primary btn-lg">Submit Complaint &amp; Run AI Check</button>
            <a href="/dashboard" class="btn btn-ghost btn-lg">Cancel</a>
          </div>
        </form>
      </div>
    </div>
    """
    return render_page("File Complaint", body, user=user, active_nav="submit")


def render_my_complaints(
    user: dict[str, Any],
    user_counts: dict[str, int],
    complaints: list[dict[str, Any]],
    flash: tuple[str, str] | None = None,
) -> str:
    rows_html = ""
    for c in complaints:
        rows_html += f"""
        <tr>
          <td>
            <a href="/complaint/{c['id']}" class="ref-link">{esc(c['reference_code'])}</a>
            <div class="subtext">{esc(c['created_at'])}</div>
          </td>
          <td>
            <strong>{esc(c['establishment_name'])}</strong>
            <div class="subtext">{esc(c['address'])}</div>
          </td>
          <td>{esc(c['category'])}</td>
          <td>{status_badge(c['status'])}</td>
          <td>
            <span class="risk-chip" style="color:{risk_color(c['ai_risk_score'])}">{c['ai_risk_score']}/100</span>
            <div class="subtext">AI: {esc(c['ai_verdict'])}</div>
          </td>
          <td class="text-right action-cell">
            <a href="/complaint/{c['id']}" class="btn btn-primary btn-xs">View</a>
            <a href="/complaint/{c['id']}/report" class="btn btn-outline-blue btn-xs">Print Report</a>
          </td>
        </tr>
        """

    heading = "All Department Complaints (Inspector View)" if user.get("role") == "inspector" else "My Submitted Complaints"
    sub = (
        f"You are logged in as <strong>{esc(user['full_name'])}</strong> ({esc(user['role'].title())}). Total complaints in view: <strong>{user_counts['total']}</strong>."
    )

    body = f"""
    <div class="container section-space">
      <div class="page-heading">
        <div>
          <h1>{heading}</h1>
          <p class="muted">{sub}</p>
        </div>
        <a href="/submit" class="btn btn-primary">+ File New Complaint</a>
      </div>

      <div class="stats-grid-4">
        <div class="stat-card stat-blue">
          <span class="stat-label">Total Complaints</span>
          <strong class="stat-value">{user_counts['total']}</strong>
          <small>Filed under this view</small>
        </div>
        <div class="stat-card stat-green">
          <span class="stat-label">Pass</span>
          <strong class="stat-value">{user_counts['Pass']}</strong>
          <small>Compliant reports</small>
        </div>
        <div class="stat-card stat-amber">
          <span class="stat-label">Needs Improvement</span>
          <strong class="stat-value">{user_counts['Needs Improvement']}</strong>
          <small>Under review / follow-up</small>
        </div>
        <div class="stat-card stat-red">
          <span class="stat-label">Fail</span>
          <strong class="stat-value">{user_counts['Fail']}</strong>
          <small>Action required</small>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h2>Complaint History</h2>
          <a href="/dashboard" class="btn btn-outline-blue btn-sm">Open Public Dashboard</a>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Ref / Submitted</th>
                <th>Establishment</th>
                <th>Category</th>
                <th>Status</th>
                <th>AI Score</th>
                <th class="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows_html or '<tr><td colspan="6" class="empty-cell">You have not filed any complaints yet. <a href="/submit">Submit your first complaint</a>.</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>
    </div>
    """
    return render_page("My Complaints", body, user=user, active_nav="my", flash=flash)


def _render_findings_html(findings: list[dict[str, Any]]) -> str:
    if not findings:
        return '<p class="muted">No specific hazard keywords flagged. Consider adding more observation details for higher confidence.</p>'
    items = ""
    for f in findings:
        sev = f.get("severity", "Minor")
        sev_cls = sev.lower()
        terms = ", ".join(esc(t) for t in f.get("matched_terms", []))
        weight = f.get("weight", 0)
        sign = "+" if weight > 0 else ""
        items += f"""
        <li class="finding-item finding-{sev_cls}">
          <div class="finding-head">
            <span class="sev-pill sev-{sev_cls}">{esc(sev)}</span>
            <strong>{esc(f.get('label', ''))}</strong>
            <span class="finding-weight">{sign}{weight}</span>
          </div>
          <div class="finding-meta">{esc(f.get('category', ''))} &middot; Matched: <em>{terms}</em></div>
        </li>
        """
    return f'<ul class="findings-list">{items}</ul>'


def _render_recs_html(recs: list[str]) -> str:
    if not recs:
        return '<p class="muted">No recommendations generated.</p>'
    return "<ul class='recs-list'>" + "".join(f"<li>{esc(r)}</li>" for r in recs) + "</ul>"


def render_complaint_detail(
    c: dict[str, Any],
    user: dict[str, Any] | None,
    flash: tuple[str, str] | None = None,
) -> str:
    is_inspector = bool(user and user.get("role") == "inspector")
    is_owner = bool(user and c.get("user_id") == user.get("id"))
    show_private = is_inspector or is_owner
    r_score = int(c.get("ai_risk_score") or 0)

    email_display = esc(c["complainant_email"]) if show_private else esc(mask_email(c["complainant_email"]))
    phone_display = esc(c["complainant_phone"] or "Not provided") if show_private else "Protected"

    status_opts = "".join(
        f'<option value="{esc(s)}" {"selected" if c["status"] == s else ""}>{esc(s)}</option>'
        for s in STATUSES
    )

    inspector_panel = ""
    if is_inspector:
        inspector_panel = f"""
        <div class="card">
          <h2>Inspector Review &amp; Status Update</h2>
          <form method="POST" action="/complaint/{c['id']}/update-status" class="form-stack">
            <div class="form-group">
              <label for="status">Inspection Verdict</label>
              <select id="status" name="status">{status_opts}</select>
            </div>
            <div class="form-group">
              <label for="inspector_notes">Inspector Notes &amp; Corrective Actions</label>
              <textarea id="inspector_notes" name="inspector_notes" rows="4"
                        placeholder="Record official findings, follow-up deadlines, or clearance confirmation...">{esc(c.get('inspector_notes', ''))}</textarea>
            </div>
            <button type="submit" class="btn btn-primary">Save Official Decision</button>
          </form>
        </div>
        """
    else:
        inspector_panel = f"""
        <div class="card">
          <h2>Official Inspector Notes</h2>
          <p class="detail-text">{esc(c.get('inspector_notes') or 'Pending formal inspector notes.')}</p>
          <small class="help-text">Sign in as an Inspector (<code>inspector@foodsafety.gov</code> / <code>inspector123</code>) to change official Pass / Needs Improvement / Fail verdicts.</small>
        </div>
        """

    body = f"""
    <div class="container section-space">
      <div class="page-heading">
        <div>
          <a href="/dashboard" class="back-link">&larr; Back to Dashboard</a>
          <div class="title-with-badge">
            <h1>{esc(c['reference_code'])}: {esc(c['establishment_name'])}</h1>
            {status_badge(c['status'])}
          </div>
          <p class="muted">{esc(c['establishment_type'])} &middot; {esc(c['address'])} ({esc(c['zone'])})</p>
        </div>
        <div class="heading-actions">
          <form method="POST" action="/complaint/{c['id']}/recheck" style="display:inline">
            <button type="submit" class="btn btn-outline-blue">Re-run AI Check</button>
          </form>
          <a href="/complaint/{c['id']}/report" class="btn btn-primary">Print Complaint Report</a>
        </div>
      </div>

      <div class="detail-grid">
        <div class="detail-main">
          <div class="card">
            <h2>Complaint Report Details</h2>
            <div class="meta-grid">
              <div><span class="meta-label">Reference ID</span><strong>{esc(c['reference_code'])}</strong></div>
              <div><span class="meta-label">Category</span><strong>{esc(c['category'])}</strong></div>
              <div><span class="meta-label">Incident Date</span><strong>{esc(c['incident_date'])}</strong></div>
              <div><span class="meta-label">Filed On</span><strong>{esc(c['created_at'])}</strong></div>
              <div><span class="meta-label">Complainant</span><strong>{esc(c['complainant_name'])}</strong></div>
              <div><span class="meta-label">Contact Email</span><strong>{email_display}</strong></div>
              <div><span class="meta-label">Phone</span><strong>{phone_display}</strong></div>
              <div><span class="meta-label">Last Updated</span><strong>{esc(c['updated_at'])}</strong></div>
            </div>
            <div class="divider"></div>
            <h3>Observed Issue Description</h3>
            <p class="detail-text">{esc(c['description'])}</p>
          </div>

          {inspector_panel}
        </div>

        <aside class="detail-aside">
          <div class="card ai-panel">
            <div class="ai-panel-header">
              <div>
                <span class="eyebrow-sm">AI Report Verification</span>
                <h2>{esc(c['ai_verdict'] or 'Needs Improvement')}</h2>
              </div>
              <div class="score-circle" style="--ring-color:{risk_color(r_score)}">
                <strong>{r_score}</strong>
                <small>/100</small>
              </div>
            </div>

            <div class="risk-meter">
              <div class="risk-meter-fill" style="width:{r_score}%; background:{risk_color(r_score)}"></div>
            </div>
            <div class="risk-meter-labels">
              <span>Safe (0)</span>
              <span>Confidence: <strong>{c['ai_confidence']}%</strong></span>
              <span>Critical (100)</span>
            </div>

            <p class="ai-summary-text">{esc(c['ai_summary'])}</p>

            <h3>Detected Signals</h3>
            {_render_findings_html(c['ai_findings'])}

            <h3>Recommended Actions</h3>
            {_render_recs_html(c['ai_recommendations'])}

            <div class="engine-tag">Engine: {esc(c.get('ai_engine') or 'FoodSafety Local AI v1.0')}</div>
          </div>
        </aside>
      </div>
    </div>
    """
    return render_page(f"Complaint {c['reference_code']}", body, user=user, active_nav="dashboard", flash=flash)


def render_printable_report(c: dict[str, Any], user: dict[str, Any] | None) -> str:
    is_inspector = bool(user and user.get("role") == "inspector")
    is_owner = bool(user and c.get("user_id") == user.get("id"))
    show_private = is_inspector or is_owner
    r_score = int(c.get("ai_risk_score") or 0)
    email_display = esc(c["complainant_email"]) if show_private else esc(mask_email(c["complainant_email"]))
    phone_display = esc(c["complainant_phone"] or "N/A") if show_private else "Protected"

    findings_rows = ""
    for f in c.get("ai_findings", []):
        terms = ", ".join(esc(t) for t in f.get("matched_terms", []))
        findings_rows += f"""
        <tr>
          <td><span class="sev-pill sev-{esc(f.get('severity', 'minor').lower())}">{esc(f.get('severity', ''))}</span></td>
          <td><strong>{esc(f.get('label', ''))}</strong></td>
          <td>{esc(f.get('category', ''))}</td>
          <td>{terms}</td>
        </tr>
        """
    if not findings_rows:
        findings_rows = '<tr><td colspan="4" class="muted">No specific keyword hazards detected.</td></tr>'

    recs_html = "".join(f"<li>{esc(r)}</li>" for r in c.get("ai_recommendations", []))

    body = f"""
    <div class="container report-actions-bar no-print">
      <a href="/complaint/{c['id']}" class="btn btn-outline-blue">&larr; Back to Complaint</a>
      <div class="strip-actions">
        <button type="button" class="btn btn-primary btn-lg" onclick="window.print()">&#128424; Print Official Report</button>
      </div>
    </div>

    <div class="report-sheet">
      <div class="report-letterhead">
        <div class="letterhead-left">
          <div class="seal-badge">
            {shield_svg(32)}
          </div>
          <div>
            <h1>FOOD SAFETY DEPARTMENT</h1>
            <p>Division of Public Health Inspection &amp; Consumer Protection</p>
            <small>Official Complaint &amp; AI Verification Report</small>
          </div>
        </div>
        <div class="letterhead-right">
          <div class="report-ref">REF: <strong>{esc(c['reference_code'])}</strong></div>
          <div>Filed: {esc(c['created_at'])}</div>
          <div class="report-stamp stamp-{status_slug(c['status'])}">{esc(c['status']).upper()}</div>
        </div>
      </div>

      <section class="report-section">
        <h2>1. Establishment &amp; Complaint Information</h2>
        <table class="report-info-table">
          <tr>
            <th>Establishment Name</th><td>{esc(c['establishment_name'])}</td>
            <th>Establishment Type</th><td>{esc(c['establishment_type'])}</td>
          </tr>
          <tr>
            <th>Street Address</th><td>{esc(c['address'])}</td>
            <th>District / Zone</th><td>{esc(c['zone'])}</td>
          </tr>
          <tr>
            <th>Complaint Category</th><td>{esc(c['category'])}</td>
            <th>Incident Date</th><td>{esc(c['incident_date'])}</td>
          </tr>
          <tr>
            <th>Complainant Name</th><td>{esc(c['complainant_name'])}</td>
            <th>Contact</th><td>{email_display} / {phone_display}</td>
          </tr>
        </table>
      </section>

      <section class="report-section">
        <h2>2. Complaint Description</h2>
        <div class="report-box">{esc(c['description'])}</div>
      </section>

      <section class="report-section">
        <h2>3. AI Report Verification Assessment</h2>
        <div class="report-ai-strip">
          <div>
            <span class="meta-label">AI Predicted Verdict</span>
            <div>{status_badge(c['ai_verdict'] or 'Needs Improvement')}</div>
          </div>
          <div>
            <span class="meta-label">Risk Score</span>
            <strong style="color:{risk_color(r_score)}">{r_score} / 100</strong>
          </div>
          <div>
            <span class="meta-label">Confidence</span>
            <strong>{c['ai_confidence']}%</strong>
          </div>
          <div>
            <span class="meta-label">Analysis Engine</span>
            <strong>{esc(c.get('ai_engine') or 'FoodSafety Local AI v1.0')}</strong>
          </div>
        </div>
        <p class="report-summary-p">{esc(c['ai_summary'])}</p>

        <table class="data-table report-findings-table">
          <thead>
            <tr>
              <th>Severity</th>
              <th>Detected Indicator</th>
              <th>Domain</th>
              <th>Matched Terms</th>
            </tr>
          </thead>
          <tbody>{findings_rows}</tbody>
        </table>

        <h3>AI Recommended Actions</h3>
        <ul class="recs-list">{recs_html}</ul>
      </section>

      <section class="report-section">
        <h2>4. Official Inspector Determination</h2>
        <table class="report-info-table">
          <tr>
            <th>Official Verdict</th>
            <td>{status_badge(c['status'])}</td>
            <th>Updated On</th>
            <td>{esc(c['updated_at'])}</td>
          </tr>
        </table>
        <div class="report-box" style="margin-top:10px">
          <strong>Inspector Notes:</strong> {esc(c.get('inspector_notes') or 'Pending final on-site inspector remarks.')}
        </div>
      </section>

      <section class="report-signatures">
        <div class="sig-block">
          <div class="sig-line"></div>
          <strong>Authorized Food Safety Inspector</strong>
          <small>Name / Badge No. / Date</small>
        </div>
        <div class="sig-block">
          <div class="sig-line"></div>
          <strong>Department Supervisor Approval</strong>
          <small>Signature / Official Seal</small>
        </div>
      </section>

      <footer class="report-footer-note">
        Generated by the Food Safety Department Digital Portal &middot; Document ID {esc(c['reference_code'])} &middot; Printed via Browser Print / PDF Export
      </footer>
    </div>
    """
    return render_page(f"Print Report {c['reference_code']}", body, user=user, active_nav="dashboard", body_class="print-page")


def render_ai_checker(
    user: dict[str, Any] | None,
    result: dict[str, Any] | None = None,
    form_data: dict[str, str] | None = None,
) -> str:
    d = form_data or {}
    cat_opts = "".join(
        f'<option value="{esc(c)}" {"selected" if d.get("category") == c else ""}>{esc(c)}</option>'
        for c in CATEGORIES
    )

    result_html = ""
    if result:
        r_score = int(result["risk_score"])
        result_html = f"""
        <div class="card ai-panel" id="aiResultCard">
          <div class="ai-panel-header">
            <div>
              <span class="eyebrow-sm">AI Verification Result</span>
              <h2 class="verdict-text-{status_slug(result['verdict'])}">{esc(result['verdict'])}</h2>
            </div>
            <div class="score-circle" style="--ring-color:{risk_color(r_score)}">
              <strong>{r_score}</strong>
              <small>/100</small>
            </div>
          </div>
          <div class="risk-meter">
            <div class="risk-meter-fill" style="width:{r_score}%; background:{risk_color(r_score)}"></div>
          </div>
          <div class="risk-meter-labels">
            <span>Low Risk (0)</span>
            <span>Confidence: <strong>{result['confidence']}%</strong></span>
            <span>Critical Risk (100)</span>
          </div>
          <p class="ai-summary-text">{esc(result['summary'])}</p>
          <h3>Detected Risk Signals &amp; Compliance Indicators</h3>
          {_render_findings_html(result.get('findings', []))}
          <h3>Recommended Next Steps</h3>
          {_render_recs_html(result.get('recommendations', []))}
          <div class="ai-result-footer">
            <span class="engine-tag">Engine: {esc(result.get('engine', 'FoodSafety Local AI v1.0'))}</span>
            <button type="button" class="btn btn-outline-blue btn-sm no-print" onclick="window.print()">Print AI Report</button>
          </div>
        </div>
        """
    else:
        result_html = """
        <div class="card ai-placeholder" id="aiResultCard">
          <div class="placeholder-icon">&#129302;</div>
          <h2>Ready to Check a Report</h2>
          <p class="muted">Paste any food safety complaint or inspection note on the left, or click a sample button to test how the AI classifies <strong>Pass</strong>, <strong>Needs Improvement</strong>, and <strong>Fail</strong> reports.</p>
        </div>
        """

    body = f"""
    <div class="container section-space">
      <div class="page-heading">
        <div>
          <h1>AI Food Safety Report Checker</h1>
          <p class="muted">Instantly analyze any complaint or inspection report for hazards, compliance, risk score (0–100), and recommended actions.</p>
        </div>
      </div>

      <div class="ai-page-grid">
        <div class="card no-print">
          <h2>Enter Report Text</h2>
          <div class="sample-pills">
            <span>Try sample:</span>
            <button type="button" class="sample-btn sample-fail" data-sample="fail">Fail Sample</button>
            <button type="button" class="sample-btn sample-improve" data-sample="improve">Needs Improvement</button>
            <button type="button" class="sample-btn sample-pass" data-sample="pass">Pass Sample</button>
          </div>
          <form method="POST" action="/ai-checker" id="aiCheckerForm" class="form-stack">
            <div class="form-row-2">
              <div class="form-group">
                <label for="establishment">Establishment Name (optional)</label>
                <input type="text" id="establishment" name="establishment" value="{esc(d.get('establishment', ''))}" placeholder="e.g., Harbor Grill">
              </div>
              <div class="form-group">
                <label for="category">Category</label>
                <select id="category" name="category">{cat_opts}</select>
              </div>
            </div>
            <div class="form-group">
              <label for="report_text">Complaint or Inspection Report *</label>
              <textarea id="report_text" name="report_text" rows="8" required
                        placeholder="Paste food safety report observations here...">{esc(d.get('report_text', ''))}</textarea>
            </div>
            <button type="submit" class="btn btn-primary btn-lg btn-block" id="runAiBtn">Analyze Report with AI</button>
          </form>
        </div>

        <div id="aiResultWrap">
          {result_html}
        </div>
      </div>
    </div>
    """
    return render_page("AI Report Checker", body, user=user, active_nav="ai")
