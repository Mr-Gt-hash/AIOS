# AIOS Phase 2 Documentation: n8n Workflows Setup & Integration Guide

## Overview
AIOS utilizes **n8n** as its primary workflow orchestration engine. Phase 2 introduces 10 production-ready workflow JSON blueprints that automate data intake, event processing, cron schedules, and notification dispatching across external services (Gmail, GitHub, Notion, YouTube, Google Workspace).

---

## Workflow Inventory

| # | Workflow File | Trigger Type | Primary Role |
|---|---|---|---|
| 01 | `workflows/01_daily_briefing.json` | Cron (08:00 AM) | Gathers cross-department metrics & calls CEO AI for Daily Briefing |
| 02 | `workflows/02_gmail_automation.json` | Inbound Webhook | Process unread priority emails & AI draft suggestions |
| 03 | `workflows/03_google_calendar.json` | Cron (Every 4h) | Sync upcoming calendar events & prepare meeting briefs |
| 04 | `workflows/04_google_drive.json` | Inbound Webhook | Index newly uploaded files for AI vector memory |
| 05 | `workflows/05_google_sheets.json` | Cron (Every 6h) | Extract operational metrics & sync with Finance/Sales AI |
| 06 | `workflows/06_github_automation.json` | Inbound Webhook | Track PRs, issues, and build status for code review AI |
| 07 | `workflows/07_notion_automation.json` | Cron (Every 2h) | Sync product roadmap tasks and company wiki updates |
| 08 | `workflows/08_youtube_automation.json` | Cron (Every 12h) | Fetch channel performance, views, & subscriber analytics |
| 09 | `workflows/09_analytics_pipeline.json` | Cron (Every 4h) | Aggregate cross-platform telemetry into unified metrics |
| 10 | `workflows/10_weekly_ceo_report.json` | Cron (Sun 18:00) | Trigger full Sunday executive weekly KPI report synthesis |

---

## Setup & Import Instructions

### 1. Launch n8n Engine
Using Docker Compose from the `deployment/` directory:
```bash
docker-compose -f deployment/docker-compose.yml up -d n8n
```
Access the n8n UI at `http://localhost:5678`.

### 2. Import Workflow JSON Blueprints
1. Open n8n Dashboard $\rightarrow$ Click **Workflows** $\rightarrow$ **Add Workflow**.
2. Click the top-right menu (three dots `...`) $\rightarrow$ Select **Import from File**.
3. Select any `.json` file from the `workflows/` directory.
4. Activate the workflow toggle in the top right.

### 3. Webhook Authentication & Security
Incoming webhooks sent to AIOS FastAPI backend (`http://localhost:8000/api/v1/workflows/dispatch`) can be signed with HMAC SHA256 using the configured `JWT_SECRET_KEY` in `config/.env`.

---

## Retry Strategy & Error Handling
Every workflow blueprint incorporates built-in error resilience:
- **Max Retries**: 3 attempts
- **Wait Between Tries**: 2,000 ms (exponential backoff)
- **Retry On Fail**: Enabled on all HTTP Request nodes calling the AIOS FastAPI Backend
