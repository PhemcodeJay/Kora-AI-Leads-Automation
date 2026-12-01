# Kora Systems AI-Powered Sales Platform

## Core Workflow

The platform automates sales activities with this flow:
**BUSINESS DISCOVERY → AI RESEARCH → LEAD SCORING → PRODUCT MATCHING → MESSAGE GENERATION → HUMAN APPROVAL → PERMISSION CHECK → OUTREACH → REPLY MANAGEMENT → FOLLOW-UP → CUSTOMER CONVERSION**
## 21. Final Expectation

The finished application should function as an AI-powered sales operations platform for Kora Systems.

Its core workflow should be:
**BUSINESS DISCOVERY → AI RESEARCH → LEAD SCORING → PRODUCT MATCHING → MESSAGE GENERATION → HUMAN APPROVAL → PERMISSION CHECK → OUTREACH → REPLY MANAGEMENT → FOLLOW-UP → CUSTOMER CONVERSION**

Start by creating the complete project, implementing the MySQL database, backend APIs, and embedded HTML dashboard.

Then verify the application for syntax errors, missing dependencies, security issues, and incomplete routes.

Do not stop at a visual prototype. Build a functional MVP with clearly identified integration requirements.
## Development Rules

- Build functional features, not static mockups
- Do not use fake lead data in production
- Do not invent AI research results
- Do not fabricate dashboard statistics
- Handle missing integrations gracefully
- Use reusable functions and clear architecture
- Keep frontend and backend integrated in the main Python file
- Use parameterized MySQL queries
- Validate every API request
- Log errors without exposing secrets
- Include useful comments
- Ensure the application can run locally

If a feature requires an external API credential, implement the integration and provide a clear setup instruction rather than pretending it is already connected.
## Deliverables

1. kora_ai_sales.py — complete Python application with embedded frontend
2. requirements.txt — Python dependencies
3. .env.example — environment configuration
4. README.md — installation and setup instructions
5. SQL initialization logic
6. Example n8n workflow documentation
7. API endpoint documentation
## Application Configuration

Create a `.env.example` containing:
- FLASK_SECRET_KEY=
- DATABASE_URL=postgresql://neondb_owner:npg_IuEml89jvicG@ep-snowy-darkness-bd09kjkq-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require
- POSTGRES_HOST=ep-snowy-darkness-bd09kjkq-pooler.c-8.us-east-2.aws.neon.tech
- POSTGRES_PORT=5432
- POSTGRES_DATABASE=neondb
- POSTGRES_USER=neondb_owner
- POSTGRES_PASSWORD=
- OPENAI_API_KEY=
- OPENAI_MODEL=
- SMTP_HOST=
- SMTP_PORT=
- SMTP_USERNAME=
- SMTP_PASSWORD=
- SMTP_FROM_EMAIL=
- WHATSAPP_API_URL=
- WHATSAPP_API_TOKEN=
- N8N_WEBHOOK_URL=
- N8N_WEBHOOK_SECRET=
- APP_BASE_URL=http://localhost:5000
## Analytics

Track:
- Leads discovered
- Leads qualified
- Messages approved
- Messages sent
- Replies received
- Interested prospects
- Demo requests
- Conversions

Show:
- Campaign performance
- Product performance
- Country performance
- Lead source performance
- Monthly trends

Do not claim that an email was delivered or read unless the provider supplies that event.
## Security

Implement:
- Admin authentication
- Secure password hashing (bcrypt)
- Session protection
- CSRF protection
- Input validation
- SQL injection prevention (parameterized queries)
- Environment-based secrets (no hardcoded credentials)
- API authentication
- Webhook authentication
- Rate limiting
- Audit logs
- Error handling

Do not expose API keys or database credentials in the frontend.
## n8n Automation

Create webhook endpoints that n8n can call:
- POST /api/leads/import
- POST /api/leads/research
- POST /api/leads/score
- POST /api/messages/generate
- POST /api/messages/approve
- POST /api/webhooks/email
- POST /api/webhooks/whatsapp
- POST /api/webhooks/n8n
- GET /api/dashboard/stats
- POST /api/followups/create

Secure webhook endpoints using secret tokens or suitable authentication.

Example n8n workflows:
- Workflow 1: Lead discovery → Research → Scoring
- Workflow 2: Research → Personalized message generation
- Workflow 3: Message approval → Permission check → Email sending
- Workflow 4: Incoming reply → AI classification → Admin notification
- Workflow 5: Follow-up eligibility → Approval → Sending
## Campaign Management

Allow administrators to:
- Create campaigns
- Select SwiftPOS or SalesPilot
- Choose target countries
- Select business categories
- Set lead scoring thresholds
- Review matching leads
- Generate personalized drafts
- Approve eligible messages
- Monitor campaign performance
## Admin Dashboard

Modern, professional, responsive dashboard with:
- Modern SaaS dashboard design
- Clean white and dark navy surfaces
- Professional blue accents
- Sidebar navigation
- Cards and charts
- Responsive desktop and mobile layouts

Dashboard metrics:
- Total leads
- Qualified leads
- High-priority leads
- Pending approvals
- Approved messages
- Messages sent
- Incoming replies
- Interested prospects
- Demo requests
- Converted customers

Dashboard sections:
1. Overview
2. Discover Leads
3. All Leads
4. AI Research
5. Campaigns
6. Approval Queue
7. Email Inbox
8. WhatsApp Inbox
9. Follow-ups
10. Products
11. Analytics
12. Integrations
13. Settings

Use real database values. Do not display fabricated metrics.
## PostgreSQL Database

Automatically initialize the following tables if they do not exist:
- users
- products
- leads
- lead_research
- campaigns
- campaign_leads
- messages
- conversations
- approvals
- suppressions
- followups
- activities
- integrations
- settings

Use:
- Primary keys (SERIAL/IDENTITY)
- Foreign keys
- Appropriate indexes
- Created and updated timestamps
- Parameterized SQL queries (via psycopg2)
- Secure password hashing (bcrypt)

Use environment variables for database credentials (DATABASE_URL, POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DATABASE, POSTGRES_USER, POSTGRES_PASSWORD).
Do not hardcode passwords or API keys.
## Follow-Up Management

Create a follow-up system with:
- Follow-up scheduling
- Follow-up reminders
- Conversation status
- Follow-up history
- Lead priority
- Next action

Only schedule and send follow-ups when the contact's permissions, channel rules, and applicable marketing requirements allow it.
Never continue contacting someone after an opt-out.
## Incoming Reply Management

Create an inbox for incoming email and WhatsApp messages.
Use AI to classify replies as:
- Interested
- Wants more information
- Requests a demo
- Requests pricing
- Not interested
- Unsubscribe / opt-out
- Other

Generate suggested responses for administrators.
Automatically suppress a contact when a clear opt-out is received.
Do not send AI-generated replies without appropriate approval and channel permission.
## WhatsApp Integration

Prepare integration with an approved WhatsApp Business API provider.

Support:
- Message templates
- Approved outbound messaging
- Incoming replies
- Delivery status webhooks
- Conversation history
- Opt-out handling

Do not automate personal WhatsApp accounts or bypass WhatsApp Business policies.
If API credentials are missing, display a configuration notice and disable sending.
## Email Automation

Integrate SMTP with environment variables for:
- SMTP host, port, username, password
- Sender email, sender display name

Before sending:
- Confirm recipient and channel are eligible
- Check consent or lawful-basis requirements
- Check suppression list
- Check approval is recorded
- Ensure message contains required identification and opt-out information

Log every outgoing message. Do not send to suppressed or ineligible contacts.
## Human Approval System

This is a critical requirement. DO NOT automatically send initial marketing messages.

Create an approval workflow:
1. AI discovers a lead
2. AI researches the business
3. AI scores the lead
4. AI recommends a product
5. AI generates a personalized message
6. Message enters the approval queue
7. Administrator reviews the prospect and draft
8. Administrator can edit, approve, reject, or archive
9. Approved messages are sent only after all permission and compliance checks pass

Provide a dashboard for reviewing pending messages.
## AI Message Generation

Generate personalized sales messages for each qualified prospect.
Support:
- Professional email
- Short email
- WhatsApp Business message
- Follow-up email
- Product introduction
- Demo invitation
- Meeting request

Messages should:
- Be professional and natural
- Reference verified business information
- Explain the relevant product benefits
- Avoid exaggerated claims
- Avoid spam-like language
- Include a clear call to action
- Avoid pretending that the sender knows the prospect personally

Generate different messages for SwiftPOS and SalesPilot.
## AI Lead Research

For every prospect, generate a research report containing:
- Business name
- Business category
- Country and city
- Website
- Available contact information
- Business description
- Verified operational observations
- Possible business challenges
- Recommended product
- Reasons for recommending the product
- Relevant evidence and source links
- Research confidence
- Suggested sales approach

Never fabricate customer testimonials, product features, integrations, pricing, or business facts.
## AI Lead Scoring

Score leads using:
- Business category relevance
- Business size
- Number of locations, where verified
- Evidence of inventory or sales complexity
- Product relevance
- Quality of available public business information

Score prospects from 0 to 100.
Classify them:
- 80–100: High priority
- 50–79: Medium priority
- 0–49: Low priority

Explain every score so administrators can understand the reasoning.
## AI Lead Discovery

Administrators can enter searches such as: "Find supermarkets in Nairobi that may need inventory management software."

The AI should:
1. Identify relevant business categories
2. Research businesses using configured, authorized sources
3. Extract available business information
4. Identify possible operational challenges
5. Recommend SwiftPOS or SalesPilot
6. Explain why the product may be relevant
7. Record the source of each piece of information
8. Assign a confidence score
9. Save qualified prospects into MySQL

If no authorized search provider is configured, show a clear configuration warning instead of generating fake leads. Qualified leads are saved to the PostgreSQL database.
## Target Market

Start with African businesses, especially:
- Kenya
- Nigeria
- Ghana
- Uganda
- Tanzania
- South Africa

Allow expansion into additional countries.
Support:
- Country
- City
- Business category
- Business size
- Website
- Public business email
- Public business phone
- Source URL

Use legitimate, publicly available business information and approved data providers.
Do not bypass access restrictions, scrape private information, or assume that publicly visible contact details automatically grant permission to send marketing messages.