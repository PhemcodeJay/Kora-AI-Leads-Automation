#!/usr/bin/env python3
"""
Kora AI Sales - single-file Flask sales operations application.
"""

import json
import os

import psycopg2
from psycopg2 import Error as Psycopg2Error
from psycopg2.extras import RealDictCursor
from flask import Flask, flash, jsonify, redirect, render_template_string, request, session, url_for
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "kora-ai-sales-dev-key-change-in-production")
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "")
    POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_DATABASE = os.getenv("POSTGRES_DATABASE", "neondb")
    POSTGRES_USER = os.getenv("POSTGRES_USER", "")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
    SERPER_API_KEY = os.getenv("SERPER_API_KEY", os.getenv("SERPAPI_API_KEY", ""))
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"


config = Config()
app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["DATABASE_URL"] = config.DATABASE_URL
bcrypt = Bcrypt(app)
CORS(app)
Limiter(app=app, key_func=get_remote_address, default_limits=["200 per day", "50 per hour"])

openai_client = OpenAI(api_key=config.OPENAI_API_KEY) if config.OPENAI_API_KEY else None

gmaps_client = None
serp_client = None
try:
    if config.GOOGLE_MAPS_API_KEY:
        from importlib import import_module

        googlemaps = import_module("googlemaps")
        gmaps_client = googlemaps.Client(key=config.GOOGLE_MAPS_API_KEY)
except Exception as exc:
    print(f"Google Maps initialization error: {exc}")

try:
    if config.SERPER_API_KEY:
        from importlib import import_module

        serpapi = import_module("serpapi")
        serp_client = getattr(serpapi, "GoogleSearch")
except Exception as exc:
    print(f"Serper initialization error: {exc}")


BASE_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Kora AI Sales</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
  <style>
    :root { --navy:#17233a; --blue:#2563eb; --surface:#f4f7fb; }
    body { background:var(--surface); }
    .sidebar { position:fixed; inset:0 auto 0 0; width:240px; background:var(--navy); color:white; padding:20px 12px; }
    .sidebar a { display:block; color:#cbd5e1; text-decoration:none; padding:10px 12px; border-radius:8px; margin-bottom:4px; }
    .sidebar a:hover { background:#243452; color:white; }
    .main { margin-left:240px; padding:28px; }
    .stat-card { border:0; border-radius:12px; box-shadow:0 4px 16px rgba(15,23,42,.06); }
    .stat-value { font-size:1.8rem; font-weight:700; }
    @media (max-width:768px) { .sidebar { position:static; width:100%; } .main { margin-left:0; } }
  </style>
</head>
<body>
  <aside class="sidebar">
    <h5 class="mb-4">Kora AI Sales</h5>
    <a href="/">Overview</a>
    <a href="#" data-section="discover">Discover Leads</a>
    <a href="#" data-section="leads">All Leads</a>
    <a href="#" data-section="campaigns">Campaigns</a>
    <a href="#" data-section="messages">Messages</a>
    {% if session.get("user_id") %}
      <a href="/logout">Logout ({{ session.get("user_name") }})</a>
    {% else %}
      <a href="/login">Login</a>
    {% endif %}
  </aside>
  <main class="main">
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% for category, message in messages %}
        <div class="alert alert-{{ category }}">{{ message }}</div>
      {% endfor %}
    {% endwith %}
    <div id="sectionContent">{{ dashboard_html | safe }}</div>
  </main>
  <script>
    document.querySelectorAll("[data-section]").forEach(link => {
      link.addEventListener("click", async event => {
        event.preventDefault();
        const section = link.dataset.section;
        const response = await fetch(`/api/section?section=${encodeURIComponent(section)}`);
        const data = await response.json();
        document.getElementById("sectionContent").innerHTML = data.html;
      });
    });
  </script>
</body>
</html>"""


def get_db_connection():
    try:
        if config.DATABASE_URL:
            return psycopg2.connect(config.DATABASE_URL, cursor_factory=RealDictCursor)
        if not config.POSTGRES_HOST:
            return None
        return psycopg2.connect(
            host=config.POSTGRES_HOST,
            port=config.POSTGRES_PORT,
            dbname=config.POSTGRES_DATABASE,
            user=config.POSTGRES_USER,
            password=config.POSTGRES_PASSWORD,
            sslmode="require",
            cursor_factory=RealDictCursor,
        )
    except Psycopg2Error as exc:
        print(f"Database connection error: {exc}")
        return None


def get_dict_cursor(connection):
    return connection.cursor(cursor_factory=RealDictCursor)


def hash_password(password):
    return bcrypt.generate_password_hash(password).decode("utf-8")


def verify_password(password, password_hash):
    if not password_hash:
        return False
    try:
        return bcrypt.check_password_hash(password_hash, password)
    except (TypeError, ValueError):
        return False


def log_activity(user_id, action, target_type=None, target_id=None, details=None, ip_address=None, user_agent=None):
    conn = get_db_connection()
    if not conn:
        return
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO activities (user_id, action, target_type, target_id, details, ip_address, user_agent) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (user_id, action, target_type, target_id, json.dumps(details) if details else None,
                 ip_address, user_agent),
            )
        conn.commit()
    except Psycopg2Error as exc:
        conn.rollback()
        print(f"Activity log error: {exc}")
    finally:
        conn.close()


def init_database():
    conn = get_db_connection()
    if not conn:
        return False
    statements = [
        """CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY, username VARCHAR(120) UNIQUE NOT NULL,
            email VARCHAR(180) UNIQUE NOT NULL, password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'viewer', is_active BOOLEAN NOT NULL DEFAULT TRUE,
            last_login TIMESTAMP, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
        """CREATE TABLE IF NOT EXISTS leads (
            id SERIAL PRIMARY KEY, name VARCHAR(200) NOT NULL, email VARCHAR(180),
            phone VARCHAR(50), website VARCHAR(255), country VARCHAR(100), city VARCHAR(100),
            business_category VARCHAR(100), business_size VARCHAR(20) NOT NULL DEFAULT 'Micro',
            locations_count INT NOT NULL DEFAULT 1, source_url VARCHAR(255),
            source_type VARCHAR(30) NOT NULL DEFAULT 'discovery',
            confidence_score DECIMAL(5,2) NOT NULL DEFAULT 0,
            priority_level VARCHAR(10) NOT NULL DEFAULT 'low',
            product_interest VARCHAR(20) NOT NULL DEFAULT 'Both',
            status VARCHAR(20) NOT NULL DEFAULT 'new', ai_research JSONB, ai_score_json JSONB,
            assigned_to INT REFERENCES users(id), created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
        "CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status)",
        "CREATE INDEX IF NOT EXISTS idx_leads_priority ON leads(priority_level)",
        """CREATE TABLE IF NOT EXISTS campaigns (
            id SERIAL PRIMARY KEY, name VARCHAR(200) NOT NULL, product VARCHAR(20) NOT NULL,
            target_countries TEXT, target_categories TEXT,
            lead_score_threshold DECIMAL(5,2) NOT NULL DEFAULT 50,
            status VARCHAR(20) NOT NULL DEFAULT 'draft', message_template TEXT,
            total_leads INT NOT NULL DEFAULT 0, sent_count INT NOT NULL DEFAULT 0,
            approved_count INT NOT NULL DEFAULT 0, converted_count INT NOT NULL DEFAULT 0,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
        """CREATE TABLE IF NOT EXISTS messages (
            id SERIAL PRIMARY KEY, campaign_id INT REFERENCES campaigns(id) ON DELETE SET NULL,
            lead_id INT REFERENCES leads(id) ON DELETE CASCADE,
            message_type VARCHAR(30) NOT NULL, channel VARCHAR(20) NOT NULL,
            title VARCHAR(200), content TEXT NOT NULL, subject VARCHAR(200),
            status VARCHAR(30) NOT NULL DEFAULT 'draft', sent_at TIMESTAMP,
            provider_message_id VARCHAR(255), response_status VARCHAR(30) NOT NULL DEFAULT 'none',
            reply_text TEXT, reply_timestamp TIMESTAMP,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
        """CREATE TABLE IF NOT EXISTS conversations (
            id SERIAL PRIMARY KEY, lead_id INT REFERENCES leads(id) ON DELETE CASCADE,
            channel VARCHAR(20) NOT NULL, direction VARCHAR(20) NOT NULL DEFAULT 'incoming',
            subject VARCHAR(200), content TEXT,
            direction_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            response_classified VARCHAR(30) NOT NULL DEFAULT 'other',
            suggested_response TEXT, ai_processed BOOLEAN NOT NULL DEFAULT FALSE,
            read BOOLEAN NOT NULL DEFAULT FALSE)""",
        """CREATE TABLE IF NOT EXISTS activities (
            id SERIAL PRIMARY KEY, user_id INT, action VARCHAR(120) NOT NULL,
            target_type VARCHAR(100), target_id INT, details JSONB,
            ip_address VARCHAR(45), user_agent TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
    ]
    try:
        with conn.cursor() as cur:
            for statement in statements:
                cur.execute(statement)
        conn.commit()
        return True
    except Psycopg2Error as exc:
        conn.rollback()
        print(f"Database initialization error: {exc}")
        return False
    finally:
        conn.close()


def search_google_maps_places(query, country="", city="", radius_meters=5000):
    if not gmaps_client or not query:
        return []
    location = ", ".join(part for part in (city, country) if part)
    search_query = f"{query} {location}".strip()
    try:
        result = gmaps_client.places(query=search_query, radius=radius_meters)
        places = []
        for place in result.get("results", [])[:20]:
            location_data = place.get("geometry", {}).get("location", {})
            places.append({
                "name": place.get("name", ""),
                "address": place.get("formatted_address", ""),
                "latitude": location_data.get("lat"),
                "longitude": location_data.get("lng"),
                "place_id": place.get("place_id", ""),
                "types": place.get("types", []),
                "rating": place.get("rating"),
                "country": country,
                "city": city,
            })
        return places
    except Exception as exc:
        print(f"Google Maps search error: {exc}")
        return []


def search_web_places(query, country="", city=""):
    if not serp_client or not query:
        return []
    location = ", ".join(part for part in (city, country) if part)
    search_query = f"{query} {location}".strip()
    try:
        result = serp_client({"q": search_query, "api_key": config.SERPER_API_KEY}).get_dict()
        places = []
        for item in result.get("organic_results", [])[:20]:
            places.append({
                "name": item.get("title", ""),
                "address": item.get("snippet", ""),
                "website": item.get("link", ""),
                "source_url": item.get("link", ""),
                "country": country,
                "city": city,
            })
        return places
    except Exception as exc:
        print(f"Serper search error: {exc}")
        return []


def place_to_lead(place, source_type):
    name = place.get("name", "").strip()
    types = " ".join(place.get("types", [])).lower()
    category = "retail"
    if "supermarket" in types or "grocery" in types:
        category = "supermarket"
    elif "restaurant" in types or "cafe" in types:
        category = "restaurant"
    elif "pharmacy" in types:
        category = "pharmacy"
    return {
        "name": name,
        "email": "",
        "phone": "",
        "website": place.get("website", ""),
        "country": place.get("country", ""),
        "city": place.get("city", ""),
        "business_category": category,
        "business_size": "Micro",
        "locations_count": 1,
        "source_url": place.get("source_url") or place.get("website") or "",
        "source_type": source_type,
        "confidence_score": 50 if source_type == "google_maps" else 30,
        "priority_level": "low",
        "product_interest": "Both",
        "status": "new",
        "ai_research": None,
        "ai_score_json": None,
    }


def import_places(places, source_type):
    conn = get_db_connection()
    if not conn:
        return {"imported": 0, "skipped": 0, "error": "Database connection failed"}
    imported = 0
    skipped = 0
    try:
        with get_dict_cursor(conn) as cur:
            for place in places:
                lead = place_to_lead(place, source_type)
                if not lead["name"]:
                    skipped += 1
                    continue
                cur.execute(
                    "SELECT id FROM leads WHERE name = %s AND source_url = %s",
                    (lead["name"], lead["source_url"]),
                )
                if cur.fetchone():
                    skipped += 1
                    continue
                cur.execute(
                    """INSERT INTO leads
                       (name, email, phone, website, country, city, business_category,
                        business_size, locations_count, source_url, source_type,
                        confidence_score, priority_level, product_interest, status,
                        ai_research, ai_score_json)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    (lead["name"], lead["email"], lead["phone"], lead["website"],
                     lead["country"], lead["city"], lead["business_category"],
                     lead["business_size"], lead["locations_count"], lead["source_url"],
                     lead["source_type"], lead["confidence_score"], lead["priority_level"],
                     lead["product_interest"], lead["status"],
                     json.dumps(lead["ai_research"]) if lead["ai_research"] else None,
                     json.dumps(lead["ai_score_json"]) if lead["ai_score_json"] else None),
                )
                imported += 1
        conn.commit()
        return {"imported": imported, "skipped": skipped}
    except Psycopg2Error as exc:
        conn.rollback()
        print(f"Lead import error: {exc}")
        return {"imported": 0, "skipped": skipped, "error": str(exc)}
    finally:
        conn.close()


@app.route("/")
def index():
    stats = {
        "total_leads": 0, "qualified_leads": 0, "high_priority": 0,
        "pending_approvals": 0, "messages_sent": 0, "incoming_replies": 0,
    }
    conn = get_db_connection()
    if conn:
        queries = {
            "total_leads": ("SELECT COUNT(*) AS n FROM leads", None),
            "qualified_leads": ("SELECT COUNT(*) AS n FROM leads WHERE status = %s", ("qualified",)),
            "high_priority": ("SELECT COUNT(*) AS n FROM leads WHERE priority_level = %s", ("high",)),
            "pending_approvals": ("SELECT COUNT(*) AS n FROM messages WHERE status = %s", ("pending_approval",)),
            "messages_sent": ("SELECT COUNT(*) AS n FROM messages WHERE status = %s", ("sent",)),
            "incoming_replies": ("SELECT COUNT(*) AS n FROM conversations WHERE direction = %s", ("incoming",)),
        }
        try:
            with get_dict_cursor(conn) as cur:
                for key, (statement, params) in queries.items():
                    cur.execute(statement, params or ())
                    row = cur.fetchone()
                    stats[key] = row["n"] if row else 0
        except Psycopg2Error as exc:
            print(f"Dashboard query error: {exc}")
        finally:
            conn.close()

    cards = "".join(
        f'<div class="col-md-4 col-lg-2 mb-3"><div class="card stat-card p-3">'
        f'<div class="text-muted small">{label}</div><div class="stat-value">{stats[key]}</div></div></div>'
        for key, label in (
            ("total_leads", "Total Leads"), ("qualified_leads", "Qualified"),
            ("high_priority", "High Priority"), ("pending_approvals", "Pending Approval"),
            ("messages_sent", "Messages Sent"), ("incoming_replies", "Replies"),
        )
    )
    dashboard_html = f'<h2 class="mb-4">Dashboard</h2><div class="row">{cards}</div>'
    return render_template_string(BASE_HTML, dashboard_html=dashboard_html)


@app.route("/api/section")
def api_section():
    section = request.args.get("section", "overview")
    if section == "discover":
        html = """
        <h2>Discover Leads</h2>
        <div class="card p-3 mb-3">
          <label class="form-label" for="discover-query">Business or category</label>
          <input class="form-control mb-2" id="discover-query" placeholder="Supermarkets">
          <div class="row g-2">
            <div class="col-md-6"><input class="form-control" id="discover-country" placeholder="Country"></div>
            <div class="col-md-6"><input class="form-control" id="discover-city" placeholder="City"></div>
          </div>
          <button class="btn btn-primary mt-3" onclick="discoverLeads()">Search</button>
        </div>
        <div id="discover-results"></div>
        <script>
          async function discoverLeads() {
            const query = document.getElementById("discover-query").value.trim();
            const country = document.getElementById("discover-country").value.trim();
            const city = document.getElementById("discover-city").value.trim();
            const params = new URLSearchParams({section:"discover", query, country, city});
            const response = await fetch("/api/section?" + params);
            const data = await response.json();
            document.getElementById("discover-results").innerHTML = data.html;
          }
        </script>"""
        query = request.args.get("query", "").strip()
        if query:
            leads = search_web_places(query, request.args.get("country", ""), request.args.get("city", ""))
            if not leads:
                leads = search_google_maps_places(query, request.args.get("country", ""), request.args.get("city", ""))
            if leads:
                rows = "".join(
                    f"<li><strong>{lead.get('name', 'Unknown')}</strong> - {lead.get('address', '')}</li>"
                    for lead in leads[:20]
                )
                html += f"<h5>Search Results</h5><ul>{rows}</ul>"
            else:
                html += '<div class="alert alert-warning">No results or discovery API is not configured.</div>'
        return jsonify({"html": html})
    if section == "leads":
        conn = get_db_connection()
        if not conn:
            return jsonify({"html": '<div class="alert alert-danger">Database unavailable.</div>'})
        try:
            with get_dict_cursor(conn) as cur:
                cur.execute("SELECT id, name, email, phone, business_category, status, priority_level FROM leads ORDER BY id DESC LIMIT 100")
                leads = cur.fetchall()
            if not leads:
                html = "<p>No leads found.</p>"
            else:
                rows = "".join(
                    f"<tr><td>{lead['id']}</td><td>{lead['name']}</td><td>{lead['business_category'] or '-'}</td>"
                    f"<td>{lead['status']}</td><td>{lead['priority_level']}</td></tr>"
                    for lead in leads
                )
                html = f'<h2>All Leads</h2><div class="table-responsive"><table class="table"><thead><tr><th>ID</th><th>Name</th><th>Category</th><th>Status</th><th>Priority</th></tr></thead><tbody>{rows}</tbody></table></div>'
        except Psycopg2Error as exc:
            html = f'<div class="alert alert-danger">Database error: {exc}</div>'
        finally:
            conn.close()
        return jsonify({"html": html})
    if section == "campaigns":
        return jsonify({"html": "<h2>Campaigns</h2><p>Campaign management is available through the API.</p>"})
    if section == "messages":
        return jsonify({"html": "<h2>Messages</h2><p>No message queue is currently configured.</p>"})
    return jsonify({"html": "<h2>Overview</h2><p>Use the sidebar to navigate.</p>"})


@app.route("/api/leads/import-from-web-search", methods=["POST"])
def import_web_search_leads():
    data = request.get_json(silent=True) or {}
    query = str(data.get("query", "")).strip()
    if not query:
        return jsonify({"success": False, "error": "Search query is required"}), 400
    places = search_web_places(query, str(data.get("country", "")), str(data.get("city", "")))
    if not places:
        return jsonify({"success": False, "error": "No leads found or Serper API is not configured"}), 404
    result = import_places(places, "web_search")
    if result.get("error"):
        return jsonify({"success": False, "error": result["error"]}), 500
    return jsonify({"success": True, **result, "total_found": len(places)})


@app.route("/api/leads/import-from-google-maps", methods=["POST"])
def import_google_maps_leads():
    data = request.get_json(silent=True) or {}
    query = str(data.get("query", "")).strip()
    if not query:
        return jsonify({"success": False, "error": "Search query is required"}), 400
    places = search_google_maps_places(
        query, str(data.get("country", "")), str(data.get("city", "")),
        int(data.get("radius_meters", 5000)),
    )
    if not places:
        return jsonify({"success": False, "error": "No leads found or Google Maps API is not configured"}), 404
    result = import_places(places, "google_maps")
    if result.get("error"):
        return jsonify({"success": False, "error": result["error"]}), 500
    return jsonify({"success": True, **result, "total_found": len(places)})


@app.route("/api/dashboard/stats")
def dashboard_stats():
    if not session.get("user_id"):
        return jsonify({"success": False, "error": "Authentication required"}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "Database unavailable"}), 503
    try:
        with get_dict_cursor(conn) as cur:
            cur.execute("SELECT COUNT(*) AS total FROM leads")
            total = cur.fetchone()["total"]
            cur.execute("SELECT COUNT(*) AS qualified FROM leads WHERE status = 'qualified'")
            qualified = cur.fetchone()["qualified"]
        return jsonify({"success": True, "total_leads": total, "qualified_leads": qualified})
    except Psycopg2Error as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
    finally:
        conn.close()


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_db_connection()
        if not conn:
            flash("Database connection failed", "danger")
        else:
            try:
                with get_dict_cursor(conn) as cur:
                    cur.execute("SELECT * FROM users WHERE username = %s", (username,))
                    user = cur.fetchone()
                if user and verify_password(password, user["password_hash"]):
                    session.update(user_id=user["id"], user_name=user["username"], user_role=user["role"])
                    log_activity(user["id"], "login", target_type="user", ip_address=request.remote_addr,
                                 user_agent=request.headers.get("User-Agent"))
                    flash("Login successful", "success")
                    return redirect(url_for("index"))
                flash("Invalid username or password", "danger")
            except Psycopg2Error as exc:
                flash(f"Login error: {exc}", "danger")
            finally:
                conn.close()
    return render_template_string(BASE_HTML, dashboard_html="""
      <div class="card p-4 mx-auto" style="max-width:420px">
        <h2 class="mb-3">Login</h2>
        <form method="post">
          <div class="mb-3"><label class="form-label">Username</label><input class="form-control" name="username" required></div>
          <div class="mb-3"><label class="form-label">Password</label><input class="form-control" type="password" name="password" required></div>
          <button class="btn btn-primary" type="submit">Login</button>
        </form>
      </div>""")


@app.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        log_activity(user_id, "logout", target_type="user")
    session.clear()
    flash("You have been logged out", "info")
    return redirect(url_for("login"))


@app.route("/health")
def health():
    conn = get_db_connection()
    database_ok = bool(conn)
    if conn:
        conn.close()
    return jsonify({"status": "ok" if database_ok else "degraded", "database": database_ok})


if __name__ == "__main__":
    init_database()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=config.DEBUG)
