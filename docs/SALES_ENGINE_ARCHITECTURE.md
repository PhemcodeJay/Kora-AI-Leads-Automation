# Kora AI Sales Engine - Architecture

## 1. High-Level Architecture

The Kora AI Sales Engine operates as an integrated layer between the Kora AI Leads Automation (Python/Flask) and the KoraSystems platform (Next.js/Turborepo). The architecture follows these principles:

### 1.1 Component Diagram

```
+----------------------+         authenticated API         +---------------------+
|  Kora AI Sales Engine |  <--------------------------->  |  KoraSystems Platform |
|  (Flask + PostgreSQL) |  Integration API Endpoints  |  (Next.js + Prisma)  |
+----------------------+                                  +---------------------+
       ^                                                   ^
       |                                                   |
       |   n8n Workflows                                   |   Customer Records |
       |   (external automation)                           |   (subscriptions,   |
       +---------------------------------------------------|    billing, accounts)|
                                                            +---------------------+

+----------------------+         +----------------------+
|  External Services   |         |  AI Provider (OpenAI)|
|  (Serper, Google Maps)|         |  (gpt-4o-mini, embeddings)|
+----------------------+         +----------------------+

+----------------------+
|  n8n Automation      |
|  (workflow JSONs)    |
+----------------------+
```

### 1.2 Data Flow

1. **Business Discovery** → Serper/Google Maps search → Leads imported to PostgreSQL
2. **AI Research** → OpenAI GPT generates business research report → stored in `lead_research`
3. **Lead Scoring** → Configurable engine evaluates leads → stored in `lead_scores`
4. **Product Matching** → SwiftPOS/SalesPilot/Neobank recommendation → stored in lead record
5. **AI Message Generation** → Personalized emails/WhatsApp messages → stored in `messages`
6. **Human Approval** → Administrator reviews → approved messages sent via SMTP/WhAPI
7. **Pipeline Movement** → Lead progresses through stages → auditable activity log
8. **Demo Booking** → Scheduling → conversion to customer → KoraSystems API onboarding
9. **Conversion** → Customer created in KoraSystems via authenticated API → lead suppressed

---
## 1.3 Integration Architecture

### 1.3.1 API Integration Patterns

All integration between Kora AI Sales and KoraSystems uses **authenticated API endpoints**:

#### Service Authentication
- JWT-based service accounts for inter-service communication
- Each microservice/service has a unique service ID and secret
- Tokens validated via `/api/integration/auth/validate` endpoint

#### Scoped Authorization
- Endpoints scoped by user role and lead ownership
- Example: `/api/integration/leads/qualify` requires `lead:write` scope
- Admins have broader scope; viewers have read-only

#### Request Validation
- All inbound payloads validated against JSON schemas
- OpenAPI 3.1 specification for all endpoints
- Validation errors return structured error responses

#### Rate Limiting
- Global rate limits per service account
- Per-endpoint limits (e.g., 100/min per endpoint)
- IP-based fallback limits

#### Webhook Signatures
- HMAC-SHA256 signatures for all webhook deliveries
- Shared secret configured per integration
- Timestamp validation (5-minute window)

#### Idempotency
- Idempotency keys for all write operations
- Safe retry without duplicate side effects
- Example: POST /api/integration/leads includes `Idempotency-Key` header

### 1.3.2 Key Integration Endpoints

| Endpoint | Direction | Description | Auth Required |
|----------|-----------|-------------|---------------|
| `POST /api/integration/leads` | AI Sales → KoraSystems | Import new lead from Kora AI Sales | Service JWT |
| `POST /api/integration/leads/qualify` | AI Sales → KoraSystems | Qualify lead and update status | Service JWT |
| `GET /api/integration/products` | Both | Get product catalog (SwiftPOS, SalesPilot) | None (public) |
| `POST /api/integration/demos` | AI Sales → KoraSystems | Book demo for prospect | Service JWT + user auth |
| `POST /api/integration/prospects/convert` | AI Sales → KoraSystems | Convert prospect to KoraSystems customer | Service JWT |
| `GET /api/integration/campaign-performance` | Both | Campaign metrics and revenue attribution | Service JWT |

### 1.3.3 Data Mapping Strategy

**Kora AI Leads → KoraSystems Customers**

| Kora AI Leads Field | KoraSystems Mapping | Notes |
|---------------------|---------------------|-------|
| `leads.name` | `customers.name` | Required field |
| `leads.email` | `customers.email` | Must be valid format |
| `leads.phone` | `customers.phone` | Optional |
| `leads.website` | `customers.website` | Optional |
| `leads.country/city` | `customers.location` | African markets primarily |
| `leads.business_category` | `customers.industry` | Mapped to SME categories |
| `leads.product_interest` | `subscriptions.product` | SwiftPOS or SalesPilot |
| `lead_scores.score` | `customers.lead_score` | Numerical 0-100 |
| `campaigns.name` | `customers.source_campaign` | Tracking |

**Important:** Never create duplicate customer records. Check KoraSystems by email/phone before creating.

## 1.4 Database Architecture

### 1.4.1 PostgreSQL Schema (Kora AI Sales)

The Kora AI Sales engine uses PostgreSQL with the following tables (expanded from existing base):

#### Core Tables (Existing - enhanced)

| Table | Key Changes |
|-------|-------------|
| `users` | Add `role` (admin/viewer/sales), `is_active`, `last_login` |
| `leads` | Add indexes, constraints, source_timestamp, lead_source_details |
| `campaigns` | Add product-specific tracking, conversion funnels |
| `messages` | Add template references, approval tracking |
| `conversations` | Add AI classification, reply tracking |
| `activities` | Enhanced audit trail |

#### New Tables (Required for Sales Engine)

| Table | Purpose |
|-------|---------|
| `lead_contacts` | Store verified contact information per lead |
| `lead_research` | AI-generated business research reports |
| `lead_scores` | Scoring engine results (configurable criteria) |
| `campaign_leads` | Junction table: campaigns ↔ leads (qualification status) |
| `sales_messages` | Generated message drafts with versioning |
| `approvals` | Human approval queue (critical for compliance) |
| `followups` | Scheduled follow-up tasks |
| `demo_bookings` | Demo scheduling and attendance |
| `proposals` | Generated proposals for prospects |
| `convert_records` | Customer conversion records |
| `suppressions` | Opt-out / suppression list |
| `integration_configs` | External service configurations |
| `sales_settings` | Application configuration per tenant |
| `conversion_records` | Revenue attribution and tracking |

#### Relationship Diagram

```
users (1)---(m)activities
users (1)---(m)leads (assigned_to)
leads (1)---(m)conversations (lead_id)
leads (1)---(m)messages (lead_id)
leads (1)---(m)campaign_leads (lead_id)
campaigns (1)---(m)campaign_leads (campaign_id)
leads (1)---(1)lead_contacts (contact_type)
lead_scores (1)---(1)leads (lead_id)
sales_messages (1)---(m)approvals (message_id)
approvals (1)---(m)followups (approval_id)
lead_id (1)---(m)demo_bookings (lead_id)
lead_id (1)---(m)proposals (lead_id)
proposals (1)---(m)convert_records (proposal_id)
convert_records (1)---(1)customers (KoraSystems) (converted_lead_id)
suppressions (1)---(m)leads (lead_id) -- opt-out

## 1.5 Communication Architecture

### 1.5.1 Email Workflow

```
+----------------------+     +----------------------+     +----------------------+
|  AI Generator        |     |  Approval Queue      |     |  SMTP Service        |
|  (OpenAI)            |     |  (Admin review)      |     |  (SendGrid/SMTP)     |
+----------+-----------+ +----------+-----------+ +----------+-----------+
         |                   |                   |
         |                   |                   v
         |                   |         +---------------------+
         |                   +--------->|  Outbound Email     |
         |                   |         |  (with tracking)    |
         |                   |         +---------------------+
         |                   |                   |
         v                   v                   v
   Message Draft    Approved/Rejected   Sending Log
   Generated        (Human)             (Provider status)
```

### 1.5.2 WhatsApp Workflow

```
+----------------------+     +----------------------+     +----------------------+
|  AI Generator        |     |  Approval Queue      |     |  WhatsApp Business   |
|  (OpenAI)            |     |  (Admin review)      |     |  API Provider        |
+----------+-----------+ +----------+-----------+ +----------+-----------+
         |                   |                   |
         |                   |                   v
         |                   +--------->|  Approved Template  |
         |                   |         |  (Template ID)      |
         |                   |         +---------------------+
         |                   |                   |
         |                   v                   v
         |                Outbound Message   Delivery Status
         |                   (Webhook)       (Provider)
         v
   Conversation History
```

### 1.5.3 Human Approval Workflow

All initial outbound campaigns require human approval:

## 1.6 n8n Automation Architecture

### 1.6.1 Workflow Interfaces

n8n workflows interact with the Kora AI Sales Engine via:

| Workflow | Trigger | API Calls |
|----------|---------|-----------|
| W1: Business Discovery → Deduplication → Research | Webhook POST /api/n8n/discovery | Import leads, check dedup, research |
| W2: Research → Qualification → Product Matching | Webhook POST /api/n8n/research | Research data, scoring, product match |
| W3: Qualified Lead → Message Generation → Human Approval | Webhook POST /api/messages/generate | Generate message, queue for approval |
| W4: Approved Message → Permission Verification → Email/WhAPI Sending | Webhook POST /api/messages/approve | Send via SMTP/WhAPI |
| W5: Incoming Reply → AI Classification → Sales Notification | Webhook POST /api/webhooks/email/whatsapp | Classify, notify admin |
| W6: Interested Prospect → Demo Scheduling → Follow-up | Webhook POST /api/demos/schedule | Book demo, send confirmations |
| W7: Demo Completed → Proposal Generation → Pipeline Update | Webhook POST /api/proposals/generate | Generate proposal, update pipeline |
| W8: Confirmed Customer → KoraSystems Onboarding | Webhook POST /api/integration/prospects/convert | API call to KoraSystems |
| W9: Campaign Performance → Revenue Attribution → Dashboard | Scheduled trigger | Aggregate metrics, update dashboard |

### 1.6.2 Webhook Security

- All n8n webhooks require `secret` query parameter matching `N8N_WEBHOOK_SECRET`
- Request body validated against schema
- Idempotency keys for retry safety
- Rate limiting per n8n instance

## 1.7 Security Architecture

### 1.7.1 Authentication & Authorization

- **Service Accounts:** JWT tokens for inter-service communication
- **User Sessions:** Flask session-based for admin UI
- **Role-Based Access Control:**
  - `admin`: Full access to all features
  - `sales`: Can manage leads, messages, campaigns
  - `viewer`: Read-only access to dashboards and reports
- **CSRF Protection:** Enabled for all state-changing endpoints
- **Session Security:** HttpOnly, Secure cookies; SameSite=Lax

### 1.7.2 Secret Management

- **Never store secrets in Git** - all credentials via .env
- **Environment-based secrets:** DATABASE_URL, OPENAI_API_KEY, SMTP credentials, WhAPI tokens
- **CI/CD validation:** Placeholder values rejected (KoraSystems pattern)
- **Secret rotation:** Monthly rotation for API keys

### 1.7.3 Input Validation

- All inbound JSON validated against OpenAPI schemas
- SQL injection protection: parameterized queries only (psycopg2)
- XSS protection: output encoding for HTML rendering
- File upload validation: type and size limits

### 1.7.4 Rate Limiting

- Global: 200 requests/day per IP (Flask-Limiter default)
- Per-endpoint: Configurable limits
- n8n webhooks: Secret-based authentication bypasses generic limits

### 1.7.5 Audit Logging

- Every user action logged to `activities` table
- Include: user_id, action, target_type, target_id, details (JSONB), ip_address, user_agent
- Retention: 24 months minimum
- GDPR/Data Protection Act compliant

### 1.7.6 Webhook Security

- HMAC-SHA256 signature verification
- Timestamp validation (5-minute window)
- Secret token per integration
- Unknown source rejection

## 1.8 Compliance Architecture

### 1.8.1 Marketing Law Compliance

- **Never contact opted-out businesses** - suppression list enforcement
- **Permission checks** before every outbound message
- **Opt-out processing** for both email and WhatsApp
- **Data minimization** - only collect necessary fields
- **Purpose limitation** - clear reason for data collection

### 1.8.2 African Market Compliance

- Kenya Data Protection Act compliance
- Nigeria Nigerian Data Protection Regulation (NDPR)
- Ghana Data Protection Act, 2012
- Uganda Data Protection and Privacy Policy
- Tanzania e-Compliance Framework

### 1.8.3 Never-Fabricate Policy

- AI research results separated from verified information
- Lead scoring explanation always provided
- Product matching based on verified business requirements
- Messages reference only confirmed business data

## 1.9 Deployment Architecture

### 1.9.1 Environment Parity

- **Development:** Local Flask with SQLite fallback
- **Staging:** Separate PostgreSQL database, test APIs
- **Production:** NeonDB (PostgreSQL) with all production credentials

### 1.9.2 Scaling Considerations

- PostgreSQL connection pooling (pgbouncer recommended)
- Flask with gunicorn + nginx reverse proxy
- Static assets served from CDN (Bootstrap CDN already used)
- n8n self-hosted or cloud

### 1.9.3 Backup & Recovery

- PostgreSQL database backups daily
- Activities table archived monthly
- Configuration via .env (recreated from .env.example)
- Docker Compose for production

## 1.10 Roadmap to Production

### Phase 1: Foundation (Weeks 1-2)
- Database schema migration (add new tables, indexes, constraints)
- Authentication and authorization implementation
- Core API endpoints (integration, leads, campaigns)
- n8n workflow JSON definitions

### Phase 2: Discovery & Research (Weeks 3-4)
- Business discovery (Serper/Google Maps integration)
- AI research engine (OpenAI prompts for business analysis)
- Lead scoring configurable engine

### Phase 3: Product Matching & Messaging (Weeks 5-6)
- SwiftPOS/SalesPilot product matching logic
- AI message generation (personalized emails/WhAPI)
- Template system

### Phase 4: Approval Workflow (Weeks 7-8)
- Human approval queue
- Permission checks
- Edit/Approve/Reject functionality

### Phase 5: Pipeline & Conversion (Weeks 9-10)
- Full CRM pipeline (NEW→WON→LOST)
- Demo booking module
- Customer conversion to KoraSystems

### Phase 6: WhatsApp & Analytics (Weeks 11-12)
- WhatsApp Business API integration
- Dashboard with 17 sections
- Campaign performance analytics

### Phase 7: Testing & Deployment (Weeks 13-14)
- Full test suite (database, API, security)
- pnpm build, typecheck, lint verification
- Production deployment with monitoring

### Phase 8: n8n Automation (Weeks 15-16)
- Importable workflow JSON files
- n8n instance configuration
- End-to-end automation testing

## 1.11 Technology Stack Summary

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend** | Flask (Python) | Main application framework |
| **Database** | PostgreSQL | Relational data store |
| **ORM/Queries** | psycopg2 | Parameterized SQL |
| **AI** | OpenAI GPT-4o-mini | Research, scoring, message generation |
| **Search** | Serper.dev, Google Maps | Lead discovery |
| **Auth** | Flask-Bcrypt, JWT | Password hashing & service auth |
| **Rate Limiting** | Flask-Limiter | DOS protection |
| **Dashboard** | Bootstrap 5 + HTML | Embedded frontend |
| **n8n** | Workflow automation | External integrations |
| **Deployment** | Docker/Heroku/Vercel | Hosting options |
| **Email** | SMTP (SendGrid/SES) | Outbound email |
| **WhatsApp** | WhatsApp Business API | Outbound messaging |

---

1. AI discovers lead
2. AI researches business
3. AI scores lead
4. AI recommends product
5. AI generates personalized message
6. **Message enters approval queue** ⭐ *CRITICAL*
7. Administrator reviews prospect and draft
8. Administrator can: edit, approve, reject, archive
9. **Approved messages sent only after all permission checks pass**
10. Audit trail recorded for every action