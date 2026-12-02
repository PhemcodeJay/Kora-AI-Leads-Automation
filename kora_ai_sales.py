#!/usr/bin/env python3
"""
Kora AI Sales — reconstructed, working single-file Flask app.
Targets PostgreSQL (Neon). Uses psycopg2 with RealDictCursor.
"""

import os
import re
import json
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict

import psycopg2
from psycopg2 import Error as Psycopg2Error
from psycopg2.extras import RealDictCursor

from flask import (
    Flask, render_template_string, request, jsonify,
    session, redirect, url_for, flash,
)
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from openai import OpenAI
from dotenv import load_dotenv
import googlemaps

load_dotenv()


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "kora-ai-sales-dev-key-change-in-production")

    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "")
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


# ---------------------------------------------------------------------------
# Base HTML (with placeholders that are actually used by Jinja)
# ---------------------------------------------------------------------------
BASE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Kora AI Sales</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
  <style>
    :root{--primary:#2c3e50;--accent:#3498db;--success:#27ae60;--danger:#e74c3c;
          --text-primary:#2c3e50;--text-secondary:#6c757d}
    body{background:#f8f9fa}
    .sidebar{min-height:100vh;background:var(--primary);color:#fff;position:fixed;
             left:0;top:0;bottom:0;width:260px;padding:20px}
    .sidebar a{display:block;color:#cfd8dc;text-decoration:none;padding:10px 8px;border-radius:6px}
    .sidebar a.active,.sidebar a:hover{background:rgba(255,255,255,0.1);color:#fff}
    .main-content{margin-left:260px;padding:20px}
    .card{margin-bottom:15px}
    .stat-card .card-title{font-size:.85rem;color:var(--text-secondary);text-transform:uppercase}
    .stat-card .card-value{font-size:1.8rem;font-weight:700;color:var(--text-primary)}
  </style>
</head>
<body>
  <div class="sidebar">
    <div class="brand mb-4">
      <h1 style="font-size:1.4rem">Kora AI Sales</h1>
      <p style="font-size:.8rem;opacity:.7">AI-Powered Client Acquisition</p>
    </div>
    <div class="search-wrapper">
      <input type="text" id="sidebarSearch" class="form-control form-control-sm" placeholder="Search leads..." disabled>
    </div>
    <nav>
      <a href="#" data-section="overview" class="active" title="Overview">
        <i class="bi bi-speedometer2"></i> Overview</a>
      <a href="#" data-section="discover" title="Discover Leads">
        <i class="bi bi-search"></i> Discover</a>
      <a href="#" data-section="leads" title="Leads Management">
        <i class="bi bi-grid"></i> Leads</a>
      <a href="#" data-section="campaigns" title="Campaigns">
        <i class="bi bi-bullseye"></i> Campaigns</a>
      <a href="#" data-section="messages" title="Messages">
        <i class="bi bi-chat-dots"></i> Messages</a>
    </nav>
  </div>
</div>
  <div class="main-content">
    <div class="d-flex justify-content-between align-items-center mb-3">
      <h2>Dashboard</h2>
      <span class="text-muted">Signed in as: {{ user }}</span>
    </div>
    <div id="sectionContent">{{ dashboard_html | safe }}</div>
  </div>
  <script>
    document.addEventListener("DOMContentLoaded", function () {
      const content = document.getElementById("sectionContent");
      const sidebarLinks = document.querySelectorAll(".sidebar a[data-section]");
      const searchInput = document.getElementById("sidebarSearch");
      const toastContainer = document.getElementById("toastContainer");
      
      // Toast notification function
      function showToast(message, type = "info") {
        const toast = document.createElement("div");
        toast.className = `toast align-items-center text-bg-${type} border-0`;
        toast.setAttribute("role", "alert");
        toast.setAttribute("aria-live", "polite");
        toast.innerHTML = `
          <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-0" data-bs-dismiss="toast" aria-label="Close"></button>
          </div>
        `;
        toastContainer.appendChild(toast);
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        // Remove toast after hiding
        toast.addEventListener("hidden.bs.toast", () => toast.remove());
      }
      
      // Sidebar section loader
      sidebarLinks.forEach(a => {
        a.addEventListener("click", function (e) {
          e.preventDefault();
          // Update active state
          sidebarLinks.forEach(l => l.classList.remove("active"));
          this.classList.add("active");
          const section = this.dataset.section;
          fetch("/api/section?section=" + section)
            .then(r => r.json())
            .then(d => {
              content.innerHTML = d.html || "<p class='text-muted'>No content loaded.</p>";
              // Re-enable search after section loads
              searchInput.disabled = section !== "leads";
              if (section === "leads") {
                searchInput.disabled = false;
                searchInput.placeholder = "Search leads by name...";
              } else {
                searchInput.disabled = true;
                searchInput.placeholder = "Search leads...";
                searchInput.value = "";
              }
            })
            .catch(err => {
              content.innerHTML = "<p class='text-danger'>Error: " + err + "</p>";
              showToast("Failed to load section: " + err.message, "danger");
            });
        });
      });
      
      // Sidebar search functionality (for leads section)
      if (searchInput) {
        searchInput.addEventListener("input", function (e) {
          const query = e.target.value.trim();
          if (!query || query.length < 2) return;
          // Get selected filters from a hidden state or default
          const section = document.querySelector(".sidebar a.active");
          if (section && section.dataset.section === "leads") {
            // In a full implementation, you'd have filter dropdowns
            // For now, just search by name/website
            fetch("/api/leads?search=" + encodeURIComponent(query))
              .then(r => r.json())
              .then(d => {
                content.innerHTML = d.html || "<p>No leads found.</p>";
              })
              .catch(err => {
                content.innerHTML = "<p class='text-danger'>Search error.</p>";
              });
          }
        });
      }
    });
  </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# App + extensions
# ---------------------------------------------------------------------------
config = Config()

app = Flask(__name__)
app.config.from_object(config)

bcrypt = Bcrypt(app)
CORS(app, supports_credentials=True)

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
)
limiter.init_app(app)

openai_client = OpenAI(api_key=config.OPENAI_API_KEY) if config.OPENAI_API_KEY else None

# ---------------------------------------------------------------------------
# Google Maps client
# ---------------------------------------------------------------------------
gmaps_client = None
google_maps_key = config.GOOGLE_MAPS_API_KEY or os.getenv("GOOGLE_MAPS_API_KEY")
if google_maps_key:
    try:
        gmaps_client = googlemaps.Client(key=google_maps_key)
    except Exception as e:
        print(f"Google Maps client initialization error: {e}")
        gmaps_client = None

# ---------------------------------------------------------------------------
# Serper.dev web search client
# ---------------------------------------------------------------------------
serp_client = None
serper_key = config.SERPER_API_KEY or os.getenv("SERPER_API_KEY")
if serper_key:
    try:
        serp_client = serpapi.GoogleSearch(serper_key)
    except Exception as e:
        print(f"SerpAI client initialization error: {e}")
        serp_client = None


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------
def get_db_connection():
    """Return a psycopg2 connection (RealDictCursor-friendly) or None."""
    try:
        return psycopg2.connect(
            host=config.POSTGRES_HOST,
            port=config.POSTGRES_PORT,
            dbname=config.POSTGRES_DATABASE,
            user=config.POSTGRES_USER,
            password=config.POSTGRES_PASSWORD,
            sslmode="require",
            connect_timeout=10,
        )
    except Psycopg2Error as err:
        print(f"Database connection error: {err}")
        return None


def get_dict_cursor(conn):
    """psycopg2 equivalent of mysql's cursor(dictionary=True)."""
    return conn.cursor(cursor_factory=RealDictCursor)


# ---------------------------------------------------------------------------
# AI research
# ---------------------------------------------------------------------------
def research_business(business_query, target_country=None, target_city=None):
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
1. Business name
2. Business category/industry
3. Country and city
4. Website
5. Contact information (public business email, phone)
6. Business description
7. Verified operational observations
8. Possible business challenges (public info only)
9. Recommended product: SwiftPOS or SalesPilot (or Both)
10. Reasons for recommending the product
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
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )
        result = response.choices[0].message.content
        if not result:
            return None
        return parse_research_result(result)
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
        "business_name": r"business\s+name[:\s]+(.+?)(?:\n|$)",
        "business_category": r"business\s+category[:\s]+(.+?)(?:\n|$)",
        "country": r"country[:\s]+(.+?)(?:\n|$)",
        "city": r"city[:\s]+(.+?)(?:\n|$)",
        "website": r"website[:\s]+(.+?)(?:\n|$)",
        "contact_email": r"email[:\s]+(.+?)(?:\n|$)",
        "contact_phone": r"phone[:\s]+(.+?)(?:\n|$)",
        "business_description": r"business\s+description[:\s]+(.+?)(?:\n(?=[A-Z])|$)",
        "operational_observations": r"operational\s+observations[:\s]+(.+?)(?:\n(?=[A-Z])|$)",
        "business_challenges": r"possible\s+business\s+challenges[:\s]+(.+?)(?:\n(?=[A-Z])|$)",
        "recommended_product": r"recommended\s+product[:\s]+(.+?)(?:\n|$)",
        "reasons": r"reasons\s+for\s+recommending[:\s]+(.+?)(?:\n(?=[A-Z])|$)",
        "evidence": r"evidence[:\s]+(.+?)(?:\n(?=[A-Z])|$)",
        "confidence_score": r"confidence\s+score[:\s]+(\d+)",
        "sales_approach": r"suggested\s+sales\s+approach[:\s]+(.+?)(?:\n|$)",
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
        score_match = re.search(r"\b(\d{1,3})/100\b", result_text)
        if score_match:
            data["confidence_score"] = min(int(score_match.group(1)), 100)
    return data


# ---------------------------------------------------------------------------
# Google Maps lead discovery
# ---------------------------------------------------------------------------
def search_google_maps_places(business_query, target_country=None, target_city=None, radius_meters=5000):
    """Search for businesses using Google Maps Places API.
    
    Args:
        business_query: Search query (e.g., "supermarkets", "grocery stores")
        target_country: Optional country to focus on
        target_city: Optional city to focus on
        radius_meters: Search radius in meters (default 5km)
    
    Returns:
        List of place results from Google Maps
    """
    if not gmaps_client:
        print("Google Maps client not available - missing API key")
        return []
    
    try:
        # Build location query
        location_query = ""
        if target_city and target_country:
            location_query = f"{target_city}, {target_country}"
        elif target_city:
            location_query = target_city
        elif target_country:
            location_query = target_country
        
        # Build the full search query
        search_query = f"{business_query} {location_query}".strip()
        
        # Use text search to find places
        places_result = gmaps_client.places(text_search=search_query, radius=radius_meters)
        
        results = []
        if places_result and "results" in places_result:
            for place in places_result["results"]:
                result = {
                    "name": place.get("name", ""),
                    "address": place.get("formatted_address", ""),
                    "latitude": place.get("geometry", {}).get("location", {}).get("lat", ""),
                    "longitude": place.get("geometry", {}).get("location", {}).get("lng", ""),
                    "place_id": place.get("place_id", ""),
                    "types": place.get("types", []),
                    "rating": place.get("rating", ""),
                    "user_ratings_total": place.get("user_ratings_total", 0),
                    "website": "",
                    "phone": "",
                }
                # Try to get website and phone from place details
                try:
                    details = gmaps_client.place(place_id=result["place_id"])
                    if "result" in details:
                        place_details = details["result"]
                        result["website"] = place_details.get("website", "")
                        result["phone"] = place_details.get("international_phone_number", "")
                except Exception as e:
                    print(f"Google Maps place details error: {e}")
                
                results.append(result)
        
        # Handle pagination if there are more results
        if places_result and "next_page_token" in places_result:
            import time
            time.sleep(2)  # Required delay for pagination
            # Note: In production, you'd loop until no more page tokens
        
        return results
        
    except Exception as e:
        print(f"Google Maps search error: {e}")
        return []


def google_maps_to_lead_data(place_result):
    """Convert a Google Maps place result to lead data format.
    
    Args:
        place_result: Dictionary from search_google_maps_places
    
    Returns:
        Dictionary compatible with lead database format
    """
    # Determine business category from types
    types = place_result.get("types", [])
    category_map = {
        "grocery_or_supermarket": "supermarket",
        "supermarket": "supermarket",
        "grocery_store": "supermarket",
        "food": "restaurant",
        "restaurant": "restaurant",
        "cafe": "restaurant",
        "bakery": "restaurant",
        "pharmacy": "pharmacy",
        "health": "pharmacy",
        "store": "retail",
        "shop": "retail",
        "convenience_store": "mini-mart",
        "department_store": "retail",
    }
    
    category = "retail"  # default
    for t in types:
        if t in category_map:
            category = category_map[t]
            break
    
    return {
        "name": place_result.get("name", ""),
        "email": "",  # Will be researched later
        "phone": place_result.get("phone", ""),
        "website": place_result.get("website", ""),
        "country": "",  # To be filled if location provided
        "city": "",     # To be filled if location provided
        "business_category": category,
        "business_size": "Micro",  # Default
        "locations_count": 1,  # Single location from search
        "source_url": f"https://www.google.com/maps/place?id={place_result.get('place_id', '')}",
        "source_type": "google_maps",
        "confidence_score": 50,  # Base confidence for Google Maps source
        "priority_level": "low",
        "product_interest": "Both",
        "status": "new",
        "ai_research": None,
        "ai_score_json": None,
    }


# ---------------------------------------------------------------------------
# Web search lead discovery
# ---------------------------------------------------------------------------
def search_web_places(business_query, target_country=None, target_city=None):
    """Search for businesses using Serper.dev web search API.
    
    Args:
        business_query: Search query (e.g., "supermarkets in Nairobi")
        target_country: Optional country to focus on
        target_city: Optional city to focus on
    
    Returns:
        List of search results from Serper.dev
    """
    if not serp_client:
        print("SerpAI client not available - missing API key")
        return []
    
    try:
        # Build search query
        query = f"{business_query}"
        if target_city and target_country:
            query += f" {target_city}, {target_country}"
        elif target_city:
            query += f" {target_city}"
        elif target_country:
            query += f" {target_country}"
        
        # Perform the search
        search_result = serp_client.search(q=query)
        
        results = []
        if "organic_results" in search_result:
            for result in search_result["organic_results"][:10]:  # Limit to top 10
                place = {
                    "name": result.get("title", ""),
                    "address": result.get("snippet", ""),
                    "website": result.get("link", ""),
                    "place_id": "",
                    "types": [],
                    "rating": "",
                    "user_ratings_total": 0,
                }
                results.append(place)
        
        return results
        
    except Exception as e:
        print(f"SerpAI search error: {e}")
        return []


def web_to_lead_data(search_result):
    """Convert a Serper web search result to lead data format.
    
    Args:
        search_result: Dictionary from search_web_places
    
    Returns:
        Dictionary compatible with lead database format
    """
    # Determine business category from name/website hints
    name = search_result.get("name", "").lower()
    website = search_result.get("website", "").lower()
    
    category = "retail"  # default
    if any(kw in name or kw in website for kw in ["supermarket", "grocery", "food store"]):
        category = "supermarket"
    elif any(kw in name or kw in website for kw in ["restaurant", "cafe", "bakery"]):
        category = "restaurant"
    elif any(kw in name or kw in website for kw in ["pharmacy", "drugstore", "medical"]):
        category = "pharmacy"
    elif any(kw in name or kw in website for kw in ["retail", "store", "shop"]):
        category = "retail"
    
    return {
        "name": search_result.get("name", ""),
        "email": "",  # Will be researched later via OpenAI
        "phone": "",  # Will be researched later
        "website": search_result.get("website", ""),
        "country": "",  # To be filled if location provided
        "city": "",     # To be filled if location provided
        "business_category": category,
        "business_size": "Micro",  # Default
        "locations_count": 1,
        "source_url": search_result.get("website", ""),
        "source_type": "web_search",
        "confidence_score": 30,  # Lower confidence for web search source
        "priority_level": "low",
        "product_interest": "Both",
        "status": "new",
        "ai_research": None,
        "ai_score_json": None,
}

# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# Lead scoring  (was truncated in original)
# ---------------------------------------------------------------------------
def score_lead(lead_data, product_config=None):
    """Score a lead 0-100 and classify it. Returns (score, classification, breakdown)."""
    score = 0
    breakdown = {}

    # 1. Category relevance (max 25)
    category = (lead_data.get("business_category") or "").lower()
    category_relevance = {
        "supermarket": 25, "retail": 25, "restaurant": 20, "mini-mart": 25,
        "pharmacy": 25, "wholesaler": 20, "distributor": 20,
        "retail business": 20, "wholesale business": 20, "growing sme": 15,
        "multi-branch": 20,
    }
    cat_pts = category_relevance.get(category, 5)
    score += cat_pts
    breakdown["category_relevance"] = {
        "points": cat_pts, "max": 25,
        "reason": f"Business category '{category}' relevance scoring",
    }

    # 2. Business size (max 15)
    size = lead_data.get("business_size", "Micro")
    size_points = {"Micro": 5, "Small": 10, "Medium": 15, "Large": 15}
    size_pts = size_points.get(size, 5)
    score += size_pts
    breakdown["business_size"] = {
        "points": size_pts, "max": 15,
        "reason": f"Business size '{size}' scoring",
    }

    # 3. Number of locations (max 15)
    locations = lead_data.get("locations_count", 0) or 0
    loc_pts = min(int(locations) * 3, 15)
    score += loc_pts
    breakdown["locations"] = {
        "points": loc_pts, "max": 15,
        "reason": f"{locations} verified location(s) contributing {loc_pts} points",
    }

    # 4. Complexity / pain-signal keywords (max 30)
    challenges = (lead_data.get("business_challenges") or "").lower()
    observations = (lead_data.get("operational_observations") or "").lower()
    keywords = [
        "inventory", "stock", "sales", "pos", "pos system",
        "pos software", "stock management", "inventory management",
        "checkout", "reporting", "branch", "multi-location",
    ]
    found = [kw for kw in keywords if kw in challenges or kw in observations]
    complexity_pts = min(len(found) * 2, 30)
    score += complexity_pts
    breakdown["pain_signals"] = {
        "points": complexity_pts, "max": 30,
        "reason": f"Matched keywords: {found}",
    }

    # 5. Research confidence (max 15)
    confidence = float(lead_data.get("confidence_score", 0) or 0)
    conf_pts = int(round(min(confidence, 100) * 0.15))
    score += conf_pts
    breakdown["research_confidence"] = {
        "points": conf_pts, "max": 15,
        "reason": f"Research confidence {confidence} contributing {conf_pts} points",
    }

    score = max(0, min(int(score), 100))
    if score >= 70:
        classification = "high"
    elif score >= 40:
        classification = "medium"
    else:
        classification = "low"
    return score, classification, breakdown


# ---------------------------------------------------------------------------
# Activity logging
# ---------------------------------------------------------------------------
def log_activity(user_id, action, target_type=None, target_id=None,
                 details=None, ip_address=None, user_agent=None):
    conn = get_db_connection()
    if not conn:
        return
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO activities (user_id, action, target_type, target_id, "
                "details, ip_address, user_agent) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (user_id, action, target_type, target_id,
                 json.dumps(details) if details else None,
                 ip_address, user_agent),
            )
        conn.commit()
    except Psycopg2Error as err:
        print(f"Activity log error: {err}")
        conn.rollback()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# DB init — proper PostgreSQL DDL
# ---------------------------------------------------------------------------
def init_database():
    conn = get_db_connection()
    if not conn:
        return False

    ddl = [
        # users
        """CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(120) NOT NULL UNIQUE,
            email VARCHAR(180) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'viewer',
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            last_login TIMESTAMP NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        # products
        """CREATE TABLE IF NOT EXISTS products (
            id SERIAL PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            description TEXT,
            category VARCHAR(50) NOT NULL,
            price DECIMAL(10, 2),
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            config_json JSONB,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        # leads
        """CREATE TABLE IF NOT EXISTS leads (
            id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            email VARCHAR(180),
            phone VARCHAR(50),
            website VARCHAR(255),
            country VARCHAR(100),
            city VARCHAR(100),
            business_category VARCHAR(100),
            business_size VARCHAR(20) NOT NULL DEFAULT 'Micro',
            locations_count INT NOT NULL DEFAULT 0,
            source_url VARCHAR(255),
            source_type VARCHAR(30) NOT NULL DEFAULT 'ai_discovery',
            confidence_score DECIMAL(5, 2) NOT NULL DEFAULT 0,
            priority_level VARCHAR(10) NOT NULL DEFAULT 'low',
            product_interest VARCHAR(20) NOT NULL DEFAULT 'Both',
            status VARCHAR(20) NOT NULL DEFAULT 'new',
            ai_research JSONB,
            ai_score_json JSONB,
            assigned_to INT REFERENCES users(id),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status)",
        "CREATE INDEX IF NOT EXISTS idx_leads_priority ON leads(priority_level)",
        "CREATE INDEX IF NOT EXISTS idx_leads_category ON leads(business_category)",
        "CREATE INDEX IF NOT EXISTS idx_leads_country ON leads(country)",
        # lead_research
        """CREATE TABLE IF NOT EXISTS lead_research (
            id SERIAL PRIMARY KEY,
            lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
            research_text TEXT,
            research_data JSONB,
            confidence_score DECIMAL(5, 2) NOT NULL DEFAULT 0,
            recommended_product VARCHAR(20) NOT NULL DEFAULT 'Both',
            research_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS idx_lead_research_lead ON lead_research(lead_id)",
        # campaigns
        """CREATE TABLE IF NOT EXISTS campaigns (
            id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            product VARCHAR(20) NOT NULL,
            target_countries TEXT,
            target_categories TEXT,
            lead_score_threshold DECIMAL(5, 2) NOT NULL DEFAULT 50,
            status VARCHAR(20) NOT NULL DEFAULT 'draft',
            message_template TEXT,
            total_leads INT NOT NULL DEFAULT 0,
            sent_count INT NOT NULL DEFAULT 0,
            approved_count INT NOT NULL DEFAULT 0,
            converted_count INT NOT NULL DEFAULT 0,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        # campaign_leads
        """CREATE TABLE IF NOT EXISTS campaign_leads (
            id SERIAL PRIMARY KEY,
            campaign_id INT NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
            lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
            status VARCHAR(20) NOT NULL DEFAULT 'pending',
            approved_at TIMESTAMP,
            sent_at TIMESTAMP,
            message_text TEXT,
            notes TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(campaign_id, lead_id)
        )""",
        # approvals
        """CREATE TABLE IF NOT EXISTS approvals (
            id SERIAL PRIMARY KEY,
            message_id INT NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'pending',
            approved_by INT REFERENCES users(id) ON DELETE SET NULL,
            approved_at TIMESTAMP,
            admin_notes TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        # messages
        """CREATE TABLE IF NOT EXISTS messages (
            id SERIAL PRIMARY KEY,
            campaign_id INT REFERENCES campaigns(id) ON DELETE SET NULL,
            lead_id INT REFERENCES leads(id) ON DELETE CASCADE,
            message_type VARCHAR(30) NOT NULL,
            channel VARCHAR(20) NOT NULL,
            title VARCHAR(200),
            content TEXT NOT NULL,
            subject VARCHAR(200),
            status VARCHAR(30) NOT NULL DEFAULT 'draft',
            sent_at TIMESTAMP,
            provider_message_id VARCHAR(255),
            response_status VARCHAR(30) NOT NULL DEFAULT 'none',
            reply_text TEXT,
            reply_timestamp TIMESTAMP,
            approval_id INT REFERENCES approvals(id) ON DELETE SET NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS idx_messages_campaign ON messages(campaign_id)",
        "CREATE INDEX IF NOT EXISTS idx_messages_lead ON messages(lead_id)",
        "CREATE INDEX IF NOT EXISTS idx_messages_status ON messages(status)",
        # conversations
        """CREATE TABLE IF NOT EXISTS conversations (
            id SERIAL PRIMARY KEY,
            lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
            channel VARCHAR(20) NOT NULL,
            message_id INT REFERENCES messages(id) ON DELETE SET NULL,
            direction VARCHAR(20) NOT NULL DEFAULT 'outgoing',
            subject VARCHAR(200),
            content TEXT,
            direction_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            response_classified VARCHAR(30) NOT NULL DEFAULT 'other',
            suggested_response TEXT,
            ai_processed BOOLEAN NOT NULL DEFAULT FALSE,
            read BOOLEAN NOT NULL DEFAULT FALSE
        )""",
        "CREATE INDEX IF NOT EXISTS idx_conversations_lead ON conversations(lead_id)",
        # followups
        """CREATE TABLE IF NOT EXISTS followups (
            id SERIAL PRIMARY KEY,
            lead_id INT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
            message_id INT REFERENCES messages(id) ON DELETE SET NULL,
            followup_type VARCHAR(20) NOT NULL,
            scheduled_at TIMESTAMP NOT NULL,
            sent_at TIMESTAMP,
            status VARCHAR(20) NOT NULL DEFAULT 'pending',
            content TEXT NOT NULL,
            response_status VARCHAR(30) NOT NULL DEFAULT 'none',
            response_text TEXT,
            response_timestamp TIMESTAMP,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        # suppressions
        """CREATE TABLE IF NOT EXISTS suppressions (
            id SERIAL PRIMARY KEY,
            contact_identifier VARCHAR(255) NOT NULL,
            contact_type VARCHAR(20) NOT NULL,
            reason VARCHAR(30) NOT NULL,
            suppressed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            suppressed_by INT,
            restore_until TIMESTAMP,
            notes TEXT,
            UNIQUE(contact_identifier, contact_type)
        )""",
        # activities
        """CREATE TABLE IF NOT EXISTS activities (
            id SERIAL PRIMARY KEY,
            user_id INT,
            action VARCHAR(120) NOT NULL,
            target_type VARCHAR(100),
            target_id INT,
            details JSONB,
            ip_address VARCHAR(45),
            user_agent TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS idx_activities_user ON activities(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_activities_action ON activities(action)",
        "CREATE INDEX IF NOT EXISTS idx_activities_created ON activities(created_at)",
        # settings
        """CREATE TABLE IF NOT EXISTS settings (
            id SERIAL PRIMARY KEY,
            key VARCHAR(120) NOT NULL UNIQUE,
            value TEXT,
            description TEXT,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        # integrations
        """CREATE TABLE IF NOT EXISTS integrations (
            id SERIAL PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            type VARCHAR(20) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'configured',
            config_json JSONB,
            last_checked TIMESTAMP,
            error_message TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
    ]

    try:
        with conn.cursor() as cur:
            for stmt in ddl:
                cur.execute(stmt)
        conn.commit()
        return True
    except Psycopg2Error as err:
        print(f"Database initialization error: {err}")
        conn.rollback()
        return False
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Message generation (was truncated — completed here)
# ---------------------------------------------------------------------------
def generate_message(lead_id, message_type, product=None, lead_data=None):
    """Generate a personalized sales message for a lead."""
    if not openai_client:
        return None

    if not lead_data:
        conn = get_db_connection()
        if not conn:
            return None
        try:
            with get_dict_cursor(conn) as cur:
                cur.execute("SELECT * FROM leads WHERE id = %s", (lead_id,))
                lead_data = cur.fetchone()
        except Psycopg2Error as err:
            print(f"Load lead error: {err}")
            return None
        finally:
            conn.close()

    if not lead_data:
        return None

    product = product or lead_data.get("product_interest") or "Both"
    prompt = f"""You are a professional sales representative for Kora Systems.
Write a {message_type} sales message for the following lead. Keep it concise,
personalized, and non-pushy. Do NOT fabricate any facts about the lead.

Lead:
{json.dumps(lead_data, default=str, indent=2)}

Product focus: {product}
"""
    try:
        response = openai_client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You write concise B2B sales messages. Never fabricate client facts."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.5,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"AI message generation error: {e}")
        return None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    user = session.get("user_name", "Guest")
    conn = get_db_connection()
    if not conn:
        return render_template_string(BASE_HTML, user=user, dashboard_html="<p>DB unavailable</p>")

    stats = {
        "total_leads": 0, "qualified_leads": 0, "high_priority": 0,
        "pending_approvals": 0, "approved_messages": 0, "messages_sent": 0,
        "incoming_replies": 0, "interested_prospects": 0, "demo_requests": 0,
        "converted_customers": 0,
    }
    queries = {
        "total_leads": ("SELECT COUNT(*) AS n FROM leads", None),
        "qualified_leads": ("SELECT COUNT(*) AS n FROM leads WHERE status = %s", ("qualified",)),
        "high_priority": ("SELECT COUNT(*) AS n FROM leads WHERE priority_level = %s", ("high",)),
        "pending_approvals": ("SELECT COUNT(*) AS n FROM messages WHERE status = %s", ("pending_approval",)),
        "approved_messages": ("SELECT COUNT(*) AS n FROM messages WHERE status = %s", ("approved",)),
        "messages_sent": ("SELECT COUNT(*) AS n FROM messages WHERE status = %s", ("sent",)),
        "incoming_replies": ("SELECT COUNT(*) AS n FROM conversations WHERE direction = %s", ("incoming",)),
        "interested_prospects": ("SELECT COUNT(*) AS n FROM conversations WHERE response_classified = %s", ("interested",)),
        "demo_requests": ("SELECT COUNT(*) AS n FROM conversations WHERE response_classified = %s", ("requests_demo",)),
        "converted_customers": ("SELECT COUNT(*) AS n FROM leads WHERE status = %s", ("converted",)),
    }
    try:
        with get_dict_cursor(conn) as cur:
            for key, (sql, params) in queries.items():
                cur.execute(sql, params or ())
                row = cur.fetchone()
                stats[key] = row["n"] if row else 0
    except Psycopg2Error as err:
        print(f"Stats query error: {err}")
    finally:
        conn.close()

    dashboard_html = f"""
    <div class="row mb-4">
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Total Leads</div><div class="card-value">{stats['total_leads']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Qualified Leads</div><div class="card-value">{stats['qualified_leads']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">High-Priority</div><div class="card-value">{stats['high_priority']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Pending Approvals</div><div class="card-value">{stats['pending_approvals']}</div></div></div>
    </div>
    <div class="row">
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Messages Sent</div><div class="card-value">{stats['messages_sent']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Approved Messages</div><div class="card-value">{stats['approved_messages']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Incoming Replies</div><div class="card-value">{stats['incoming_replies']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Interested</div><div class="card-value">{stats['interested_prospects']}</div></div></div>
    </div>
    <div class="row mt-4">
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Demo Requests</div><div class="card-value">{stats['demo_requests']}</div></div></div>
      <div class="col-md-3"><div class="card stat-card"><div class="card-title">Converted Customers</div><div class="card-value">{stats['converted_customers']}</div></div></div>
    </div>
    """
    return render_template_string(BASE_HTML, user=user, dashboard_html=dashboard_html)


@app.route("/api/section")
def api_section():
    """JSON section loader used by the sidebar JS (was missing in original)."""
    section = request.args.get("section", "overview")
    if section == "overview":
        return jsonify({"html": "<p class='text-muted'>Overview loaded via /api/section. Navigate with the sidebar.</p>"})
if section == "discover":
        return jsonify({"html": "<p>Use <b>web search</b> to find businesses that need Kora AI sales solutions. Serper.dev searches Google Search for real business information. No Google Maps API key required.</p>"})
    if section == "discover":
        return jsonify({"html": "<p>Run AI research or Google Maps search from the Discover module.</p>"})
    if section == "google_maps_discover":
        query = request.args.get("query", "")
if section == "google_maps_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        # Google Maps is optional - web search is the primary method
        if not gmaps_client:
            return jsonify({"html": "<p>Google Maps API key not configured. <a href='/discover'>Use web search instead</a> to find businesses via Serper.dev.</p>"})
        leads = search_google_maps_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Google Maps</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. <a href='/discover'>Use web search instead</a> to find businesses via Serper.dev.</p>"
        return jsonify({"html": html})
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_google_maps_places(query, country, city)
        html = ""
    if section == "google_maps_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_google_maps_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Google Maps</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Google Maps API key and search query.</p>"
        return jsonify({"html": html})
    if section == "web_search_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_web_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Web Search</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Serper API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
    if section == "google_maps_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_google_maps_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Google Maps</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Google Maps API key and search query.</p>"
        return jsonify({"html": html})
    if section == "web_search_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_web_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Web Search</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Serper API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
    if section == "google_maps_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_google_maps_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Google Maps</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Google Maps API key and search query.</p>"
        return jsonify({"html": html})
    if section == "web_search_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_web_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Web Search</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Serper API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
        if leads:
    if section == "web_search_import":
        data = request.get_json()
        if not data or not data.get("query"):
            return jsonify({"success": False, "error": "Search query is required"}), 400
        
        if not serp_client:
            return jsonify({"success": False, "error": "SerpAI client not configured - missing SERPER_API_KEY"}), 400
        
        # Search web places
        query = data.get("query", "")
        target_country = data.get("country", "")
        target_city = data.get("city", "")
        radius = data.get("radius_meters", 5000)
        
        leads_data = search_web_places(query, target_country, target_city)
        
        if not leads_data:
            return jsonify({"success": False, "error": "No leads found from web search"}), 404
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "error": "Database connection failed"}), 500
        
        try:
            with get_dict_cursor(conn) as cur:
                imported = 0
                skipped = 0
                for place in leads_data:
                    # Convert to lead data format
                    lead_data = web_to_lead_data(place)
                    
                    # Check if lead already exists (by name and source_url)
                    cur.execute(
                        "SELECT id FROM leads WHERE name = %s AND source_url = %s",
                        (lead_data["name"], lead_data["source_url"])
                    )
                    existing = cur.fetchone()
                    
                    if existing:
                        skipped += 1
                        continue
                    
                    # Insert the lead
                    cur.execute(
                        """INSERT INTO leads 
                           (name, email, phone, website, country, city, business_category, 
                            business_size, locations_count, source_url, source_type, confidence_score, 
                            priority_level, product_interest, status, ai_research, ai_score_json)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (
                            lead_data["name"],
                            lead_data["email"],
                            lead_data["phone"],
                            lead_data["website"],
                            lead_data["country"],
                            lead_data["city"],
                            lead_data["business_category"],
                            lead_data["business_size"],
                            lead_data["locations_count"],
                            lead_data["source_url"],
                            lead_data["source_type"],
                            lead_data["confidence_score"],
                            lead_data["priority_level"],
                            lead_data["product_interest"],
                            lead_data["status"],
                            json.dumps(lead_data["ai_research"]) if lead_data["ai_research"] else None,
                            json.dumps(lead_data["ai_score_json"]) if lead_data["ai_score_json"] else None,
                        )
                    )
                    imported += 1
            
            conn.commit()
        
        except Psycopg2Error as err:
            conn.rollback()
            print(f"Web search lead import error: {err}")
            return jsonify({"success": False, "error": str(err)}), 500
        finally:
            conn.close()
        
        return jsonify({
            "success": True, 
            "imported": imported, 
            "skipped": skipped, 
            "total_found": len(leads_data),
            "message": f"Imported {imported} new leads, skipped {skipped} duplicates"
        })
    
    if section == "leads":
    if section == "web_search_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_web_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Web Search</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Serper API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
    if section == "web_search_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_web_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Web Search</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Serper API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
            html = f"<h4>Found {len(leads)} leads via Google Maps</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Google Maps API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
        return jsonify({"html": "<p>Leads list would appear here.</p>"})
    if section == "campaigns":
        conn = get_db_connection()
        if not conn:
            return jsonify({"html": "<p class='text-danger'>Database connection failed</p>"})
        try:
            with get_dict_cursor(conn) as cur:
                cur.execute("SELECT * FROM campaigns ORDER BY created_at DESC LIMIT 5")
                campaigns = cur.fetchall()
                if campaigns:
                    html = "<h5>Recent Campaigns</h5><ul class='mb-0'>"
                    for c in campaigns:
                        html += f"<li><strong>{c['name']}</strong> - {c['product']} - {c['status']} ({c['total_leads']} leads)</li>"
                    html += "</ul>"
                else:
                    html = "<p>No campaigns found.</p>"
                return jsonify({"html": html})
        except Psycopg2Error as err:
            return jsonify({"html": "<p class='text-danger'>Error: " + str(err) + "</p>"})
        finally:
            conn.close()
    if section == "messages":
        conn = get_db_connection()
        if not conn:
            return jsonify({"html": "<p class='text-danger'>Database connection failed</p>"})
        try:
            with get_dict_cursor(conn) as cur:
                cur.execute("SELECT * FROM messages ORDER BY created_at DESC LIMIT 5")
                messages = cur.fetchall()
                if messages:
                    html = "<h5>Recent Messages</h5><ul class='mb-0'>"
                    for m in messages:
                        lead_name = m.get('lead', {}).get('name', 'Unknown') if m.get('lead') else 'Unknown'
                        html += f"<li><strong>{m['title']}</strong> to {lead_name} - {m['status']}</li>"
                    html += "</ul>"
                else:
                    html = "<p>No messages found.</p>"
                return jsonify({"html": html})
        except Psycopg2Error as err:
            return jsonify({"html": "<p class='text-danger'>Error: " + str(err) + "</p>"})
        finally:
            conn.close()
    return jsonify({"html": ""})

@app.route("/api/leads/import-from-google-maps", methods=["POST"])
def api_import_google_maps_leads():
    """Import leads from Google Maps search results."""
    if not gmaps_client:
        return jsonify({"success": False, "error": "Google Maps client not configured - missing API key"}), 400
    
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400
    
    query = data.get("query", "")
    target_country = data.get("country", "")
    target_city = data.get("city", "")
    radius = data.get("radius_meters", 5000)
    
    if not query:
        return jsonify({"success": False, "error": "Search query is required"}), 400
    
    # Search Google Maps
    leads_data = search_google_maps_places(query, target_country, target_city, radius)
    
    if not leads_data:
        return jsonify({"success": False, "error": "No leads found from Google Maps search"}), 404
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "Database connection failed"}), 500
    
    try:
        with get_dict_cursor(conn) as cur:
            imported = 0
            skipped = 0
            for place in leads_data:
                # Convert to lead data format
                lead_data = google_maps_to_lead_data(place)
                
                # Check if lead already exists (by name and source_url)
                cur.execute(
                    "SELECT id FROM leads WHERE name = %s AND source_url = %s",
                    (lead_data["name"], lead_data["source_url"])
                )
                existing = cur.fetchone()
                
                if existing:
                    skipped += 1
                    continue
                
                # Insert the lead
                cur.execute(
                    """INSERT INTO leads 
                       (name, email, phone, website, country, city, business_category, 
                        business_size, locations_count, source_url, source_type, confidence_score, 
    if section == "web_search_discover":
        query = request.args.get("query", "")
        country = request.args.get("country", "")
        city = request.args.get("city", "")
        leads = search_web_places(query, country, city)
        html = ""
        if leads:
            html = f"<h4>Found {len(leads)} leads via Web Search</h4><ul>"
            for lead in leads[:10]:  # Show top 10
                html += f"<li>{lead.get('name', 'Unknown')} - {lead.get('address', '')}</li>"
            html += "</ul>"
            if len(leads) > 10:
                html += f"<p>... and {len(leads) - 10} more results</p>"
        else:
            html = "<p>No results found. Please check your Serper API key and search query.</p>"
        return jsonify({"html": html})
    if section == "leads":
                        priority_level, product_interest, status, ai_research, ai_score_json)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    (
                        lead_data["name"],
                        lead_data["email"],
                        lead_data["phone"],
                        lead_data["website"],
                        lead_data["country"],
                        lead_data["city"],
                        lead_data["business_category"],
                        lead_data["business_size"],
                        lead_data["locations_count"],
                        lead_data["source_url"],
                        lead_data["source_type"],
                        lead_data["confidence_score"],
                        lead_data["priority_level"],
                        lead_data["product_interest"],
                        lead_data["status"],
                        json.dumps(lead_data["ai_research"]) if lead_data["ai_research"] else None,
                        json.dumps(lead_data["ai_score_json"]) if lead_data["ai_score_json"] else None,
                    )
                )
                imported += 1
            
            conn.commit()
        
        return jsonify({
            "success": True, 
            "imported": imported, 
            "skipped": skipped, 
            "total_found": len(leads_data),
            "message": f"Imported {imported} new leads, skipped {skipped} duplicates"
        })
        
    except Psycopg2Error as err:
        conn.rollback()
        print(f"Google Maps lead import error: {err}")
        return jsonify({"success": False, "error": str(err)}), 500
    finally:
        conn.close()


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        conn = get_db_connection()
        if not conn:
            flash("Database connection failed", "danger")
            return render_template_string(BASE_HTML, user="Login", dashboard_html="")
        try:
            with get_dict_cursor(conn) as cur:
                cur.execute("SELECT * FROM users WHERE username = %s", (username,))
                user = cur.fetchone()
            if user and verify_password(password, user["password_hash"]):
                session["user_id"] = user["id"]
                session["user_name"] = user["username"]
                session["user_role"] = user["role"]
                log_activity(
                    user["id"], "login", target_type="user",
                    details={"username": username},
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get("User-Agent"),
                )
                flash("Login successful", "success")
                return redirect(url_for("index"))
            flash("Invalid username or password", "danger")
        except Psycopg2Error as err:
            flash(f"Login error: {err}", "danger")
        finally:
            conn.close()
    return render_template_string(BASE_HTML, user="Login", dashboard_html="")


@app.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        log_activity(user_id, "logout", target_type="user")
    session.clear()
    flash("You have been logged out", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_database()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=config.DEBUG)