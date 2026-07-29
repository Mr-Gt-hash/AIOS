"""
AIOS Services API v2.0 — Core FastAPI Router
Unified API Gateway exposing all micro-services + agents via RESTful endpoints.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from shared.schemas import TaskInput, LLMRequest
from shared.utils import get_logger, utc_now_iso
from agents.roster import get_agent, list_agents, get_roster
from services.manager.orchestrator import manager_service
from services.ai_gateway.router import gateway

logger = get_logger("aios.api")

# ── FastAPI App ───────────────────────────────────────────────────

app = FastAPI(
    title="AIOS API Gateway v2.0",
    description="Modular API Gateway for the AI Operating System — 12 AI Employees, 8 Services",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────

@app.get("/api/v2/health", tags=["System"])
async def health():
    return {
        "status": "operational",
        "version": "2.0.0",
        "architecture": "modular",
        "agents_active": len(get_roster()),
        "timestamp": utc_now_iso(),
    }


# ── Agent Roster ──────────────────────────────────────────────────

@app.get("/api/v2/agents", tags=["Agents"])
async def list_all_agents():
    return {"agents": list_agents(), "total": len(list_agents())}


@app.get("/api/v2/agents/{employee_id}", tags=["Agents"])
async def get_agent_profile(employee_id: str):
    try:
        agent = get_agent(employee_id)
        return agent.get_profile()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/v2/agents/{employee_id}/execute", tags=["Agents"])
async def execute_agent_task(employee_id: str, body: Dict[str, Any]):
    try:
        agent = get_agent(employee_id)
        task = TaskInput(
            task_id=body.get("task_id", f"task-{uuid.uuid4().hex[:8]}"),
            action=body.get("action", "generic_task"),
            parameters=body.get("parameters", {}),
            context=body.get("context", {}),
            priority=body.get("priority", "NORMAL"),
            requested_by=body.get("requested_by", "api"),
        )
        result = await agent.execute(task)
        return result.dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Agent execute error: {e}")
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")


# ── AI Gateway ────────────────────────────────────────────────────

@app.post("/api/v2/gateway/llm", tags=["AI Gateway"])
async def route_llm_request(request: LLMRequest):
    try:
        response = await gateway.route(request)
        return response.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/gateway/usage", tags=["AI Gateway"])
async def get_gateway_usage():
    return gateway.get_usage_stats()


# ── Manager Service ───────────────────────────────────────────────

@app.get("/api/v2/manager/dashboard", tags=["Manager"])
async def get_manager_dashboard():
    return manager_service.get_dashboard()


@app.get("/api/v2/manager/approvals/pending", tags=["Manager"])
async def list_pending_approvals():
    return {
        "pending": [a.dict() for a in manager_service.approvals.list_pending()],
        "count": len(manager_service.approvals.list_pending()),
    }


@app.post("/api/v2/manager/approvals/{approval_id}/approve", tags=["Manager"])
async def approve_action(approval_id: str):
    try:
        req = manager_service.approvals.approve(approval_id)
        return req.dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/v2/manager/approvals/{approval_id}/reject", tags=["Manager"])
async def reject_action(approval_id: str):
    try:
        req = manager_service.approvals.reject(approval_id)
        return req.dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── CEO Briefing Shortcut ─────────────────────────────────────────

@app.post("/api/v2/ceo/briefing", tags=["CEO"])
async def ceo_daily_briefing(body: Optional[Dict[str, Any]] = None):
    """Convenience endpoint: triggers CEO AI daily briefing task."""
    agent = get_agent("ceo_ai")
    task = TaskInput(
        task_id=f"task-{uuid.uuid4().hex[:8]}",
        action="generate_daily_briefing",
        context=body or {},
        priority="HIGH",
    )
    result = await agent.execute(task)
    return result.dict()


# ── Legacy v1 compatibility ───────────────────────────────────────

@app.get("/api/v1/health", tags=["Legacy"])
async def health_v1():
    """Backwards-compatible v1 health endpoint."""
    return {"status": "operational", "version": "1.0.0 (legacy)"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("services.api.main:app", host="0.0.0.0", port=8000, reload=True)
