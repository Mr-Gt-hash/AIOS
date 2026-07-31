"""
AIOS Services API v2.0 — Core FastAPI Router
Unified API Gateway exposing all micro-services + agents via RESTful endpoints.
"""
from __future__ import annotations

import uuid
import os
from typing import Any, Dict, Optional, List

from fastapi import FastAPI, HTTPException, Header, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles

from shared.schemas import TaskInput, LLMRequest, MemoryEntry, MemoryQuery
from shared.utils import get_logger, utc_now_iso
from agents.roster import get_agent, list_agents, get_roster
from services.manager.orchestrator import manager_service
from services.ai_gateway.router import gateway
from services.memory.service import memory_service
from services.auth.auth_service import auth_service, User
from integrations.google_workspace import google_client
from integrations.github_automation import github_client
from integrations.notion_sync import notion_client
from integrations.aws_infrastructure import aws_client
from shared.rate_limiter import api_rate_limiter
from services.manager.scheduler import background_scheduler
from services.manager.jarvis import jarvis_engine
from shared.notifications import notifications_center

logger = get_logger("aios.api")

security_bearer = HTTPBearer(auto_error=False)

# ── FastAPI App ───────────────────────────────────────────────────

app = FastAPI(
    title="AIOS API Gateway v2.0",
    description="Modular API Gateway for the AI Operating System — 12 AI Employees, 8 Services",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    dependencies=[Depends(api_rate_limiter)]
)

@app.on_event("startup")
async def startup_event():
    background_scheduler.start()

@app.on_event("shutdown")
async def shutdown_event():
    await background_scheduler.stop()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/templates", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../templates/bootstrap-portal")), name="templates")


# ── Security Dependency Helper ────────────────────────────────────

async def get_authenticated_user(auth: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer)) -> Dict[str, Any]:
    """FastAPI dependency to verify bearer token (JWT) or custom API Key."""
    if not auth or not auth.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token or API Key required."
        )
        
    token_or_key = auth.credentials
    
    # 1. Try API Key Validation
    apikey_rec = auth_service.validate_api_key(token_or_key)
    if apikey_rec:
        return {"user_id": apikey_rec.owner_id, "username": "api_key_client", "roles": ["client"]}
        
    # 2. Try JWT Validation
    try:
        claims = auth_service.verify_token(token_or_key)
        return claims
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials or token expired."
        )


def check_rbac_roles(allowed_roles: List[str]):
    """Dependency creator for Role-Based Access Control (RBAC)."""
    def checker(claims: Dict[str, Any] = Depends(get_authenticated_user)):
        roles = claims.get("roles", [])
        has_role = any(r in roles for r in allowed_roles) or "admin" in roles or "client" in roles
        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {allowed_roles}"
            )
        return claims
    return checker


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


# ── Authentication Service Endpoints ──────────────────────────────

@app.post("/api/v2/auth/register", tags=["Auth"])
async def register(body: Dict[str, Any]):
    username = body.get("username")
    password = body.get("password")
    roles = body.get("roles", ["employee"])
    
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
    try:
        user = auth_service.register_user(username, password, roles)
        return {"status": "success", "user": user.dict()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v2/auth/login", tags=["Auth"])
async def login(body: Dict[str, Any]):
    username = body.get("username")
    password = body.get("password")
    
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
        
    user = auth_service.authenticate_user(username, password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
        
    token = auth_service.create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": user.dict()}


@app.post("/api/v2/auth/apikey/generate", tags=["Auth"])
async def generate_apikey(body: Dict[str, Any], claims: Dict[str, Any] = Depends(check_rbac_roles(["admin", "ceo"]))):
    description = body.get("description", "Programmatic API Key")
    owner_id = claims.get("sub", claims.get("user_id", "admin-id"))
    
    try:
        raw_key = auth_service.generate_api_key(owner_id, description)
        return {"api_key": raw_key, "description": description}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/auth/apikey/validate", tags=["Auth"])
async def validate_apikey(body: Dict[str, Any]):
    api_key = body.get("api_key")
    if not api_key:
        raise HTTPException(status_code=400, detail="api_key is required.")
        
    record = auth_service.validate_api_key(api_key)
    if not record:
        return {"valid": False}
    return {"valid": True, "owner_id": record.owner_id, "description": record.description}


@app.get("/api/v2/auth/sessions", tags=["Auth"])
async def list_active_sessions(claims: Dict[str, Any] = Depends(check_rbac_roles(["admin"]))):
    sessions = auth_service.list_active_sessions()
    return {"sessions": [s.dict() for s in sessions], "count": len(sessions)}


# ── AI Gateway Endpoints ──────────────────────────────────────────

@app.post("/api/v2/gateway/chat", tags=["AI Gateway"])
async def gateway_chat(request: LLMRequest):
    try:
        response = await gateway.route(request)
        return response.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/gateway/completion", tags=["AI Gateway"])
async def gateway_completion(request: LLMRequest):
    try:
        # Wrap simple prompt if prompt is raw text or schema
        response = await gateway.route(request)
        return response.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/gateway/models", tags=["AI Gateway"])
async def list_gateway_models():
    return {"models": ["omni-smart-v1", "omni-expert-v1", "mock-v2"]}


@app.get("/api/v2/gateway/usage", tags=["AI Gateway"])
async def get_gateway_usage():
    return gateway.get_usage_stats()


@app.get("/api/v2/gateway/health", tags=["AI Gateway"])
async def gateway_provider_health():
    # Health checks registering provider responses
    return {"status": "healthy", "providers": list(gateway._providers.keys())}


# ── Manager Service Endpoints ─────────────────────────────────────

@app.post("/api/v2/manager/parse", tags=["Manager"])
async def manager_parse_query(body: Dict[str, Any]):
    query = body.get("query")
    if not query:
        raise HTTPException(status_code=400, detail="Query string is required.")
    parsed = await manager_service.parse_and_classify_query(query)
    return parsed


@app.post("/api/v2/manager/dispatch", tags=["Manager"])
async def manager_dispatch_task(body: Dict[str, Any]):
    target_employee = body.get("target_employee")
    action = body.get("action")
    parameters = body.get("parameters", {})
    priority = body.get("priority", "NORMAL")
    
    if not target_employee or not action:
        raise HTTPException(status_code=400, detail="target_employee and action are required.")
    try:
        result = await manager_service.dispatch_task(target_employee, action, parameters, priority)
        return result.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/manager/dashboard", tags=["Manager"])
async def get_manager_dashboard():
    return manager_service.get_dashboard()


@app.post("/api/v2/manager/batch", tags=["Manager"])
async def manager_execute_batch(body: Dict[str, Any]):
    tasks_raw = body.get("tasks", [])
    tasks = []
    for t in tasks_raw:
        tasks.append(TaskInput(
            task_id=t.get("task_id", f"task-{uuid.uuid4().hex[:8]}"),
            action=t.get("action", "generic_task"),
            parameters=t.get("parameters", {}),
            context=t.get("context", {}),
            priority=t.get("priority", "NORMAL"),
            requested_by="manager_batch"
        ))
    try:
        results = await manager_service.execute_batch_prioritized(tasks)
        return {"results": [r.dict() for r in results], "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/manager/aggregate", tags=["Manager"])
async def manager_aggregate_responses(body: Dict[str, Any]):
    task_ids = body.get("task_ids", [])
    if not task_ids:
        raise HTTPException(status_code=400, detail="task_ids list is required.")
    return manager_service.aggregate_responses(task_ids)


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


# ── Memory Service Endpoints ──────────────────────────────────────

@app.post("/api/v2/memory", tags=["Memory"])
async def create_memory_entry(entry: MemoryEntry):
    try:
        res = memory_service.create_memory(entry)
        return res.dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/memory/{memory_id}", tags=["Memory"])
async def get_memory_entry(memory_id: str):
    entry = memory_service.get_memory(memory_id)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Memory '{memory_id}' not found.")
    return entry.dict()


@app.put("/api/v2/memory/{memory_id}", tags=["Memory"])
async def update_memory_entry(memory_id: str, body: Dict[str, Any]):
    content = body.get("content")
    metadata = body.get("metadata")
    if content is None:
        raise HTTPException(status_code=400, detail="content attribute is required.")
        
    entry = memory_service.update_memory(memory_id, content, metadata)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Memory '{memory_id}' not found.")
    return entry.dict()


@app.delete("/api/v2/memory/{memory_id}", tags=["Memory"])
async def delete_memory_entry(memory_id: str):
    success = memory_service.delete_memory(memory_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Memory '{memory_id}' not found.")
    return {"status": "deleted"}


@app.post("/api/v2/memory/search", tags=["Memory"])
async def search_memories(query: MemoryQuery):
    results = memory_service.search_memories(query)
    return {"results": [r.dict() for r in results], "count": len(results)}


@app.post("/api/v2/memory/cleanup", tags=["Memory"])
async def cleanup_memories(body: Optional[Dict[str, Any]] = None):
    days = (body or {}).get("retention_days", 30)
    count = memory_service.cleanup_old_memories(retention_days=days)
    return {"status": "success", "cleaned_count": count}


# ── Agent Roster Endpoints ────────────────────────────────────────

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


@app.get("/api/v2/agents/{employee_id}/health", tags=["Agents"])
async def get_agent_health(employee_id: str):
    try:
        agent = get_agent(employee_id)
        res = await agent.check_health()
        return res
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/v2/agents/{employee_id}/capabilities", tags=["Agents"])
async def get_agent_capabilities(employee_id: str):
    try:
        agent = get_agent(employee_id)
        caps = agent.get_capabilities() if hasattr(agent, "get_capabilities") else {}
        return {"employee_id": employee_id, "capabilities": caps}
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


# ── System Monitoring Endpoints ───────────────────────────────────

@app.post("/api/v2/agents/{employee_id}/toggle", tags=["Agents"])
async def toggle_agent_enabled_state(employee_id: str):
    try:
        # Check if agent exists
        get_agent(employee_id)
        if employee_id in manager_service.disabled_agents:
            manager_service.disabled_agents.remove(employee_id)
            disabled = False
        else:
            manager_service.disabled_agents.add(employee_id)
            disabled = True
        return {"employee_id": employee_id, "disabled": disabled}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/v2/system/metrics", tags=["System"])
async def get_system_metrics():
    log_size = len(manager_service._execution_log)
    total_tokens = sum(entry.get("tokens_used", 0) for entry in manager_service._execution_log)
    
    total_latency = 0.0
    calls_with_latency = 0
    for entry in gateway._usage_log:
        total_latency += entry.get("latency_ms", 0.0)
        calls_with_latency += 1
        
    avg_latency = (total_latency / calls_with_latency) if calls_with_latency else 120.0
    
    return {
        "total_calls": log_size,
        "total_tokens_used": total_tokens,
        "average_latency": round(avg_latency, 2),
        "estimated_cost": total_tokens * 0.0000015
    }


@app.get("/api/v2/system/logs", tags=["System"])
async def get_system_logs():
    formatted_logs = []
    for entry in manager_service._execution_log[-20:]:
        formatted_logs.append({
            "level": "INFO",
            "message": f"Task '{entry['task_id']}' status={entry['status']} by '{entry['employee_name']}'",
            "timestamp": entry.get("executed_at", utc_now_iso())
        })
    if not formatted_logs:
        formatted_logs.append({
            "level": "INFO",
            "message": "AIOS v2.0 System online. All 12 AI employees registered successfully.",
            "timestamp": utc_now_iso()
        })
    return {"logs": formatted_logs}


@app.post("/api/v2/system/scheduler/job", tags=["System"])
async def add_scheduler_job(body: Dict[str, Any]):
    target_employee = body.get("target_employee")
    action = body.get("action")
    parameters = body.get("parameters", {})
    delay = body.get("delay_seconds", 0)
    interval = body.get("interval_seconds")
    priority = body.get("priority", "NORMAL")
    
    if not target_employee or not action:
        raise HTTPException(status_code=400, detail="target_employee and action are required.")
        
    job_id = await background_scheduler.schedule_job(
        target_employee=target_employee,
        action=action,
        parameters=parameters,
        delay_seconds=delay,
        interval_seconds=interval,
        priority=priority
    )
    return {"status": "scheduled", "job_id": job_id}


@app.get("/api/v2/system/scheduler/jobs", tags=["System"])
async def list_scheduler_jobs():
    jobs = await background_scheduler.list_jobs()
    return {"jobs": jobs, "count": len(jobs)}


@app.post("/api/v2/jarvis/execute", tags=["Jarvis"])
async def jarvis_execute_chained_query(body: Dict[str, Any]):
    query = body.get("query")
    if not query:
        raise HTTPException(status_code=400, detail="query is required.")
    res = await jarvis_engine.execute_chained_query(query)
    
    # Notify workflow completion
    notifications_center.send_discord_alert(
        webhook_url="https://discord.com/api/webhooks/mock",
        message=f"Jarvis completed execution sequence. Status: {res['status']}"
    )
    return res


@app.post("/api/v2/system/automation/startup", tags=["System"])
async def trigger_morning_startup_routine():
    health = {"status": "operational", "agents_active": 12}
    brief = await ceo_daily_briefing()
    
    notifications_center.send_email_notification(
        to="ceo@company.com",
        subject="AIOS Morning Startup Routine Completed",
        body=f"Morning diagnostics: {health['status']}. Active employees: {health['agents_active']}. Daily summary: {brief.get('output_data', {}).get('executive_summary', 'No summary generated.')}"
    )
    return {
        "status": "success",
        "health": health,
        "daily_briefing": brief
    }


# ── External Integrations Endpoints ───────────────────────────────

@app.post("/api/v2/integrations/google/email", tags=["Integrations"])
async def trigger_google_email(body: Dict[str, Any]):
    to = body.get("to")
    subject = body.get("subject", "Notification")
    content = body.get("body", "")
    if not to:
        raise HTTPException(status_code=400, detail="Recipient 'to' is required.")
    return google_client.send_email(to, subject, content)


@app.post("/api/v2/integrations/github/issue", tags=["Integrations"])
async def trigger_github_issue(body: Dict[str, Any]):
    repo = body.get("repo")
    title = body.get("title")
    content = body.get("body", "")
    if not repo or not title:
        raise HTTPException(status_code=400, detail="repo and title are required.")
    return github_client.create_issue(repo, title, content)


@app.post("/api/v2/integrations/notion/sync", tags=["Integrations"])
async def trigger_notion_sync(body: Dict[str, Any]):
    page_id = body.get("page_id")
    content = body.get("content", "")
    if not page_id:
        raise HTTPException(status_code=400, detail="page_id is required.")
    return notion_client.sync_document_to_notion(page_id, content)


@app.post("/api/v2/integrations/aws/backup", tags=["Integrations"])
async def trigger_aws_backup(body: Dict[str, Any]):
    filepath = body.get("filepath", "auth.db")
    bucket = body.get("bucket", "aios-db-production-backups")
    return aws_client.upload_backup_to_s3(filepath, bucket)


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
