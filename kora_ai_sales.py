import os
import re
import json
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict

import psycopg2
from psycopg2 import Error as Psycopg2Error
from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for, flash
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "kora-ai-sales-dev-key-change-in-production")
    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "ep-snowy-darkness-bd09kjkq-pooler.c-8.us-east-2.aws.neon.tech")
    POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_DATABASE = os.getenv("POSTGRES_DATABASE", "neondb")
    POSTGRES_USER = os.getenv("POSTGRES_USER", "neondb_owner")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "sales@korasystems.com")
    SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "Kora Systems Sales")
    WHATSAPP_API_URL = os.getenv("WHATSAPP_API_URL", "")
    WHATSAPP_API_TOKEN = os.getenv("WHATSAPP_API_TOKEN", "")
    N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "")
    N8N_WEBHOOK_SECRET = os.getenv("N8N_WEBHOOK_SECRET", "")
    APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:5000")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"

BASE_HTML = '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Kora AI Sales</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet"><link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css"><style>:root{--primary:#2c3e50;--accent:#3498db;--success:#27ae60;--danger:#e74c3c;--text-primary:#2c3e50;--text-secondary:#6c757d}.sidebar{min-height:100vh;background:var(--primary);color:white;position:fixed;left:0;top:0;bottom:0;width:260px}.main-content{margin-left:260px;padding:20px}.card{margin-bottom:15px}</style></head><body><div class="sidebar"><div class="brand"><h1>Kora AI Sales</h1><p>AI-Powered Client Acquisition</p></div><nav><a href="#" data-section="overview" class="active"><i class="bi bi-speedometer2"></i> Overview</a><a href="#" data-section="discover"><i class="bi bi-search"></i> Discover</a><a href="#" data-section="leads"><i class="bi bi-grid"></i> Leads</a></nav></div><div class="main-content"><div id="sectionContent"><p>Section loading...</p></div></div><script>document.addEventListener("DOMContentLoaded",function(){const content=document.getElementById("sectionContent");fetch("/api/section?section=overview").then(r=>r.json()).then(d=>{content.innerHTML=d.html||""});});</script></body></html>'
#!/usr/bin/env python3
import os
import re
import json
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
#!/usr/bin/env python3
import os
import re
import json
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict

import psycopg2
from psycopg2 import Error as Psycopg2Error
from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for, flash
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "kora-ai-sales-dev-key-change-in-production")
    # PostgreSQL Configuration
    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "ep-snowy-darkness-bd09kjkq-pooler.c-8.us-east-2.aws.neon.tech")
    POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_DATABASE = os.getenv("POSTGRES_DATABASE", "neondb")
    POSTGRES_USER = os.getenv("POSTGRES_USER", "neondb_owner")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "sales@korasystems.com")
    SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "Kora Systems Sales")
    WHATSAPP_API_URL = os.getenv("WHATSAPP_API_URL", "")
    WHATSAPP_API_TOKEN = os.getenv("WHATSAPP_API_TOKEN", "")
    N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "")
    N8N_WEBHOOK_SECRET = os.getenv("N8N_WEBHOOK_SECRET", "")
    APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:5000")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"

BASE_HTML = '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Kora AI Sales</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet"><link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css"><style>:root{--primary:#2c3e50;--accent:#3498db;--success:#27ae60;--danger:#e74c3c;--text-primary:#2c3e50;--text-secondary:#6c757d}.sidebar{min-height:100vh;background:var(--primary);color:white;position:fixed;left:0;top:0;bottom:0;width:260px}.main-content{margin-left:260px;padding:20px}.card{margin-bottom:15px}</style></head><body><div class="sidebar"><div class="brand"><h1>Kora AI Sales</h1><p>AI-Powered Client Acquisition</p></div><nav><a href="#" data-section="overview" class="active"><i class="bi bi-speedometer2"></i> Overview</a><a href="#" data-section="discover"><i class="bi bi-search"></i> Discover</a><a href="#" data-section="leads"><i class="bi bi-grid"></i> Leads</a></nav></div><div class="main-content"><div id="sectionContent"><p>Section loading...</p></div></div><script>document.addEventListener("DOMContentLoaded",function(){const content=document.getElementById("sectionContent");fetch("/api/section?section=overview").then(r=>r.json()).then(d=>{content.innerHTML=d.html||""});});</script></body></html>'
config = Config()

app = Flask(__name__)
app.config.from_object(config)

bcrypt = Bcrypt(app)
CORS(app, supports_credentials=True)

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)
limiter.init_app(app)

if config.OPENAI_API_KEY:
    openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
else:
    openai_client = None
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=config.POSTGRES_HOST,
            port=config.POSTGRES_PORT,
            dbname=config.POSTGRES_DATABASE,
            user=config.POSTGRES_USER,
            password=config.POSTGRES_PASSWORD,
            sslmode="require",
            connect_timeout=10,
        )
        return conn
    except Psycopg2Error as err:
        print(f"Database connection error: {err}")
        return None

def research_business(business_query, target_country=None, target_city=None):
    """Use OpenAI to research a business based on a query."""
    if not openai_client:
        return None
    try:
        country_info = ""
        if target_country:
            country_info = f"Target country: {target_country}. "
        if target_city:
            country_info += f"Target city: {target_city}. "
        prompt = f"""You are a sales research assistant for Kora Systems. Research the following business query:

        {business_query}

        {country_info}

        Please provide:
        1. Business name (if identifiable from search)
        2. Business category/industry
        3. Country and city (if available)
        4. Available website (if found)
        5. Available contact information (public business email, phone)
        6. Business description (what they do)
        7. Verified operational observations
        8. Possible business challenges (based on publicly available info only)
        9. Recommended product: SwiftPOS or SalesPilot (or Both)
        10. Reasons for recommending the product (based on business characteristics)
        11. Relevant evidence and source notes
        12. Research confidence score from 0-100
        13. Suggested sales approach

        IMPORTANT:
        - Only use publicly available, verifiable information
        - Do not fabricate company details, features, or business problems
        - If specific details cannot be found, note that information was not found
        - Provide confidence score based on quality and quantity of available evidence
        """
        response = openai_client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You are a professional sales research assistant for Kora Systems. Provide accurate, verifiable research based on publicly available information. Never fabricate business details."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
        )
        result = response.choices[0].message.content
        if not result:
            return None
        research_data = parse_research_result(result)
        return research_data
    except Exception as e:
        print(f"AI research error: {e}")
        return None

def parse_research_result(result_text):
    data = {
        "business_name": "", "business_category": "", "country": "",
        "city": "", "website": "", "contact_email": "", "contact_phone": "",
        "business_description": "", "operational_observations": "",
        "business_challenges": "", "recommended_product": "",
        "reasons": "", "evidence": "", "confidence_score": 0,
        "sales_approach": "",
    }
    patterns = {
        "business_name": r"[Bb]usiness [Nn]ame[:s]+(.+?)(?:\\n|$)",
        "business_category": r"[Bb]usiness [Cc]ategory[:s]+(.+?)(?:\\n|$)",
        "country": r"[Cc]ountry[:s]+(.+?)(?:\\n|$)",
        "city": r"[Cc]ity[:s]+(.+?)(?:\\n|$)",
        "website": r"[Ww]ebsite[:s]+(.+?)(?:\\n|$)",
        "contact_email": r"[Ee]mail[:s]+(.+?)(?:\\n|$)",
        "contact_phone": r"[Pp]hone[:s]+(.+?)(?:\\n|$)",
        "business_description": r"[Bb]usiness [Dd]escription[:s]+(.+?)(?:\\n(?=[A-Z])|$)",
        "operational_observations": r"[Oo]perational [Oo]bservations[:s]+(.+?)(?:\\n(?=[A-Z])|$)",
        "business_challenges": r"[Pp]ossible [Bb]usiness [Cc]hallenges[:s]+(.+?)(?:\\n(?=[A-Z])|$)",
        "recommended_product": r"[Rr]ecommended [Pp]roduct[:s]+(.+?)(?:\\n|$)",
        "reasons": r"[Rr]easons [Ff]or [Rr]ecommending[:s]+(.+?)(?:\\n(?=[A-Z])|$)",
        "evidence": r"[Ee]vidence[:s]+(.+?)(?:\\n(?=[A-Z])|$)",
        "confidence_score": r"[Cc]onfidence [Ss]core[:s]+(\d+)",
        "sales_approach": r"[Ss]uggested [Ss]ales [Aa]pproach[:s]+(.+?)(?:\\n|$)",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, result_text, re.IGNORECASE | re.MULTILINE)
        if match:
            value = match.group(1).strip().strip('"').strip("'")
            if key == "confidence_score":
                try:
                    data[key] = min(int(value), 100)
                except ValueError:
                    data[key] = 0
            else:
                data[key] = value
    if data["confidence_score"] == 0:
        score_match = re.search(r"\b(\d{1,2})/100\b", result_text)
        if score_match:
            data["confidence_score"] = min(int(score_match.group(1)), 100)
    return data

def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def score_lead(lead_data, product_config=None):
    """Score a lead based on various factors. Returns score 0-100 and classification."""
    score = 0
    score_breakdown = {}
    category = lead_data.get("business_category", "").lower()
    category_relevance = {
        "supermarket": 25, "retail": 25, "restaurant": 20, "mini-mart": 25,
        "pharmacy": 25, "wholesaler": 20, "distributor": 20,
        "retail business": 20, "wholesale business": 20, "growing sme": 15,
        "multi-branch": 20,
    }
    category_points = category_relevance.get(category, 5)
    score += category_points
    score_breakdown["category_relevance"] = {
        "points": category_points, "max": 25,
        "reason": f"Business category '{category}' relevance scoring"
    }
    business_size = lead_data.get("business_size", "Micro")
    size_points = {"Micro": 5, "Small": 10, "Medium": 15, "Large": 15}
    size_score = size_points.get(business_size, 5)
    score += size_score
    score_breakdown["business_size"] = {
        "points": size_score, "max": 15,
        "reason": f"Business size '{business_size}' scoring"
    }
    locations = lead_data.get("locations_count", 0) or 0
    loc_points = min(locations * 3, 15)
    score += loc_points
    score_breakdown["locations"] = {
        "points": loc_points, "max": 15,
        "reason": f"{locations} verified location(s) contributing {loc_points} points"
    }
    challenges = lead_data.get("business_challenges", "").lower()
    operational_obs = lead_data.get("operational_observations", "").lower()
    complexity_keywords = ["inventory", "stock", "sales", "pos", "pos system",
                          "pos software", "stock management", "inventory management", "checkout",
                          "reporting", "branch", "multi-location"]
    complexity_score = 0
    found_keywords = []
    for kw in complexity_keywords:

def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def log_activity(user_id, action, target_type=None, target_id=None, details=None, ip_address=None, user_agent=None):
    conn = get_db_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO activities (user_id, action, target_type, target_id, details, ip_address, user_agent) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (user_id, action, target_type, target_id, json.dumps(details) if details else None, ip_address, user_agent)
        )
        conn.commit()
        cursor.close()
    except Psycopg2Error as err:
        print(f"Activity log error: {err}")
    finally:
        conn.close()
def init_database():
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(120) NOT NULL UNIQUE,
            email VARCHAR(180) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) DEFAULT 'viewer',
            is_active BOOLEAN DEFAULT TRUE,
            last_login TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )""")
cursor.execute("""CREATE TABLE IF NOT EXISTS products (
            id SERIAL PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            description TEXT,
            category VARCHAR(50) NOT NULL,
            price DECIMAL(10, 2),
            is_active BOOLEAN DEFAULT TRUE,
            config_json JSON DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )""")
cursor.execute("""CREATE TABLE IF NOT EXISTS lead_research (
            id SERIAL PRIMARY KEY,
            lead_id INT NOT NULL,
            research_text TEXT,
            research_data JSON,
            confidence_score DECIMAL(5, 2) DEFAULT 0,
            recommended_product VARCHAR(50) DEFAULT 'Both',
            research_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
            INDEX idx_lead_id (lead_id)
cursor.execute("""CREATE TABLE IF NOT EXISTS campaigns (
            id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            product VARCHAR(50) NOT NULL,
            target_countries TEXT,
            target_categories TEXT,
            lead_score_threshold DECIMAL(5, 2) DEFAULT 50,
            status VARCHAR(20) DEFAULT 'draft',
            message_template TEXT,
            total_leads INT DEFAULT 0,
cursor.execute("""CREATE TABLE IF NOT EXISTS lead_research (
            id SERIAL PRIMARY KEY,
            lead_id INT NOT NULL,
            research_text TEXT,
            research_data JSON,
            confidence_score DECIMAL(5, 2) DEFAULT 0,
            recommended_product VARCHAR(50) DEFAULT 'Both',
            research_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
            INDEX idx_lead_id (lead_id)
        )""")
            sent_count INT DEFAULT 0,
            approved_count INT DEFAULT 0,
            converted_count INT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )""")
        )""")
(cursor.execute("""
cursor.execute("""
cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
cursor.execute("""
(cursor.execute("""
@app.route('/')
def index():
    """Main dashboard page."""
    user = None
    if 'user_id' in session:
        user = session.get('user_name')
    conn = get_db_connection()
    if not conn:
        return render_template_string(BASE_HTML, user="Guest")
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as total FROM leads")
        total_leads = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(*) as qualified FROM leads WHERE status = 'qualified'")
        qualified_leads = cursor.fetchone()['qualified']
        cursor.execute("SELECT COUNT(*) as high_priority FROM leads WHERE priority_level = 'high'")
        high_priority = cursor.fetchone()['high_priority']
        cursor.execute("SELECT COUNT(*) as pending FROM messages WHERE status = 'pending_approval'")
        pending_approvals = cursor.fetchone()['pending']
        cursor.execute("SELECT COUNT(*) as approved FROM messages WHERE status = 'approved'")
        approved_messages = cursor.fetchone()['approved']
        cursor.execute("SELECT COUNT(*) as sent FROM messages WHERE status = 'sent'")
        messages_sent = cursor.fetchone()['sent']
        cursor.execute("SELECT COUNT(*) as replies FROM conversations WHERE direction = 'incoming'")
        incoming_replies = cursor.fetchone()['replies']
        cursor.execute("SELECT COUNT(*) as interested FROM conversations WHERE response_classified = 'interested'")
        interested_prospects = cursor.fetchone()['interested']
        cursor.execute("SELECT COUNT(*) as demo_requests FROM conversations WHERE response_classified = 'requests_demo'")
        demo_requests = cursor.fetchone()['demo_requests']
        cursor.execute("SELECT COUNT(*) as converted FROM leads WHERE status = 'converted'")
        converted_customers = cursor.fetchone()['converted']
        cursor.close()
    except Psycopg2Error as err:
        print(f"Stats query error: {err}")
        total_leads = qualified_leads = high_priority = pending_approvals = approved_messages = \
            messages_sent = incoming_replies = interested_prospects = demo_requests = converted_customers = 0
    finally:
        conn.close()
    dashboard_html = f"""
    <div class="row mb-4">
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Total Leads</div><div class="card-value">{total_leads}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Qualified Leads</div><div class="card-value">{qualified_leads}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">High-Priority</div><div class="card-value">{high_priority}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Pending Approvals</div><div class="card-value">{pending_approvals}</div></div></div>
    </div><div class="row mt-4"><div class="col-md-3"><div class="card stat-card"><div class="card-title">Messages Sent</div><div class="card-value">{messages_sent}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Approved Messages</div><div class="card-value">{approved_messages}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Incoming Replies</div><div class="card-value">{incoming_replies}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Interested</div><div class="card-value">{interested_prospects}</div></div></div>
    </div><div class="row mt-4"><div class="col-md-3"><div class="card stat-card"><div class="card-title">Demo Requests</div><div class="card-value">{demo_requests}</div></div></div>
        <div class="col-md-3"><div class="card stat-card"><div class="card-title">Converted Customers</div><div class="card-value">{converted_customers}</div></div></div>
    </div>
    """
    return render_template_string(BASE_HTML, user=user or "Guest", dashboard_html=dashboard_html)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        conn = get_db_connection()
        if not conn:
            flash('Database connection failed', 'danger')
            return render_template_string(BASE_HTML)
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            cursor.close()
            if user and verify_password(password, user['password_hash']):
                session['user_id'] = user['id']
                session['user_name'] = user['username']
                session['user_role'] = user['role']
                log_activity(user['id'], 'login', target_type='user', details={'username': username})
                flash('Login successful', 'success')
                return redirect(url_for('index'))
            else:
                flash('Invalid username or password', 'danger')
        except Psycopg2Error as err:
            flash(f'Login error: {err}', 'danger')
        finally:
            conn.close()
    return render_template_string(BASE_HTML, user="Login")

@app.route('/logout')
def logout():
    """Logout."""
    user_id = session.get('user_id')
    if user_id:
        log_activity(user_id, 'logout', target_type='user')
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))
            CREATE TABLE IF NOT EXISTS activities (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                action VARCHAR(120) NOT NULL,
                target_type VARCHAR(100),
                target_id INT,
                details JSON,
                ip_address VARCHAR(45),
                user_agent TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_action (action),
                INDEX idx_created_at (created_at)
            )
        """)
conn.commit()
cursor.close()
return True
except Psycopg2Error as err:
        print(f"Database initialization error: {err}")
        conn.rollback()
        return False
            CREATE TABLE IF NOT EXISTS activities (
            CREATE TABLE IF NOT EXISTS settings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                key VARCHAR(120) NOT NULL UNIQUE,
                value TEXT,
                description TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
            CREATE TABLE IF NOT EXISTS settings (
            CREATE TABLE IF NOT EXISTS integrations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(120) NOT NULL,
                type ENUM('smtp', 'whatsapp', 'n8n', 'openai') NOT NULL,
                status ENUM('configured', 'connecting', 'active', 'error', 'disabled') DEFAULT 'configured',
                config_json JSON DEFAULT NULL,
                last_checked TIMESTAMP NULL,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP

def generate_message(lead_id, message_type, product=None, lead_data=None):
    """Generate a personalized sales message for a lead."""
    if not openai_client:
        return None
    if not lead_data:
app.run(host='0.0.0.0', port=8000, debug=config.DEBUG)
            )
        """)
            CREATE TABLE IF NOT EXISTS integrations (
            CREATE TABLE IF NOT EXISTS conversations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                lead_id INT NOT NULL,
                channel ENUM('email', 'whatsapp') NOT NULL,
                message_id INT,
                direction ENUM('incoming', 'outgoing') DEFAULT 'outgoing',
                subject VARCHAR(200),
                content TEXT,
                direction_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                response_classified ENUM('interested', 'wants_more_info', 'requests_demo',
                                        'requests_pricing', 'not_interested', 'opt_out', 'other') DEFAULT 'other',
                suggested_response TEXT,
                ai_processed BOOLEAN DEFAULT FALSE,
                read BOOLEAN DEFAULT FALSE,
                INDEX idx_lead_id (lead_id),
                INDEX idx_channel (channel),
                INDEX idx_direction (direction),
                FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
                FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE SET NULL
            )
        """)
            CREATE TABLE IF NOT EXISTS conversations (
            CREATE TABLE IF NOT EXISTS followups (
                id INT AUTO_INCREMENT PRIMARY KEY,
                lead_id INT NOT NULL,
                message_id INT,
                followup_type ENUM('email', 'whatsapp') NOT NULL,
                scheduled_at TIMESTAMP NOT NULL,
                sent_at DATETIME,
                status ENUM('pending', 'sent', 'failed') DEFAULT 'pending',
                content TEXT NOT NULL,
                response_status ENUM('none', 'replied', 'interested', 'not_interested', 'unsubscribed', 'other') DEFAULT 'none',
                response_text TEXT,
                response_timestamp DATETIME,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_lead_id (lead_id),
                INDEX idx_status (status),
                FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
                FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE SET NULL
            )
        """)
            CREATE TABLE IF NOT EXISTS followups (
            CREATE TABLE IF NOT EXISTS suppressions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                contact_identifier VARCHAR(255) NOT NULL,
                contact_type ENUM('email', 'whatsapp', 'both') NOT NULL,
                reason ENUM('opt_out', 'spam_report', 'bounced', 'unsubscribe_request', 'legal_request') NOT NULL,
                suppressed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                suppressed_by INT,
                restore_until DATETIME,
                notes TEXT,
                UNIQUE KEY unique_contact (contact_identifier, contact_type),
                INDEX idx_contact_type (contact_type)
            )
        """)
            CREATE TABLE IF NOT EXISTS suppressions (
            CREATE TABLE IF NOT EXISTS approvals (
                id INT AUTO_INCREMENT PRIMARY KEY,
                message_id INT NOT NULL,
                status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
                approved_by INT,
                approved_at DATETIME,
                admin_notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE,
                FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
            CREATE TABLE IF NOT EXISTS approvals (
            CREATE TABLE IF NOT EXISTS messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT,
                lead_id INT,
                message_type ENUM('email', 'whatsapp', 'email_followup', 'whatsapp_followup') NOT NULL,
                channel ENUM('email', 'whatsapp') NOT NULL,
                title VARCHAR(200),
                content TEXT NOT NULL,
                subject VARCHAR(200),
                status ENUM('draft', 'pending_approval', 'approved', 'sent', 'delivered', 'failed', 'bounced') DEFAULT 'draft',
                sent_at DATETIME,
                provider_message_id VARCHAR(255),
                response_status ENUM('none', 'replied', 'interested', 'not_interested', 'unsubscribed', 'other') DEFAULT 'none',
                reply_text TEXT,
                reply_timestamp DATETIME,
                approval_id INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_lead_id (lead_id),
                INDEX idx_status (status),
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE SET NULL,
                FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
                FOREIGN KEY (approval_id) REFERENCES approvals(id) ON DELETE SET NULL
            )
        """)
            CREATE TABLE IF NOT EXISTS messages (
            CREATE TABLE IF NOT EXISTS campaign_leads (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT NOT NULL,
                lead_id INT NOT NULL,
                status ENUM('pending', 'approved', 'sent', 'failed') DEFAULT 'pending',
                approved_at DATETIME,
                sent_at DATETIME,
                message_text TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_campaign_lead (campaign_id, lead_id),
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_lead_id (lead_id),
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE,
                FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
            )
        """)
            CREATE TABLE IF NOT EXISTS campaign_leads (
            CREATE TABLE IF NOT EXISTS campaigns (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(200) NOT NULL,
                product ENUM('SwiftPOS', 'SalesPilot') NOT NULL,
                target_countries TEXT,
                target_categories TEXT,
                lead_score_threshold DECIMAL(5, 2) DEFAULT 50,
                status ENUM('draft', 'active', 'paused', 'completed') DEFAULT 'draft',
                message_template TEXT,
                total_leads INT DEFAULT 0,
                sent_count INT DEFAULT 0,
                approved_count INT DEFAULT 0,
                converted_count INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
            CREATE TABLE IF NOT EXISTS campaigns (
            CREATE TABLE IF NOT EXISTS lead_research (
                id INT AUTO_INCREMENT PRIMARY KEY,
                lead_id INT NOT NULL,
                research_text TEXT,
                research_data JSON,
                confidence_score DECIMAL(5, 2) DEFAULT 0,
                recommended_product ENUM('SwiftPOS', 'SalesPilot', 'Both') DEFAULT 'Both',
                research_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
                INDEX idx_lead_id (lead_id)
            )
        """)
            CREATE TABLE IF NOT EXISTS lead_research (
            CREATE TABLE IF NOT EXISTS leads (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(200) NOT NULL,
                email VARCHAR(180),
                phone VARCHAR(50),
                website VARCHAR(255),
                country VARCHAR(100),
                city VARCHAR(100),
                business_category VARCHAR(100),
                business_size ENUM('Micro', 'Small', 'Medium', 'Large') DEFAULT 'Micro',
                locations_count INT DEFAULT 0,
                source_url VARCHAR(255),
                source_type ENUM('ai_discovery', 'manual_import', 'n8n_webhook') DEFAULT 'ai_discovery',
                confidence_score DECIMAL(5, 2) DEFAULT 0,
                priority_level ENUM('high', 'medium', 'low') DEFAULT 'low',
                product_interest ENUM('SwiftPOS', 'SalesPilot', 'Both') DEFAULT 'Both',
                status ENUM('new', 'contacted', 'qualified', 'converted', 'lost') DEFAULT 'new',
                ai_research JSON DEFAULT NULL,
                ai_score_json JSON DEFAULT NULL,
                assigned_to INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_status (status),
                INDEX idx_priority (priority_level),
                INDEX idx_category (business_category),
                INDEX idx_country (country),
                FOREIGN KEY (assigned_to) REFERENCES users(id)
            )
        """)
            CREATE TABLE IF NOT EXISTS leads (
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(120) NOT NULL,
                description TEXT,
                category ENUM('SwiftPOS', 'SalesPilot') NOT NULL,
                price DECIMAL(10, 2),
                is_active BOOLEAN DEFAULT TRUE,
                config_json JSON DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
            CREATE TABLE IF NOT EXISTS products (
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(120) NOT NULL UNIQUE,
                email VARCHAR(180) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                role ENUM('admin', 'manager', 'viewer') DEFAULT 'viewer',
                is_active BOOLEAN DEFAULT TRUE,
                last_login DATETIME,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        "")")
            CREATE TABLE IF NOT EXISTS users (
        cursor = conn.cursor()
    conn = get_db_connection()
    if not conn:
        return False
﻿

config = Config()

app = Flask(__name__)
app.config.from_object(config)

bcrypt = Bcrypt(app)
CORS(app, supports_credentials=True)

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)
limiter.init_app(app)

if config.OPENAI_API_KEY:
    openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
else:
    openai_client = None

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=config.POSTGRES_HOST,
            port=config.POSTGRES_PORT,
            dbname=config.POSTGRES_DATABASE,
            user=config.POSTGRES_USER,
            password=config.POSTGRES_PASSWORD,
            sslmode="require",
            connect_timeout=10,
        )
        return conn
    except Psycopg2Error as err:
        print(f"Database connection error: {err}")
        return None
import os
import re
import json
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict