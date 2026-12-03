# Kora AI Sales Engine - Implementation Plan

Implementation phases for the Kora AI Sales Engine transformation.

## PHASE 1 — Audit and Architecture

**Status:** Complete
- Repository audit completed
- Architecture documented
- Documentation files created

**Deliverables:**
- `docs/SALES_ENGINE_AUDIT.md` - Audit findings
- `docs/SALES_ENGINE_ARCHITECTURE.md` - Architecture blueprint
- `docs/SALES_ENGINE_IMPLEMENTATION_PLAN.md` - This plan

## PHASE 2 — Database and CRM Foundation

**Duration:** Weeks 1-2

**Tasks:**
1. Database migration - add new tables and enhance existing ones
2. Core API endpoints - integration, leads, campaigns
3. Authentication and authorization - service JWT, role-based access
4. Audit logging enhancement - track all actions

**Deliverables:**
- PostgreSQL migration scripts
- API endpoint implementations
- Authentication middleware
- Audit trail implementation

**Success Criteria:**
- All new tables created with proper constraints
- API endpoints functional with auth
- Audit logging working for all actions

## PHASE 3 — Business Discovery and Research

**Duration:** Weeks 3-4

**Tasks:**
1. Business Discovery Engine - Serper web search, Google Maps, country/city filtering for African markets (Kenya, Uganda, Tanzania, Rwanda, Nigeria, Ghana), business categories (retail, supermarket, pharmacy, restaurant, wholesaler, hardware, distributor), location-based discovery, manual lead import, CSV import, duplicate detection (name + source_url + email), lead source tracking with timestamps
2. AI Business Research - OpenAI GPT prompts for business analysis, research report generation per lead including business type, location, size, branches, website, activities, operational challenges, POS requirements, inventory needs, analytics requirements, evidence-based findings with source URLs, separation of verified information from AI hypotheses, research confidence score
3. Source Validation - never invent contact information, respect provider terms (Serper/Google Maps APIs), privacy requirements, marketing laws compliance (Kenya Data Protection Act, Nigeria NDPR, Ghana Data Protection Act, Uganda Data Protection Policy, Tanzania e-Compliance Framework)

**Deliverables:**
- Enhanced lead discovery API endpoints
- AI research generation function
- Duplicate detection logic
- Source URL tracking

**Success Criteria:**
- Leads can be discovered by category and location
- AI research reports generated for new leads
- Duplicate leads prevented
- Source URLs recorded for all information

## PHASE 4 — AI Qualification and Product Matching

**Duration:** Weeks 5-6

**Tasks:**
1. Configurable Lead Scoring Engine - Score evaluation 0-100, configurable criteria weights (business category fit 20%, product fit 20%, business size 15%, number of locations 10%, operational complexity 10%, evidence quality 15%, contactability 10%, engagement default 0%), priority level classification (80-100: High, 50-79: Medium, 0-49: Low), explainable scoring with reasoning for every score, supporting evidence display, recommended next action generation, score configuration UI for administrators
2. Product Matching Engine - SwiftPOS targeting criteria (point-of-sale operations, sales recording, inventory management, stock adjustments, M-Pesa payment support, business sales visibility), SalesPilot targeting criteria (sales analytics, inventory intelligence, demand forecasting, business performance insights), Both products when justified by business requirements, NEOBANK exclusion from active commercial campaigns until legally and operationally ready, product recommendation with supporting evidence

**Deliverables:**
- Scoring engine function/module with configurable weights
- Product matching logic with evidence
- Configurable score thresholds
- Explanation generation for administrators

**Success Criteria:**
- Leads scored from 0-100 with full explanation
- Priority levels assigned correctly (High/Medium/Low)
- Product recommendations (SwiftPOS/SalesPilot/Both) with justification
- NEOBANK excluded from active commercial campaigns
- Scoring weights configurable by administrators

## PHASE 5 — Email Integration and Approval Workflow

**Duration:** Weeks 7-8

**Tasks:**
1. SMTP Integration - SMTP connection management, Gmail-compatible SMTP configuration (host, port 587), environment variables (SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM_EMAIL=sales@korasystems.com, SMTP_FROM_NAME=Kora Systems), message templates (professional email, short email, WhatsApp message, follow-up email, demo invitation, product introduction, meeting request), personalized drafts using verified business data, sending logs with provider message IDs, response status tracking, bounce handling, unsubscribe handling
2. Human Approval Queue - Draft preview for administrator review, recipient verification (suppression check, consent, lawful basis), product verification (SwiftPOS/SalesPilot appropriateness), permission checks before sending, Approve/Reject/Edit actions, audit trail for every approval action (who, what, when), dashboard for pending messages
3. Message Generation - AI-generated personalized emails, product-specific proposals, business-specific value propositions, demo invitations, follow-up drafts, sales objection responses, meeting preparation briefs

**Deliverables:**
- SMTP sending functionality with env config
- Approval queue dashboard
- Message template system
- Human approval workflow

**Success Criteria:**
- Emails can be sent via SMTP with proper configuration
- Messages enter approval queue before sending (critical - no auto-send)
- Administrator can approve/reject/edit messages
- Audit trail recorded for all approval actions
- No message sent without human approval for initial campaigns

## PHASE 6 — Sales Pipeline and Follow-ups

**Duration:** Weeks 9-10

**Tasks:**
1. Full CRM Pipeline - All pipeline stages: NEW → RESEARCHED → QUALIFIED → APPROVED → CONTACTED → ENGAGED → INTERESTED → DEMO_SCHEDULED → DEMO_COMPLETED → PROPOSAL_SENT → NEGOTIATION → WON → LOST → DISQUALIFIED → OPTED_OUT, lead assignment (to sales users with reassign capability), pipeline movement tracking with audit, notes per lead/stage, tasks associated with leads with due dates, conversation history chronologically, next action tracking, follow-up dates, lost reasons recording (categorized), conversion history tracking
2. Follow-Up Management - Follow-up scheduling with auto-eligibility checks (suppression, consent, opt-out), follow-up reminders (visual/notification), conversation status tracking (in-progress/completed/archived), follow-up history (who, when, outcome), lead priority tracking (high/medium/low), next action determination based on stage and engagement, opt-out prevention (automatically suppress and never contact after opt-out)

**Deliverables:**
- Pipeline stage management API
- Follow-up scheduling system
- Task management integration

**Success Criteria:**
- All pipeline stages available and functional (15 stages)
- Leads can move through pipeline stages with proper validation
- Follow-ups can be scheduled with reminder notifications
- Lost reasons recorded for every disqualification
- Opt-out contacts automatically suppressed and excluded from future sends

## PHASE 7 — Demo Booking and Proposal Management

**Duration:** Weeks 11-12

**Tasks:**
1. Demo Scheduling Module - Administrator-configured demonstration slots (time slots, products, sales reps), demo scheduling interface, attendance recording (yes/no, notes), customer requirements recording (business needs, pain points), objections recording (price, features, timing), proposal generation trigger when demo completed, proposal status tracking (draft → sent → accepted → rejected), actual conversion marking when prospect becomes paying customer
2. Proposal Management - Proposal generation templates (SwiftPOS, SalesPilot, combined), product-specific proposals with relevant features, customer-specific customization from research, proposal status tracking through lifecycle, conversion tracking from prospect to paying customer

**Deliverables:**
- Demo booking API endpoints
- Proposal generation system
- Status tracking

**Success Criteria:**
- Demos can be scheduled with time slots and product association
- Proposals generated for prospects with product-specific content
- Proposal status tracked through draft → sent → accepted/rejected
- Conversion from demo to customer tracked and recorded
- Actual paying customers connected to KoraSystems via authenticated API

## PHASE 8 — KoraSystems Customer Integration

**Duration:** Weeks 13-14

**Tasks:**
1. Authenticated API Integration - Service authentication for all integration endpoints (JWT tokens), scoped authorization per endpoint (lead write/read rights), request validation on inbound payloads (JSON schema validation), rate limiting per integration client (per-service rate limits), webhook signature verification (HMAC-SHA256), idempotency keys for safe retry without duplicate side effects
2. Customer Conversion Workflow - POST /api/integration/prospects/convert endpoint, check for existing customer by email/phone in KoraSystems before creation, map Kora AI leads data to KoraSystems customer records (name, email, phone, website, country, city, industry, lead_score), create subscription records (SwiftPOS or SalesPilot based on product_interest), suppress lead after successful conversion to prevent re-marketing, audit trail of conversion event (who, when, from which lead, product chosen)
3. Onboarding Handoff - Structured onboarding process for new customers, connect confirmed customers to KoraSystems through authenticated APIs, prevent duplicate customer creation (check by email/phone never create), never automatically mark a prospect as a paying customer based on message engagement only (requires explicit conversion action)

**Deliverables:**
- Customer conversion API endpoint
- Data mapping between Kora AI and KoraSystems
- Suppression logic post-conversion
- Onboarding handoff procedure

**Success Criteria:**
- Prospects can be converted to KoraSystems customers via API
- No duplicate customer creation (check by email/phone first)
- Conversion audit trail maintained (who, when, lead ID, product)
- Suppression active after conversion (opt-out respect)
- Customer onboarding handoff completed

## PHASE 9 — WhatsApp and n8n Integration

**Duration:** Weeks 15-16

**Tasks:**
1. WhatsApp Integration - Approved message templates only (WhatsApp Business API policy compliance), inbound message handling and conversation history, outbound message sending with template approval, conversation history storage per lead, webhook verification (token-based secret validation), opt-out processing (STOP message handling, automatic suppression), delivery status where available from provider
2. n8n Workflow JSONs - Importable workflow JSON files for 9 documented workflows:
   - WF1: Business discovery → Deduplication → Research
   - WF2: Research → Qualification → Product matching
   - WF3: Qualified lead → Message generation → Human approval
   - WF4: Approved message → Permission verification → Email/WhAPI sending
   - WF5: Incoming reply → AI classification → Sales notification
   - WF6: Interested prospect → Demo scheduling → Follow-up
   - WF7: Demo completed → Proposal generation → Pipeline update
   - WF8: Confirmed customer → KoraSystems customer onboarding
   - WF9: Campaign performance → Revenue attribution → Dashboard analytics
3. Webhook Endpoints - POST /api/webhooks/email, POST /api/webhooks/whatsapp, POST /api/webhooks/n8n, secret-based authentication, body validation against schemas, idempotency support for retry safety

**Deliverables:**
- Importable n8n workflow JSON files
- WhatsApp webhook handlers
- n8n configuration documentation

**Success Criteria:**
- n8n workflows importable and functional (9 workflows)
- WhatsApp templates approved and sending functional
- Reply classification working (interested/wants_more/demo_request/pricing_not_interested/unsubscribe_other)
- Customer onboarding via n8n automation workflow

## PHASE 10 — Analytics, Testing and Deployment

**Duration:** Weeks 17-18

**Tasks:**
1. Dashboard Creation - 17 sections with Kora branding (Enterprise SaaS interface):
   - Executive Overview, Lead Discovery, Lead Research, Qualified Leads, CRM Pipeline, Campaign Management, AI Sales Assistant, Approval Queue, Email Inbox, WhatsApp Inbox, Demo Calendar, Proposals, Customers, Products, Analytics, Integrations, Settings
   - Real database metrics only (no fabricated data)
   - Important metrics display: total discovered businesses, verified businesses, qualified leads, high-priority leads, messages approved, messages sent, replies, interested prospects, demos booked, demos completed, proposals sent, new customers, actual subscription revenue, conversion rate, customer acquisition cost
   - Product performance, Country performance, Campaign performance, Lead source performance, Monthly revenue trends, Sales funnel conversion
   - Clear distinction between estimated pipeline value vs collected revenue
2. Testing - 
   - Database migrations test (all new tables, constraints, indexes)
   - Lead discovery test (synthetic data, category search, location filter)
   - Duplicate prevention test (same name+source_url prevented)
   - AI research test (with valid OpenAI key, verification of output)
   - Lead scoring test (configurable weights, correct priority assignment)
   - Product matching test (correct SwiftPOS/SalesPilot recommendation)
   - Message generation test (personalized, references verified data)
   - Approval workflow test (enter queue, admin approves, message sent)
   - Permission checks test (opt-out prevents send, consent check)
   - Email integration test (SMTP send, bounce handling, unsubscribe)
   - Incoming replies test (classification, suppression)
   - Opt-out processing test (suppression, no future sends)
   - Demo booking test (slot selection, scheduling)
   - Customer conversion test (API call, KoraSystems creation)
   - Kora API integration test (authenticated endpoints)
   - Dashboard calculations verification (real DB metrics match)
3. Quality Checks -
   - pnpm build verification
   - pnpm typecheck verification
   - pnpm lint verification
   - Python tests execution
   - API integration tests
   - Security checks (OWASP validation, no secrets in Git)
4. Documentation -
   - All significant changes documented in repo
   - n8n workflow documentation with setup instructions
   - API endpoint documentation with auth requirements
   - Setup instructions for external credentials (OpenAI, Serper, SMTP, WhAPI)
   - Commercial strategy documentation

**Success Criteria:**
- All dashboard sections display real database metrics
- All tests passing (database, API, security)
- pnpm build, typecheck, lint all pass
- System ready for production deployment

## Commercial Strategy

**Initial Products:** SwiftPOS and SalesPilot (two products only)

**SwiftPOS Primary Target:** Kenyan retail businesses, supermarkets and wholesalers
- Point-of-sale operations needs
- Sales recording requirements
- Inventory management
- M-Pesa payment support
- Business sales visibility

**SalesPilot Primary Target:** SMEs, distributors and businesses with sales and inventory reporting needs
- Sales analytics requirements
- Inventory intelligence
- Demand forecasting needs
- Business performance insights

**Build Separate Product Campaigns:**
- Product-specific landing pages
- Demo request forms
- Sales presentation templates
- Product comparison material (real features only)
- Proposal templates
- Customer onboarding workflows

**Use Real Product Capabilities Only:**
- Never market beta or unavailable features as fully operational
- Use verified customer testimonials only
- Do not invent pricing - read from configured commercial prices or allow administrators to configure them
- Read configured commercial prices from sales_settings table

## Testing and Acceptance Criteria

**Do Not Mark Features Complete Because Page Renders:**
- Database migrations test ✓
- Lead discovery test (synthetic data) ✓
- Duplicate prevention test ✓
- AI research test (with OpenAI key) ✓
- Lead scoring test (configurable criteria) ✓
- Product matching test ✓
- Message generation test ✓
- Approval workflow test ✓
- Permission checks test ✓
- Email integration test (SMTP send/receive) ✓
- Incoming replies test ✓
- Opt-out processing test ✓
- Demo booking test ✓
- Customer conversion test ✓
- Kora API integration test ✓
- Dashboard calculations verification ✓

**Verification Checklist:**
- pnpm build - passes
- pnpm typecheck - passes
- pnpm lint - passes
- Python tests - all pass
- API integration tests - all pass
- Security checks - no critical vulnerabilities
- Synthetic test data only in automated testing
- No feature claimed working until actually tested
- External credentials documented (not hardcoded in code)

## Success Metrics (Final Objective)

The ultimate measure of success is **not the number of leads collected**, but:

1. Number of qualified businesses that become active, paying Kora Systems customers
2. Conversion rate from discovered → qualified → demo → customer
3. Customer acquisition cost vs. lifetime value
4. Revenue generated from SwiftPOS and SalesPilot subscriptions
5. Actual subscription revenue (not estimated pipeline value)

Each feature must demonstrate contribution to this objective before being marked complete.