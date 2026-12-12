# AIOS - Artificial Intelligence Operating System

**AIOS** is a next-generation platform designed to automate end-to-end business operations using specialized AI employees coordinated through **n8n workflows**, a **FastAPI backend core**, **Supabase database/vector storage**, and an LLM routing engine (**OmniRouter**).

---

## Repository Structure

```
AIOS/
├── docs/               # System architecture and AI employee blueprints
│   └── employees/      # Employee specifications (CEO AI, Manager AI, etc.)
├── backend/            # FastAPI backend core engine
│   └── app/
│       ├── core/       # Security (JWT, RBAC), Config (Pydantic), Logging
│       ├── llm/        # OmniRouter pluggable interface & fallback providers
│       ├── employees/  # BaseEmployee abstract engine & CEO AI module
│       └── api/        # REST API endpoints & routes
├── frontend/           # Next.js / React / Tailwind CSS user interface
├── prompts/            # Versioned prompt templates for AI Employees
├── workflows/          # Exported n8n workflow JSON blueprints
├── integrations/       # External service connectors (GitHub, Gmail, Notion, etc.)
├── memory/             # Vector store schemas and session memory
├── config/             # Environment templates and settings (.env.example)
├── scripts/            # Database migrations and operational utilities
├── tests/              # Pytest test suite for LLM router, security, and employees
├── deployment/         # Docker Compose and AWS deployment manifests
└── assets/             # Diagrams, design tokens, and static media
```

---

## AI Employees Suite (12 Modules)

| # | Employee | Status | Description |
|---|---|---|---|
| 1 | **CEO AI** | ✅ Implemented (Phase 1) | Strategic orchestrator, executive briefing synthesis & risk management |
| 2 | **Manager AI** | ⏳ Phase 3 | Workflow velocity management & task tracking |
| 3 | **Research AI** | ⏳ Phase 3 | Deep web & market research synthesis |
| 4 | **YouTube AI** | ⏳ Phase 3 | Content strategy & channel analytics |
| 5 | **Script AI** | ⏳ Phase 3 | Video script writing & storyline planning |
| 6 | **Thumbnail AI** | ⏳ Phase 3 | Thumbnail design prompts & visual strategy |
| 7 | **SEO AI** | ⏳ Phase 3 | Keyword optimization & search metadata |
| 8 | **Marketing AI** | ⏳ Phase 3 | Campaign creation & social media outreach |
| 9 | **Finance AI** | ⏳ Phase 3 | Revenue tracking & operational cost optimization |
| 10 | **Sales AI** | ⏳ Phase 3 | Lead qualification & automated pipeline management |
| 11 | **HR AI** | ⏳ Phase 3 | AI Employee onboarding & workflow performance reviews |
| 12 | **Customer Support AI** | ⏳ Phase 3 | Ticket triage & client resolution |

---

## Local Setup & Quick Start Guide

### Prerequisites
- Python 3.10+
- Node.js 18+ (for Next.js frontend)
- Git

### 1. Environment Configuration
Copy the configuration template to `.env`:
```bash
cp config/.env.example config/.env
```

### 2. Backend Installation
From the repository root, install the backend dependencies:
```bash
python -m pip install -r backend/requirements.txt
```

### 3. Running FastAPI Backend Server
From the repository root, start the v2 API used by the frontend:
```bash
python -m uvicorn services.api.main:app --reload --port 8000
```
Access interactive OpenAPI documentation at `http://localhost:8000/docs` or verify the API is running at `http://localhost:8000/api/v2/health`.

---

## Running Unit Tests

Run the complete Pytest suite:
```bash
pytest tests/ -v
```

---

## Deployment & Containerization

### Running with Docker Compose
```bash
docker-compose -f deployment/docker-compose.yml up -d
docker-compose -f deployment/docker-compose.yml up -d --build
```
