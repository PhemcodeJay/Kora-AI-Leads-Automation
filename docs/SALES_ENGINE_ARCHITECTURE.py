import os

filepath = 'c:\\\\Users\\\\Phemcode\\\\Desktop\\\\kora-ai-sales\\\\docs\\\\SALES_ENGINE_ARCHITECTURE.md'

os.makedirs(os.path.dirname(filepath), exist_ok=True)

lines = []

# Header
lines.append("# Kora AI Sales Engine - Architecture")
lines.append("")
lines.append("## 1. High-Level Architecture")
lines.append("")
lines.append("The Kora AI Sales Engine operates as an integrated layer between the Kora AI Leads Automation (Python/Flask) and the KoraSystems platform (Next.js/Turborepo). The architecture follows these principles:")
lines.append("")
lines.append("### 1.1 Component Diagram")
lines.append("")
lines.append("```")
lines.append("+----------------------+         authenticated API         +---------------------+")
lines.append("|  Kora AI Sales Engine |  <--------------------------->  |  KoraSystems Platform |")
lines.append("|  (Flask + PostgreSQL) |  Integration API Endpoints  |  (Next.js + Prisma)  |")
lines.append("+----------------------+                                  +---------------------+")
lines.append("       ^                                                   ^")
lines.append("       |                                                   |")
lines.append("       |   n8n Workflows                                   |   Customer Records |")
lines.append("       |   (external automation)                           |   (subscriptions,   |")
lines.append("       +---------------------------------------------------|    billing, accounts)|")
lines.append("                                                            +---------------------+")
lines.append("")
lines.append("+----------------------+         +----------------------+")
lines.append("|  External Services   |         |  AI Provider (OpenAI)|")
lines.append("|  (Serper, Google Maps)|         |  (gpt-4o-mini, embeddings)|")
lines.append("+----------------------+         +----------------------+")
lines.append("")
lines.append("+----------------------+")
lines.append("|  n8n Automation      |")
lines.append("|  (workflow JSONs)    |")
lines.append("+----------------------+")
lines.append("```")
lines.append("")
lines.append("### 1.2 Data Flow")
lines.append("")
lines.append("1. **Business Discovery** → Serper/Google Maps search → Leads imported to PostgreSQL")
lines.append("2. **AI Research** → OpenAI GPT generates business research report → stored in `lead_research`")
lines.append("3. **Lead Scoring** → Configurable engine evaluates leads → stored in `lead_scores`")
lines.append("4. **Product Matching** → SwiftPOS/SalesPilot/Neobank recommendation → stored in lead record")
lines.append("5. **AI Message Generation** → Personalized emails/WhatsApp messages → stored in `messages`")
lines.append("6. **Human Approval** → Administrator reviews → approved messages sent via SMTP/WhAPI")
lines.append("7. **Pipeline Movement** → Lead progresses through stages → auditable activity log")
lines.append("8. **Demo Booking** → Scheduling → conversion to customer → KoraSystems API onboarding")
lines.append("9. **Conversion** → Customer created in KoraSystems via authenticated API → lead suppressed")
lines.append("")

with open(filepath, 'w') as f:
    f.write('\n'.join(lines))

print("Part 1 written")