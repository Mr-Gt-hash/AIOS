# Changelog

All notable changes to AIOS will be documented in this file.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [2.6.0-beta] - 2026-08-03 — Sprint 7 Beta Release

### Added
- **OAuth Mock Authentication Extensions**:
  - Registered `/api/v2/auth/oauth/google` and `/api/v2/auth/oauth/github` mock login helper callback routes.
  - Added password recovery recovery reset-password mapping flow `/api/v2/auth/forgot-password` and email verification checkpoints.
- **SaaS Workspaces & Membership Control**:
  - `SaaSService`: Created workspace management and role-based memberships (Owner, Admin, Member) in saas_service.py.
  - Exposes join, create, list, and teammate invite-token operations.
- **Mock Billing checkout & Transactions logs**:
  - Integrated mock Stripe & Razorpay checkout redirects sessions generating URL triggers.
  - Logs user transaction invoices records and implements events webhook listeners completions.
- **Admin panel metrics consolidation**:
  - Console route statistics aggregating user counts, conversion rates, and revenue USD metrics.
- **SaaS Dashboard UI**:
  - `SaaSDashboard`: Translucent, cyber HUD theme card layout listing workspaces, invoices receipts, profiles API keys, and admin tables.
- **Comprehensive tests coverage**:
  - `tests/test_v2_sprint7.py` checking all workspace member invites, subscriptions upgrades, and admin query metrics (all 82/82 tests pass).

---

## [2.5.0-beta] - 2026-07-30 — Sprint 6 Beta Release

### Added
- **Jarvis Chained Command Engine**:
  - `JarvisCommandEngine`: Compound query sentence splitter extracting and executing chained action task flows sequentially via `manager_service.dispatch_task`.
  - Exposes sequential task aggregator endpoint `POST /api/v2/jarvis/execute`.
- **Notification Center Integration**:
  - `NotificationCenter`: Dynamic alerts dispatcher syncing status messages to Discord channel webhooks, Telegram chats, and Gmail recipients.
- **Mobile Companion & PWA**:
  - `manifest.json`: progressive web app parameters enabling install-standalone control dashboard panels.
  - `MobileCompanion`: Mobile shortcut widget triggers (Daily Briefing, health diagnostics, S3 backup syncs).
  - `VoiceSettings`: Settings controller managing pitch adjustments, speech rate speeds, and synthesizer voice selections.
- **Startup Automation**:
  - `startup` endpoint mapping morning startup routine logs reports.
- **New Test Suite**: Evaluated `tests/test_v2_sprint6.py` (77/77 total tests passing).

---

## [2.4.0-beta] - 2026-07-30 — Sprint 5 Beta Release

### Added
- **Security Foundation**:
  - `RateLimiter`: Sliding window token bucket request tracker protecting public endpoints from high-throughput spam.
  - `pentest_checklist.md`: Hardening parameters detailing JWT token encryption, SSL reverse proxy setup, input sanitization rules, and role constraints.
- **In-Memory Caching (API Optimization)**:
  - `InMemoryCache`: Thread-safe caching layer supporting key mappings, hits/misses logging, and automatic expiration TTL.
  - Caches identical `LLMRequest` prompts inside `AIGateway` router reducing duplicate run latencies to 0ms.
- **Background Task Scheduler (Intelligent Scheduling)**:
  - `BackgroundScheduler`: Asynchronous job runner checking queue states, supporting cron intervals and scheduled delayed tasks.
  - Scheduler endpoints `POST /api/v2/system/scheduler/job` and `GET /api/v2/system/scheduler/jobs` exposed.
- **Backup Disaster Recovery**:
  - `restore_backup.sh`: Shell script supporting SQLite restoration overlays.
- **New Test Suite**: Evaluated `tests/test_v2_sprint5.py` (74/74 total tests passing).

---

## [2.3.0-beta] - 2026-07-30 — Sprint 4 Beta Release

### Added
- **GitHub & CI/CD Pipeline**: Configured `.github/workflows/ci.yml` automation runner conducting python syntax compile checks, running pytest executions, and dry-building docker images.
- **External Integration Clients**:
  - `GoogleWorkspaceClient`: OAuth endpoints sending emails (Gmail), inserting calendar events, uploading to Drive, and updating spreadsheets cell values.
  - `GitHubClient`: provisioner triggering repository issue creations, PR submissions, and metadata reports.
  - `NotionClient`: page document markup syncer and DB logger.
  - `YouTubeSocialClient`: video publishing uploads, metadata updates, and LinkedIn / X tweet publishers.
  - `AWSInfrastructureClient`: database S3 uploaders, secret mappers, and CloudWatch audit trackers.
  - *Note: All integrations default to simulated local execution logs if credentials are absent.*
- **DevOps Staging Configs**: Nginx reverse proxy configuration (`nginx.conf`), multi-container production Compose stack (`docker-compose.prod.yml`), and database automated compress-upload script (`backup_restore.sh`).
- **Integrations REST APIs**: Exposes endpoints `/google/email`, `/github/issue`, `/notion/sync`, and `/aws/backup` under API gateway namespace.
- **New Test Suite**: Evaluated `tests/test_v2_integrations.py` (71/71 total tests passing).

---

## [2.2.0-beta] - 2026-07-30 — Sprint 3 Beta Release

### Added
- **Dashboard Foundation**: Navigation tabs (CEO Overview, Employees management, n8n Workflows) client-side routing and Light/Dark CSS theme toggle support.
- **CEO Dashboard**: Visual cards showing system operational health status, active vs idle agents count, total execute calls count, average latency calculation, estimated token/USD costs tracking, registered LLM active providers, and audit log streams feeds.
- **AI Employee Management**: Dynamic roster list, agent active/pause toggling status mapping, and manual query task executor form.
- **Workflow Blueprints Manager**: Interactive list of 15 blueprints, manual triggers execution triggers, logs lists, and run retry controls.
- **Vocal Assistant Upgrade**: WebSpeech SpeechRecognition capture routing via `/api/v2/manager/parse` and `/api/v2/manager/dispatch` endpoints, SpeechSynthesis vocal output summaries, and chat dialogue logs history.
- **System Monitoring API Core**: Latency, total calls count, token cost track estimates, and toggling agent states controls.
- **New Test Suite**: Evaluated `tests/test_v2_system_monitoring.py` (66/66 total tests passing).

### Changed
- Integrated client styles and frontend transition animations in `globals.css`.

---

## [2.1.0-beta] - 2026-07-30 — Sprint 2 Beta Release

### Added
- **AI Employee Framework**: Modular `BaseAgent` class with initialization/shutdown lifecycle hooks, capability registration schema, and diagnostic `check_health` pings.
- **Roster & Registry**: Registry mapping supporting both fully modular sub-agent files and legacy wrappers to achieve complete backward compatibility.
- **Production Specialized Agents**:
  - `ResearchAgent`: Cybersecurity vulnerability scans, AWS updates tracker, and trend detection.
  - `YouTubeAgent`: Video topic pitch ideas, SEO keyword research, and upload content calendar scheduler.
  - `ScriptAgent`: Narrative long-form script structures, shorts scripts, hooks, and call-to-actions.
  - `SEOAgent`: Optimized metadata titles, descriptions, and tags.
  - `MarketingAgent`: Promotional LinkedIn and X posts, blog copy, and onboarding email campaigns.
- **Manager AI Integration**: Capabilities-based task auto-routing, sequential execution response aggregator, and prioritized execution batch queuing.
- **Unified API Endpoints**: Exposes `/health`, `/capabilities` under Agent routes, and `/batch`, `/aggregate` under Manager routes.
- **Workflows Blueprints**: Added marketing campaign sequence (14) and daily cybersecurity scanner (15) JSON files.
- **New Test Suites**: Validated with `test_v2_agents_framework.py`, `test_v2_specialized_agents.py`, and `test_v2_manager_routing.py` (64/64 total tests passing).

---

## [2.0.0-alpha] - 2026-07-30 — Sprint 1 Alpha Release

### Added
- Root `CONTRIBUTING.md` detailing Git Branching Strategy (main, develop, feature, release)
- Root `.env.example` environment template configuration
- Pluggable AI Gateway Endpoints `/chat`, `/completion`, `/models`, `/usage`, `/health`
- Manager AI: Task Parser, Intent Classifier, and Workflow Dispatcher
- Memory Service: SQLite-backed storage for session/conversation/project memory with keyword search and transient cleanups
- Authentication Service: JWT generation, registration/login accounts database (pbkdf2_sha256 hashing), Role-Based Access Control, API key validation, and active session manager
- Core n8n Workflows: AI Router (11), System Health Check (12), and Research Assistant (13) blueprints
- Added new verification test suites `test_v2_auth.py`, `test_v2_memory.py`, and `test_v2_gateway.py`

### Changed
- Refactored `scripts/run_tests.py` to run unified suite of 56 test cases
- Ignored compiled database `*.db` files in `.gitignore`

---

## [2.0.0] - 2026-07-29 — Modular Architecture Blueprint

### Added
- `apps/` directory for UI applications: `dashboard/`, `web/`, `docs/`, `voice-assistant/`
- `services/` directory with 8 dedicated micro-services:
  - `ai-gateway/`: Pluggable LLM routing, retries, token usage tracking
  - `manager/`: Task orchestration, delegation, and sprint velocity
  - `memory/`: Long-term and short-term memory engine (Supabase + pgvector)
  - `auth/`: JWT authentication and Role-Based Access Control
  - `workflow/`: n8n workflow trigger & approval engine
  - `analytics/`: Cross-platform telemetry aggregator
  - `notifications/`: Alerting and notification dispatcher
  - `api/`: Core API Gateway router
- `agents/`: Isolated 12 AI Employees modular roster (`roster.py`, `base_agent.py`)
- `shared/`: Common Pydantic schemas, interfaces, and utility helpers
- `infrastructure/aws/`: AWS Free Tier container manifests and `$0.00` cost guardrails
- `data/migrations/`: Database schema migration scripts
- `CHANGELOG.md`: Version history tracking
- `LICENSE`: MIT License

### Changed
- Repository restructured from monolithic to modular micro-service architecture

---

## [1.0.0] - 2026-07-29 — Initial Production Release

### Added
- 12 AI Employees: CEO, Manager, Research, YouTube, Script, Thumbnail, SEO, Marketing, Finance, Sales, HR, Customer Support
- 10 n8n Workflow Blueprints (Daily Briefing, Gmail, GitHub, Notion, YouTube, Analytics, etc.)
- FastAPI backend core with JWT + RBAC security
- OmniRouter LLM engine with OpenAI/Mock fallbacks
- Next.js 14 Command Center Dashboard + Voice Assistant
- AWS Free Tier ECS Task Definition + $0.00 Budget Cost Control Policy
- GitHub Actions CI/CD pipeline
- Pytest unit test suite (23 tests, 100% pass rate)
