# AIOS (Artificial Intelligence Operating System) - System Architecture Blueprint

## Executive Overview
**AIOS** is a modular, enterprise-ready platform designed to automate end-to-end business operations using independent, specialized AI employees coordinated through **n8n workflows**, a **FastAPI core backend**, and an LLM routing layer (**OmniRouter**).

---

## High-Level Architecture Diagram

```
+-----------------------------------------------------------------------------------+
|                                  USER / CLIENT LAYER                              |
|                       Next.js Web Dashboard & WebRTC Voice Assistant              |
+----------------------------------------+------------------------------------------+
                                         |
                                         v  REST / WebSockets (JWT Auth + RBAC)
+----------------------------------------+------------------------------------------+
|                                FASTAPI BACKEND CORE                               |
|  +---------------------+   +-----------------------+   +-----------------------+  |
|  | Security & Auth     |   | Base Employee Framework|   | Audit & KPI Logger    |  |
|  | (JWT + Role RBAC)   |   | (BaseEmployee Engine) |   | (Structured JSON Logs)|  |
|  +---------------------+   +-----------+-----------+   +-----------------------+  |
+----------------------------------------|------------------------------------------+
                                         |
                       +-----------------+-----------------+
                       |                                   |
                       v                                   v
+---------------------------------------+ +-----------------------------------------+
|        OMNIROUTER LLM ENGINE          | |         n8n WORKFLOW ORCHESTRATION      |
|  +---------------------------------+  | |  +-----------------------------------+  |
|  | OmniRouter (Primary Router)     |  | |  | Daily Briefings, Gmail, Notion,   |  |
|  | OpenAI / Anthropic (Fallbacks)  |  | |  | GitHub, Google Drive, Sheets      |  |
|  +---------------------------------+  | |  +-----------------------------------+  |
+-------------------+-------------------+ +--------------------+--------------------+
                    |                                          |
                    +--------------------+---------------------+
                                         |
                                         v
+----------------------------------------+------------------------------------------+
|                               PERSISTENCE & STORAGE LAYER                         |
|                      Supabase (PostgreSQL + pgvector Memory Engine)               |
+-----------------------------------------------------------------------------------+
```

---

## Core Components

### 1. Unified API Gateway (`services/api`)
- **FastAPI**: Async, high-performance web framework providing open standard REST APIs and OpenAPI documentation (`/docs`) for all modular services and agents.

### 2. AI Gateway Service (`services/ai_gateway`)
- **Pluggable Interface**: Abstract `BaseProvider` interface permitting seamless integration of any AI vendor.
- **OmniRouter Primary Router**: Direct API integration with OmniRouter API endpoint.
- **Resilient Fallback Engine**: Automatic priority cascade (`omni_router` -> `openai` -> `mock`) with exponential backoff and timeouts.
- **APIs**: Exposes `/chat`, `/completion`, `/models`, `/usage`, `/health`.

### 3. Manager AI Service (`services/manager`)
- **Task Parser**: Parses raw query input into structured TaskInput objects.
- **Intent Classifier**: Categorizes tasks by department/agent (e.g. SEO, Script, Support).
- **Orchestrator / Dispatcher**: Dispatches tasks to designated agents and schedules workflows.

### 4. Memory Service (`services/memory`)
- **Storage Layer**: SQLite-based engine for storing session, user, project, and workflow memory.
- **Semantic/Keyword Search**: Allows employees to query historical contexts.
- **APIs**: Exposes CRUD endpoints and search APIs.

### 5. Authentication Service (`services/auth`)
- **Identity Manager**: Handles user registration and password hashing.
- **JWT & RBAC**: Issues security tokens and validates roles (`admin`, `ceo`, `manager`, etc.).
- **API Keys**: Exposes secure key generation and validation for programmatic access (e.g. n8n).

### 6. AI Employee Engine (`agents/`)
- **BaseAgent Contract**: Standardized object framework requiring departments, KPIs, and execution pipelines.
- **CEO AI (Employee #01)**: Strategic decision maker, daily briefing synthesizer, and risk evaluator.
- **12 Employees Registry**: Complete roster definition file (`roster.py`).

---

## Security Guidelines
1. **Secret Encryption**: All keys stored in environment variables (`.env`) and loaded via Pydantic `Settings`.
2. **Least Privilege**: Endpoints guarded by `RoleChecker` dependencies and JWT security.
3. **High-Impact Human Confirmation**: Tasks flagged as `HIGH` or `CRITICAL` risk pause in `PENDING_APPROVAL` status prior to execution.

