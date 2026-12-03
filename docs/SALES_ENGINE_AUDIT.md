# Kora AI Sales Engine - Repository Audit

## Executive Summary

This audit covers two repositories: **Kora AI Leads Automation** (Python/Flask sales application) and **KoraSystems** (Next.js/Turborepo monorepo serving as the primary business platform). The objective is to transform the Kora-AI-Leads-Automation into the intelligent sales, marketing operations, and customer acquisition engine for Kora Systems.

## 1. Kora AI Leads Automation Audit

### 1.1 Location

- `c:\Users\Phemcode\Desktop\kora-ai-sales\`
- Single-file application: `kora_ai_sales.py`

### 1.2 Technology Stack

- **Framework:** Flask (Python)
- **Language:** TypeScript (for frontend embed), Python (backend)
- **Database:** PostgreSQL (via psycopg2)
- **API:** Flask REST endpoints
- **AI:** OpenAI GPT models (gpt-4o-mini configured)
- **Search:** Serper.dev (web search), Google Maps API
- **Auth:** Flask-Bcrypt password hashing, Flask-Session, CORS
- **Rate Limiting:** Flask-Limiter (200/day, 50/hour per IP)
- **Env:** python-dotenv

### 1.3 Database Schema (Existing Tables)

| Table | Key Columns | Notes |
|-------|------------|-------|
| `users` | id, username, email, password_hash, role, is_active, last_login, created_at, updated_at | Role defaults to 'viewer', bcrypt hashed passwords |
| `leads` | id, name, email, phone, website, country, city, business_category, business_size, locations_count, source_url, source_type, confidence_score, priority_level, product_interest, status, ai_research (JSONB), ai_score_json (JSONB), assigned_to (FK→users), created_at, updated_at | Core lead table; confidence_score defaults to 0, priority_level defaults to 'low' |
| `campaigns` | id, name, product, target_countries, target_categories, lead_score_threshold, status, total_leads, sent_count, approved_count, converted_count, created_at, updated_at | Product: 'SwiftPOS' or 'SalesPilot' or 'Both' |
| `messages` | id, campaign_id (FK→campaigns), lead_id (FK→leads), message_type, channel, title, content, subject, status, sent_at, provider_message_id, response_status, reply_text, reply_timestamp, created_at, updated_at | Status: draft, pending_approval, sent; tracks provider IDs |
| `conversations` | id, lead_id (FK→leads), channel, direction, subject, content, direction_timestamp, response_classified, suggested_response, ai_processed, read | direction: incoming/outgoing; response_classified: interested/wants_more/demo_request/pricing_not_interested/unsubscribe_other |
| `activities` | id, user_id, action, target_type, target_id, details (JSONB), ip_address, user_agent, created_at | Audit logging |

### 1.5 Existing Functions & Features

- **Lead Discovery:** `search_google_maps_places()`, `search_web_places()` - uses external APIs (Serper/Google Maps)
- **Lead Import:** `import_places()` - with deduplication check by name+source_url
- **Place-to-Lead:** `place_to_lead()` - categorizes by business types (supermarket, restaurant, pharmacy, retail)
- **Database Init:** `init_database()` - creates all tables if not exist
- **Auth:** `login()`, `logout()`, password verification via bcrypt
- **Activities:** `log_activity()` - audit trail for user actions
- **Dashboard:** Bootstrap-based embedded HTML dashboard

### 1.6 Configuration (.env)

Required environment variables:
- `DATABASE_URL` or PostgreSQL host/port/db/user/password
- `FLASK_SECRET_KEY`
- `OPENAI_API_KEY` (required for research, scoring, messages)
- `SERPER_API_KEY` (required for web search lead discovery)
- `GOOGLE_MAPS_API_KEY` (optional, for Google Maps search)
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`
- `WHATSAPP_API_URL`, `WHATSAPP_API_TOKEN`
- `N8N_WEBHOOK_URL`, `N8N_WEBHOOK_SECRET`
- `APP_BASE_URL`

### 1.7 Strengths

### 1.8 Weaknesses & Incomplete Features

- **No AI research functionality** - `ai_research` and `ai_score_json` fields exist but no implementation
- **No lead scoring engine** - `priority_level` defaults to 'low', no configurable scoring
- **No product matching** - `product_interest` defaults to 'Both', no SwiftPOS/SalesPilot recommendation logic
- **No AI message generation** - message generation not implemented beyond basic templates
- **No human approval workflow** - approval queue concept exists in README but not in code
- **No campaign management** - basic campaigns table but no API for create/manage campaigns
- **No WhatsApp integration** - only placeholders in config
- **No n8n webhook handlers** - endpoints defined in README but not implemented in code
- **No duplicate detection beyond name+source_url** - limited deduplication
- **No lead research AI** - research reports not generated
- **No product-specific messaging** - generic messages only
- **No demo booking functionality** - not implemented
- **No conversion tracking** - basic converted_count in campaigns but no pipeline
- **No WhatsApp inbound/outbound** - only config placeholders
- **No suppressions/opt-out management** - not implemented
- **No follow-up management** - mentioned in README but not in code
- **No localisation for African markets** - hardcoded default business categories

### 1.9 Architecture Gaps vs Requirements

| Requirement | Current Status |
|-----------|---------------|
| Business discovery (categories, locations, sources) | Partial - Google Maps/web search only, no country/city filtering in results |
| AI Business Research | Not implemented |
| Intelligent Lead Scoring (0-100, explainable) | Not implemented |
| Product Matching (SwiftPOS/SalesPilot/NEOBANK) | Not implemented |
| AI Sales Assistant (personalized messages) | Not implemented |
| Sales Pipeline (ALL stages: NEW→WON→LOST etc.) | Not implemented (only status='new'/qualified') |
| Email integration (SMTP, templates, approval) | SMTP config only, no template or approval workflow |
| WhatsApp Business API | Not integrated |
| Human Approval for outbound campaigns | Not implemented |
| Demo Booking | Not implemented |
| Conversion tracking & onboarding to KoraSystems | Not implemented |
| n8n workflows | Defined in README, not code |
| Dashboard with 17 sections | Only overview + discover + leads basic |
| African market targeting (Kenya, Uganda, etc.) | Partial - defaults exist but no market-specific logic |
| Duplicate detection | Basic (name+source_url) |
| Source URL and timestamp tracking | Present in leads table |
| Configurable scoring criteria | Not implemented |

## 2. KoraSystems Audit

### 2.1 Location

- GitHub: https://github.com/PhemcodeJay/KoraSystems

### 2.2 Technology Stack

- **Framework:** Next.js (React)
- **Monorepo:** pnpm/Turborepo
- **Language:** TypeScript
- **Database:** PostgreSQL (with dedicated "kora" schema)
- **ORM:** Prisma
- **Authentication:** Session-based with SESSION_SECRET and JWT_SECRET
- **Payments:** M-Pesa (C2B), Crypto (TRON, Solana)
- **Deployment:** Vercel

### 2.3 Key Features (from README)

- **SME Sales:** sales, products, inventory, onboarding
- **SwiftPOS:** Point-of-sale, sales recording, inventory, M-Pesa payments, business visibility
- **SalesPilot:** Sales analytics, inventory intelligence, demand forecasting, business performance insights
- **Neobank:** Crypto wallets, M-Pesa buy goods/till, sandbox verified
- **Customer:** Registration, live verification (sandbox), onboarding
- **Supplier:** Management, supplier exchange platform
- **Admin:** Full platform administration

### 2.4 Architecture

### 2.5 Authentication & Authorization

### 2.6 Database Schema (Prisma)

### 2.7 Products

### 2.8 Integration Points

### 2.9 Production Readiness Status

### 2.10 Gaps vs Requirements

- No direct Python/Flask integration (should not rebuild main platform)
- Customer and subscription records exist - should not create competing database
- Authentication already exists - should use for integration
- Product catalog and billing records exist

## 3. Cross-Repository Analysis

### 3.1 Integration Opportunities

1. **Authenticated API integration** between Kora AI Sales and KoraSystems
2. **Use existing Kora customer/subscription records** instead of creating competing records
3. **KoraSystems authentication** should protect integration endpoints
4. **Customer onboarding handoff** from Kora AI Sales to KoraSystems via authenticated APIs

### 3.2 Duplicated Functionality

- Lead database exists in both: Kora AI Leads has `leads` table; KoraSystems has customer/supplier tables
- Need to map leads → KoraSystems customers, not duplicate

### 3.3 Incomplete Features (Kora AI Leads)

- AI research, scoring, product matching not coded
- Human approval workflow not implemented
- n8n webhooks not implemented
- Email/WhatsApp sending not implemented
- Demo booking not implemented
- Pipeline stages beyond 'new'/'qualified' not present

### 3.4 Working Functionality (Kora AI Leads)

- Flask app runs locally
- PostgreSQL connection and table init works
- Lead import from web search and Google Maps (with dedup)
- Basic dashboard display
- User login/logout
- Health check endpoint

### 3.5 Critical Dependencies Missing

- OpenAI API key (required for AI features)
- Serper API key (required for lead discovery)
- SMTP credentials (required for email sending)
- WhatsApp Business API credentials
- n8n webhook URL/secret

## 4. Summary of Findings

**Overall System Health:** Partially functional prototype with significant gaps between designed architecture (per README) and implemented code.

**Priority Gaps (High to Low):**

1. AI Research engine (business research per lead)
2. Lead Scoring engine (configurable 0-100 with explanation)
3. Product Matching (SwiftPOS/SalesPilot recommendation)
4. AI Sales Assistant (personalized message generation)
5. Human Approval Queue (critical for compliance)
6. Full CRM Pipeline (ALL stages from NEW to LOST)
7. Email integration (SMTP sending + templates + approval)
8. WhatsApp Business API integration
9. Demo Booking module
10. Conversion tracking & KoraSystems customer onboarding
11. n8n workflow automation
12. Dashboard with 17 sections and real metrics

**Recommendation:** Begin with PHASE 1 audit completion and database migration to add missing tables/columns, then implement the smallest complete revenue-generating workflow (Business Discovery → Research → Scoring → Product Matching → Message Generation → Human Approval → Email sending).

- Phase 1 (Q1 2025): ✅ Completed
- Phase 2 (Q2 2025): 🟡 In progress (re-scoped for Q1 2027)
- Phase 3 (H2 2025): ⏳ Planned (re-scoped for H2 2027)

- M-Pesa C2B integration (sandbox verified, production pending)
- Crypto deposit/withdrawal (TRON, Solana)
- Potential API endpoints for lead/customer integration

- **SwiftPOS:** Primary target: Kenyan retail businesses, supermarkets and wholesalers
- **SalesPilot:** Primary target: SMEs, distributors and businesses with sales and inventory reporting needs
- **Neobank:** Excluded from active commercial campaigns until legally and operationally ready

- Uses Prisma ORM with dedicated `kora` schema
- Key tables likely include: users, customers, products, subscriptions, transactions, ledger entries
- Transaction ledger provides double-entry trail
- GET /api/ledger/reconcile returns 30-day summary for auditors

- SESSION_SECRET and JWT_SECRET must be generated via `openssl rand -base64 48`
- Stored in CI secrets; placeholder values rejected by `check:deps`
- Role-based access controls
- Kenya Data Protection Act compliance (consent, purpose limitation, data minimisation, secure deletion)

- Single Next.js app in `apps/platform`
- All routes (SwiftPOS, SalesPilot, Neobank, SME, supplier, admin) served on one origin
- PostgreSQL tables live in dedicated `kora` schema
- Data isolation principles enforced

- Functional Flask app with PostgreSQL integration
- Deduplication on lead import (name + source_url check)
- Role-based access (viewer role)
- Audit logging via activities table
- Rate limiting on API endpoints
- Configurable via .env environment variables
- Embedded HTML dashboard (no separate frontend repo needed)

### 1.4 Existing API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Index/dashboard page |
| `/api/section` | GET | Section-based dashboard content (discover/leads/campaigns/messages/overview) |
| `/api/leads/import-from-web-search` | POST | Import leads from Serper web search |
| `/api/leads/import-from-google-maps` | POST | Import leads from Google Maps |
| `/api/dashboard/stats` | GET | Dashboard statistics (requires auth) |
| `/login` | GET/POST | Login page |
| `/logout` | GET | Logout |
| `/health` | GET | Health check |