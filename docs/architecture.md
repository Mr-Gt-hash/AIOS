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

### 1. Backend Core (`backend/app`)
- **FastAPI**: Async, high-performance web framework providing open standard REST APIs and OpenAPI documentation (`/docs`).
- **Security & RBAC**: JWT Bearer token authentication with Role-Based Access Control (`admin`, `ceo`, `manager`, `employee`, `auditor`).
- **Audit & Logging**: Structured JSON logger capturing timestamps, employee IDs, task IDs, and calculated KPIs for total governance.

### 2. OmniRouter LLM Engine (`backend/app/llm`)
- **Pluggable Interface**: Abstract `BaseLLMProvider` interface permitting seamless integration of any AI vendor.
- **OmniRouter Primary Router**: Direct API integration with OmniRouter API endpoint.
- **Resilient Fallback Engine**: Automatic priority cascade (`omni_router` -> `openai` -> `mock`).

### 3. AI Employee Engine (`backend/app/employees`)
- **BaseEmployee Contract**: Standardized object framework requiring:
  1. `purpose` & `responsibilities`
  2. Prompt versioning (`prompts/*.txt`)
  3. `execute_task()` pipeline
  4. `calculate_kpis()` evaluation logic
- **CEO AI (Employee #01)**: Strategic decision maker, daily briefing synthesizer, task delegator, and risk evaluator.

---

## Security Guidelines
1. **Secret Encryption**: All keys stored in environment variables (`config/.env`) and loaded via Pydantic `Settings`.
2. **Least Privilege**: Endpoints guarded by `RoleChecker` dependencies.
3. **High-Impact Human Confirmation**: Tasks flagged as `HIGH` or `CRITICAL` risk pause in `PENDING_APPROVAL` status prior to execution.
