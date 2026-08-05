"""
AIOS Services API v2.0 — Core FastAPI Router
Unified API Gateway exposing all micro-services + agents via RESTful endpoints.
"""
from __future__ import annotations

import uuid
import os
import sqlite3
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
from services.auth.saas_service import saas_service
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
        from services.auth.audit_service import audit_service
        audit_service.log_event(action="USER_REGISTER", user_id=user.username, status="SUCCESS")
        return {"status": "success", "user": user.dict()}
    except ValueError as e:
        from services.auth.audit_service import audit_service
        audit_service.log_event(action="USER_REGISTER_FAILED", user_id=username, status="FAILED")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v2/auth/login", tags=["Auth"])
async def login(body: Dict[str, Any]):
    username = body.get("username")
    password = body.get("password")
    
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
        
    user = auth_service.authenticate_user(username, password)
    from services.auth.audit_service import audit_service
    if not user:
        audit_service.log_event(action="USER_LOGIN_FAILED", user_id=username, status="FAILED")
        raise HTTPException(status_code=401, detail="Invalid username or password.")
        
    token = auth_service.create_access_token(user)
    audit_service.log_event(action="USER_LOGIN", user_id=user.username, status="SUCCESS")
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


# ── SaaS Auth Extensions ──────────────────────────────────────────

@app.post("/api/v2/auth/forgot-password", tags=["Auth"])
async def forgot_password(body: Dict[str, Any]):
    email = body.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="email is required.")
    
    token = f"reset-{uuid.uuid4().hex[:8]}"
    conn = sqlite3.connect(auth_service.db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET forgot_token = ? WHERE email = ?", (token, email))
        conn.commit()
    finally:
        conn.close()
        
    return {
        "status": "success",
        "message": "Reset link successfully sent.",
        "reset_token": token
    }


@app.post("/api/v2/auth/reset-password", tags=["Auth"])
async def reset_password(body: Dict[str, Any]):
    token = body.get("token")
    password = body.get("password")
    if not token or not password:
        raise HTTPException(status_code=400, detail="token and password are required.")
    
    from services.auth.auth_service import pwd_context
    hashed = pwd_context.hash(password)
    
    conn = sqlite3.connect(auth_service.db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users WHERE forgot_token = ?", (token,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
        
        cursor.execute("UPDATE users SET hashed_password = ?, forgot_token = NULL WHERE forgot_token = ?", (hashed, token))
        conn.commit()
    finally:
        conn.close()
        
    return {"status": "success", "message": "Password successfully reset."}


@app.post("/api/v2/auth/verify-email", tags=["Auth"])
async def verify_email(body: Dict[str, Any]):
    user_id = body.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required.")
        
    conn = sqlite3.connect(auth_service.db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_verified = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()
        
    return {"status": "success", "message": "Email successfully verified."}


@app.post("/api/v2/auth/oauth/{provider}", tags=["Auth"])
async def oauth_login_mock(provider: str, body: Dict[str, Any]):
    """Mock callback for Google or GitHub OAuth redirects."""
    email = body.get("email")
    username = body.get("username", email.split("@")[0] if email else f"oauth_{provider}")
    if not email:
        raise HTTPException(status_code=400, detail="email is required for OAuth login.")

    conn = sqlite3.connect(auth_service.db_path)
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        if row:
            user = User(
                user_id=row["user_id"],
                username=row["username"],
                roles=json_loads(row["roles"]),
                created_at=row["created_at"],
                email=row["email"],
                is_verified=bool(row["is_verified"]),
                avatar_url=row["avatar_url"],
                forgot_token=row["forgot_token"]
            )
        else:
            # Register new OAuth user
            user = auth_service.register_user(username, f"oauth_dummy_{uuid.uuid4().hex}", ["employee"], email)
            # Verify immediately since it's verified by oauth provider
            cursor.execute("UPDATE users SET is_verified = 1 WHERE user_id = ?", (user.user_id,))
            conn.commit()
            user.is_verified = True
    finally:
        conn.close()

    token = auth_service.create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": user.dict()}


# ── Workspace Endpoints ───────────────────────────────────────────

@app.post("/api/v2/workspaces", tags=["Workspaces"])
async def create_workspace(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    name = body.get("name")
    wtype = body.get("type", "team")
    owner_id = claims["sub"]
    
    if not name:
        raise HTTPException(status_code=400, detail="Workspace name is required.")
        
    try:
        wsp = saas_service.create_workspace(name, wtype, owner_id)
        return {"status": "success", "workspace": wsp.dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/workspaces", tags=["Workspaces"])
async def list_workspaces(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    ws = saas_service.list_workspaces(claims["sub"])
    return {"workspaces": [w.dict() for w in ws]}


@app.post("/api/v2/workspaces/{workspace_id}/invite", tags=["Workspaces"])
async def generate_workspace_invite(workspace_id: str, body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    email = body.get("email")
    role = body.get("role", "member")
    
    if not email:
        raise HTTPException(status_code=400, detail="email is required.")
        
    # Check permissions (must be Owner/Admin in that workspace)
    members = saas_service.get_workspace_members(workspace_id)
    user_member = next((m for m in members if m.user_id == claims["sub"]), None)
    if not user_member or user_member.role not in ("owner", "admin"):
        raise HTTPException(status_code=403, detail="Only workspace Owners or Admins can invite members.")
        
    token = saas_service.generate_invite(workspace_id, email, role)
    return {"status": "success", "token": token, "email": email}


@app.post("/api/v2/workspaces/join", tags=["Workspaces"])
async def join_workspace(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    token = body.get("token")
    if not token:
        raise HTTPException(status_code=400, detail="token is required.")
        
    workspace_id = saas_service.use_invite(token, claims["sub"])
    if not workspace_id:
        raise HTTPException(status_code=400, detail="Invalid or expired invitation token.")
        
    return {"status": "success", "workspace_id": workspace_id}


@app.get("/api/v2/workspaces/{workspace_id}/members", tags=["Workspaces"])
async def list_workspace_members(workspace_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    # Check membership first
    members = saas_service.get_workspace_members(workspace_id)
    is_member = any(m.user_id == claims["sub"] for m in members)
    if not is_member:
        raise HTTPException(status_code=403, detail="Access denied. You are not a member of this workspace.")
        
    return {"members": [m.dict() for m in members]}


@app.delete("/api/v2/workspaces/{workspace_id}/members/{user_id}", tags=["Workspaces"])
async def remove_workspace_member(workspace_id: str, user_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    members = saas_service.get_workspace_members(workspace_id)
    caller = next((m for m in members if m.user_id == claims["sub"]), None)
    if not caller:
         raise HTTPException(status_code=403, detail="Access denied.")
         
    # Can remove self (leave), or must be Owner/Admin to remove someone else
    if user_id != claims["sub"] and caller.role not in ("owner", "admin"):
        raise HTTPException(status_code=403, detail="Only workspace Owners or Admins can remove members.")
        
    success = saas_service.remove_workspace_member(workspace_id, user_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to remove member.")
    return {"status": "success", "message": "Member successfully removed."}


# ── Profile & Custom User Preferences ─────────────────────────────

@app.get("/api/v2/profile", tags=["Profile"])
async def get_profile(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    conn = sqlite3.connect(auth_service.db_path)
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (claims["sub"],))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Profile not found.")
            
        credits_info = saas_service.get_user_credits(claims["sub"])
        
        return {
            "user_id": row["user_id"],
            "username": row["username"],
            "email": row["email"],
            "is_verified": bool(row["is_verified"]),
            "avatar_url": row["avatar_url"],
            "credits_remaining": credits_info["credits_remaining"],
            "credits_total": credits_info["credits_total"],
            "created_at": row["created_at"]
        }
    finally:
        conn.close()


@app.put("/api/v2/profile", tags=["Profile"])
async def update_profile(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    email = body.get("email")
    avatar_url = body.get("avatar_url")
    
    conn = sqlite3.connect(auth_service.db_path)
    try:
        cursor = conn.cursor()
        if email:
            cursor.execute("UPDATE users SET email = ? WHERE user_id = ?", (email, claims["sub"]))
        if avatar_url:
            cursor.execute("UPDATE users SET avatar_url = ? WHERE user_id = ?", (avatar_url, claims["sub"]))
        conn.commit()
    finally:
        conn.close()
        
    return {"status": "success", "message": "Profile updated successfully."}


@app.get("/api/v2/profile/apikeys", tags=["Profile"])
async def list_user_apikeys(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    conn = sqlite3.connect(auth_service.db_path)
    keys = []
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT key_id, description, expires_at, created_at FROM api_keys WHERE owner_id = ?", (claims["sub"],))
        rows = cursor.fetchall()
        for r in rows:
            keys.append({
                "key_id": r["key_id"],
                "description": r["description"],
                "expires_at": r["expires_at"],
                "created_at": r["created_at"]
            })
    finally:
        conn.close()
    return {"api_keys": keys}


@app.post("/api/v2/profile/apikeys", tags=["Profile"])
async def create_profile_apikey(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    description = body.get("description", "User API Key")
    try:
        raw_key = auth_service.generate_api_key(claims["sub"], description)
        return {"status": "success", "api_key": raw_key, "description": description}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v2/profile/apikeys/{key_id}", tags=["Profile"])
async def revoke_profile_apikey(key_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    conn = sqlite3.connect(auth_service.db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM api_keys WHERE key_id = ? AND owner_id = ?", (key_id, claims["sub"]))
        conn.commit()
    finally:
        conn.close()
    return {"status": "success", "message": "API key successfully revoked."}


# ── SaaS Billing & Subscription ───────────────────────────────────

@app.get("/api/v2/billing/subscription", tags=["Billing"])
async def get_user_subscription_status(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    ws = saas_service.list_workspaces(claims["sub"])
    if not ws:
        # Auto-create personal workspace if none
        personal_wsp = saas_service.create_workspace(f"{claims['username']}'s Workspace", "personal", claims["sub"])
        wsp_id = personal_wsp.workspace_id
    else:
        wsp_id = ws[0].workspace_id
        
    sub = saas_service.get_subscription(wsp_id)
    credits_info = saas_service.get_user_credits(claims["sub"])
    
    return {
        "workspace_id": wsp_id,
        "plan": sub.plan if sub else "free",
        "status": sub.status if sub else "active",
        "expires_at": sub.expires_at if sub else None,
        "credits_remaining": credits_info["credits_remaining"],
        "credits_total": credits_info["credits_total"]
    }


@app.post("/api/v2/billing/checkout", tags=["Billing"])
async def create_billing_checkout_session(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    plan = body.get("plan", "pro")
    billing_cycle = body.get("billing_cycle", "monthly")
    workspace_id = body.get("workspace_id")
    
    if not workspace_id:
        raise HTTPException(status_code=400, detail="workspace_id is required.")
        
    # Return mock redirect checkout URL
    checkout_id = f"stripe_sess_{uuid.uuid4().hex[:12]}"
    mock_checkout_url = f"http://localhost:8000/api/v2/billing/checkout/mock-confirm?session_id={checkout_id}&plan={plan}&cycle={billing_cycle}&workspace_id={workspace_id}&user_id={claims['sub']}"
    
    return {"status": "success", "checkout_url": mock_checkout_url}


@app.get("/api/v2/billing/checkout/mock-confirm", tags=["Billing"])
async def mock_confirm_checkout(session_id: str, plan: str, cycle: str, workspace_id: str, user_id: str):
    """Simulates Stripe/Razorpay callback after successful payment."""
    # 1. Update subscription in db
    saas_service.update_subscription(workspace_id, plan, cycle)
    
    # 2. Add credits (1000 for pro, 5000 for enterprise)
    credit_grant = 1000.0 if plan == "pro" else 5000.0
    saas_service.add_user_credits(user_id, credit_grant)
    
    # 3. Log transaction
    amount = 29.0 if plan == "pro" else 199.0
    if cycle == "yearly":
        amount *= 10.0 # discount
    saas_service.log_transaction(user_id, amount, "USD", "success")
    
    return JSONResponse(content={
        "status": "success",
        "message": f"Checkout session {session_id} validated. Workspace subscription upgraded to {plan}."
    })


@app.post("/api/v2/billing/webhook", tags=["Billing"])
async def mock_billing_webhook(body: Dict[str, Any]):
    """Simulate a raw webhook dispatch from payment processor."""
    event = body.get("event")
    data = body.get("data", {})
    if event == "checkout.session.completed":
        user_id = data.get("user_id")
        workspace_id = data.get("workspace_id")
        plan = data.get("plan", "pro")
        cycle = data.get("cycle", "monthly")
        
        saas_service.update_subscription(workspace_id, plan, cycle)
        credit_grant = 1000.0 if plan == "pro" else 5000.0
        saas_service.add_user_credits(user_id, credit_grant)
        
        amount = data.get("amount", 29.0)
        saas_service.log_transaction(user_id, amount, "USD", "success")
        
    return {"status": "received"}


@app.get("/api/v2/billing/transactions", tags=["Billing"])
async def list_user_billing_transactions(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    txs = saas_service.list_transactions(claims["sub"])
    return {"transactions": [t.dict() for t in txs]}


# ── SaaS Dashboards & Admin Panels ────────────────────────────────

@app.get("/api/v2/user/dashboard", tags=["Dashboard"])
async def get_user_dashboard_home(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    credits_info = saas_service.get_user_credits(claims["sub"])
    ws = saas_service.list_workspaces(claims["sub"])
    
    # Mock some recent activity logs
    recent_activity = [
        {"action": "Auth Login", "timestamp": utc_now_iso(), "details": "Web session initiated from loopback browser"},
        {"action": "Task Executed", "timestamp": utc_now_iso(), "details": "Jarvis parsed compound check query"}
    ]
    
    # Mock credit consumption graph data
    usage_graph = [
        {"day": "Mon", "credits_used": 1.2},
        {"day": "Tue", "credits_used": 3.4},
        {"day": "Wed", "credits_used": 0.8},
        {"day": "Thu", "credits_used": 4.1},
        {"day": "Fri", "credits_used": 2.2}
    ]
    
    return {
        "credits_remaining": credits_info["credits_remaining"],
        "credits_total": credits_info["credits_total"],
        "active_workspaces_count": len(ws),
        "recent_activity": recent_activity,
        "usage_graph": usage_graph
    }


@app.get("/api/v2/admin/users", tags=["Admin"])
async def get_admin_users_list(claims: Dict[str, Any] = Depends(check_rbac_roles(["admin"]))):
    users = saas_service.get_all_users_list()
    return {"users": users}


@app.get("/api/v2/admin/stats", tags=["Admin"])
async def get_admin_dashboard_stats(claims: Dict[str, Any] = Depends(check_rbac_roles(["admin"]))):
    stats = saas_service.get_admin_metrics()
    return {"stats": stats}


# ── SaaS AI Employee Management Endpoints ─────────────────────────

@app.get("/api/v2/employees", tags=["Employees"])
async def list_ai_employees(workspace_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from agents.registry import list_registry_agents
    base_profiles = list_registry_agents()
    
    # Load dynamic employees
    from services.manager.employee_service import employee_service
    custom_profiles = employee_service.list_employees(workspace_id)
    
    return {
        "base_employees": base_profiles,
        "custom_employees": [c.dict() for c in custom_profiles]
    }


@app.post("/api/v2/employees", tags=["Employees"])
async def create_ai_employee(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    name = body.get("name")
    department = body.get("department", "Core")
    specialization = body.get("specialization", "")
    system_prompt = body.get("system_prompt", "You are a custom AI employee.")
    workspace_id = body.get("workspace_id")
    tools = body.get("tools", [])
    knowledge_base = body.get("knowledge_base", "")
    kpis = body.get("kpi_targets", {})
    
    if not name or not workspace_id:
        raise HTTPException(status_code=400, detail="name and workspace_id are required.")
        
    from services.manager.employee_service import employee_service
    profile = employee_service.create_employee(
        name=name,
        department=department,
        specialization=specialization,
        system_prompt=system_prompt,
        workspace_id=workspace_id,
        tools=tools,
        knowledge_base=knowledge_base,
        kpi_targets=kpis
    )
    return {"status": "success", "employee": profile.dict()}


@app.put("/api/v2/employees/{employee_id}", tags=["Employees"])
async def update_ai_employee(employee_id: str, body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.employee_service import employee_service
    profile = employee_service.update_employee(
        employee_id=employee_id,
        name=body.get("name"),
        department=body.get("department"),
        specialization=body.get("specialization"),
        system_prompt=body.get("system_prompt"),
        tools=body.get("tools"),
        knowledge_base=body.get("knowledge_base"),
        kpi_targets=body.get("kpi_targets")
    )
    if not profile:
        raise HTTPException(status_code=404, detail=f"Custom employee '{employee_id}' not found.")
        
    return {"status": "success", "employee": profile.dict()}


@app.delete("/api/v2/employees/{employee_id}", tags=["Employees"])
async def delete_ai_employee(employee_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.employee_service import employee_service
    success = employee_service.delete_employee(employee_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Custom employee '{employee_id}' not found.")
    return {"status": "success", "message": "Employee configuration successfully deleted."}


@app.get("/api/v2/employees/marketplace", tags=["Employees"])
async def list_marketplace_templates(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    # Standard Core AI Employee templates catalog
    templates = [
        {
            "template_id": "tpl-content-writer",
            "name": "Professional Content Writer",
            "department": "Content",
            "specialization": "Blog synthesis, newsletters drafting, SEO alignment",
            "system_prompt": "You are Content Writer AI. Focus on clear readability scores, target keywords, and engaging headlines.",
            "tools": ["search", "notion"],
            "kpi_targets": {"content_readability": 90.0}
        },
        {
            "template_id": "tpl-email-assistant",
            "name": "Professional Email Assistant",
            "department": "Operations",
            "specialization": "Triage campaigns, professional outbox drafts",
            "system_prompt": "You are Email Assistant AI. Format reply templates with professional, concise, and structured tone.",
            "tools": ["email"],
            "kpi_targets": {"draft_accuracy": 90.0}
        },
        {
            "template_id": "tpl-customer-support",
            "name": "Customer Support Agent",
            "department": "Customer Success",
            "specialization": "Ticket troubleshooting, ticket resolutions",
            "system_prompt": "You are Customer Support AI. Focus on step-by-step diagnostic lists and empathetic greetings.",
            "tools": ["search", "notion"],
            "kpi_targets": {"satisfaction_score": 92.0}
        },
        {
            "template_id": "tpl-seo-specialist",
            "name": "SEO Optimization Expert",
            "department": "Marketing",
            "specialization": "Keyword density tracking, header optimizations",
            "system_prompt": "You are SEO AI. Analyze keyword maps and suggest optimizations for titles and descriptions.",
            "tools": ["search"],
            "kpi_targets": {"seo_score": 88.0}
        }
    ]
    return {"templates": templates}


@app.get("/api/v2/employees/{employee_id}/memory", tags=["Employees"])
async def get_employee_memories(employee_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.employee_service import employee_service
    mems = employee_service.list_memory(employee_id)
    return {"memories": [m.dict() for m in mems]}


@app.post("/api/v2/employees/{employee_id}/memory", tags=["Employees"])
async def add_employee_memory_fact(employee_id: str, body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    content = body.get("content")
    if not content:
        raise HTTPException(status_code=400, detail="content is required.")
        
    from services.manager.employee_service import employee_service
    entry = employee_service.add_memory(employee_id, content)
    return {"status": "success", "memory": entry.dict()}


@app.get("/api/v2/employees/{employee_id}/history", tags=["Employees"])
async def get_employee_runs_history(employee_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.employee_service import employee_service
    logs = employee_service.get_conversation_history(employee_id, limit=10)
    return {"history": [l.dict() for l in logs]}


@app.get("/api/v2/employees/analytics", tags=["Employees"])
async def get_workspace_employees_analytics(workspace_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.employee_service import employee_service
    data = employee_service.get_usage_analytics(workspace_id)
    return {"analytics": data}


# ── SaaS Workflow Engine Endpoints ────────────────────────────────

@app.get("/api/v2/workflows", tags=["Workflows"])
async def list_workspace_workflows(workspace_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.workflow_engine import workflow_engine
    wfs = workflow_engine.list_workflows(workspace_id)
    return {"workflows": [w.dict() for w in wfs]}


@app.post("/api/v2/workflows", tags=["Workflows"])
async def create_workflow_blueprint(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    name = body.get("name")
    workspace_id = body.get("workspace_id")
    nodes = body.get("nodes", [])
    edges = body.get("edges", [])
    
    if not name or not workspace_id:
        raise HTTPException(status_code=400, detail="name and workspace_id are required.")
        
    from services.manager.workflow_engine import workflow_engine
    wf = workflow_engine.create_workflow(name, workspace_id, nodes, edges)
    return {"status": "success", "workflow": wf.dict()}


@app.put("/api/v2/workflows/{workflow_id}", tags=["Workflows"])
async def update_workflow_blueprint(workflow_id: str, body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.workflow_engine import workflow_engine
    wf = workflow_engine.update_workflow(
        workflow_id=workflow_id,
        name=body.get("name"),
        nodes=body.get("nodes"),
        edges=body.get("edges")
    )
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")
    return {"status": "success", "workflow": wf.dict()}


@app.delete("/api/v2/workflows/{workflow_id}", tags=["Workflows"])
async def delete_workflow_blueprint(workflow_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.workflow_engine import workflow_engine
    success = workflow_engine.delete_workflow(workflow_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")
    return {"status": "success", "message": "Workflow blueprint successfully deleted."}


@app.post("/api/v2/workflows/{workflow_id}/execute", tags=["Workflows"])
async def trigger_workflow_run(workflow_id: str, body: Optional[Dict[str, Any]] = None, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.workflow_engine import workflow_engine
    payload = body or {}
    run = await workflow_engine.execute_workflow(workflow_id, payload)
    return {"status": "success", "run": run.dict()}


@app.get("/api/v2/workflows/{workflow_id}/runs", tags=["Workflows"])
async def list_workflow_run_histories(workflow_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.workflow_engine import workflow_engine
    runs = workflow_engine.list_runs(workflow_id)
    return {"runs": [r.dict() for r in runs]}


@app.post("/api/v2/workflows/keys", tags=["Workflows"])
async def store_integration_api_key(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    provider = body.get("provider")
    value = body.get("value")
    if not provider or not value:
        raise HTTPException(status_code=400, detail="provider and value are required.")
        
    from services.manager.workflow_engine import workflow_engine
    workflow_engine.store_api_key(claims["sub"], provider, value)
    return {"status": "success", "message": f"API key for {provider} successfully encrypted and saved."}


@app.get("/api/v2/workflows/keys/{provider}", tags=["Workflows"])
async def verify_integration_api_key_presence(provider: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.workflow_engine import workflow_engine
    key = workflow_engine.get_api_key(claims["sub"], provider)
    return {"provider": provider, "has_key": key is not None}


# ── SaaS Knowledge Base & RAG Endpoints ─────────────────────────────

@app.post("/api/v2/knowledge/upload", tags=["Knowledge"])
async def upload_knowledge_document(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    title = body.get("title")
    content = body.get("content")
    if not title or not content:
        raise HTTPException(status_code=400, detail="title and content are required.")
        
    from services.memory.rag_service import rag_service
    doc = rag_service.index_document(title, content)
    return {"status": "success", "document": doc.dict()}


@app.post("/api/v2/knowledge/scrape", tags=["Knowledge"])
async def scrape_and_index_url_resource(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    url = body.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="url is required.")
        
    from services.memory.rag_service import rag_service
    doc = rag_service.scrape_and_index_url(url)
    return {"status": "success", "document": doc.dict()}


@app.post("/api/v2/knowledge/search", tags=["Knowledge"])
async def semantic_search_query(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    query = body.get("query")
    if not query:
        raise HTTPException(status_code=400, detail="query is required.")
        
    from services.memory.rag_service import rag_service
    matches = rag_service.semantic_search(query, top_k=body.get("top_k", 3))
    return {"query": query, "matches": matches}


@app.get("/api/v2/knowledge/documents", tags=["Knowledge"])
async def list_knowledge_documents(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.memory.rag_service import rag_service
    docs = rag_service.list_documents()
    return {"documents": [d.dict() for d in docs]}


@app.delete("/api/v2/knowledge/documents/{doc_id}", tags=["Knowledge"])
async def delete_knowledge_document(doc_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.memory.rag_service import rag_service
    success = rag_service.delete_document(doc_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.")
    return {"status": "success", "message": "Document removed from index."}


# ── AI Orchestrator Collaborative Planning Endpoints ───────────────

@app.post("/api/v2/manager/plan", tags=["Orchestration"])
async def orchestrate_multi_agent_collaboration(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    query = body.get("query")
    if not query:
        raise HTTPException(status_code=400, detail="query is required.")
        
    from services.manager.orchestrator import manager_service
    res = await manager_service.plan_and_execute_collaborative_task(query)
    return {"status": "success", "plan_data": res}


# ── SaaS YouTube Automation Endpoints ───────────────────────────────

@app.get("/api/v2/youtube/channels", tags=["YouTube"])
async def list_connected_youtube_channels(workspace_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.youtube_service import youtube_service
    chans = youtube_service.list_channels(workspace_id)
    return {"channels": [c.dict() for c in chans]}


@app.post("/api/v2/youtube/channels", tags=["YouTube"])
async def connect_youtube_channel_oauth(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    workspace_id = body.get("workspace_id")
    title = body.get("title")
    if not workspace_id or not title:
        raise HTTPException(status_code=400, detail="workspace_id and title are required.")
        
    from services.manager.youtube_service import youtube_service
    chan = youtube_service.connect_channel(workspace_id, title)
    
    # Audit log entry
    from services.auth.audit_service import audit_service
    audit_service.log_event(
        action=f"CHANNEL_CONNECTED_{title.upper().replace(' ', '_')}",
        user_id=claims.get("sub"),
        status="SUCCESS"
    )
    return {"status": "success", "channel": chan.dict()}


@app.get("/api/v2/youtube/videos", tags=["YouTube"])
async def list_youtube_video_projects(channel_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.youtube_service import youtube_service
    vids = youtube_service.list_video_projects(channel_id)
    return {"videos": [v.dict() for v in vids]}


@app.post("/api/v2/youtube/videos", tags=["YouTube"])
async def create_youtube_video_project(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    channel_id = body.get("channel_id")
    title = body.get("title")
    idea = body.get("idea", "")
    if not channel_id or not title:
        raise HTTPException(status_code=400, detail="channel_id and title are required.")
        
    from services.manager.youtube_service import youtube_service
    vid = youtube_service.create_video_project(channel_id, title, idea)
    return {"status": "success", "video": vid.dict()}


@app.post("/api/v2/youtube/videos/{video_id}/generate", tags=["YouTube"])
async def generate_youtube_studio_assets(video_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.youtube_service import youtube_service
    vid = await youtube_service.generate_video_assets(video_id)
    if not vid:
        raise HTTPException(status_code=404, detail=f"Video project '{video_id}' not found.")
    return {"status": "success", "video": vid.dict()}


@app.post("/api/v2/youtube/videos/{video_id}/schedule", tags=["YouTube"])
async def schedule_youtube_video_upload(video_id: str, body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    scheduled_time = body.get("scheduled_time")
    if not scheduled_time:
        raise HTTPException(status_code=400, detail="scheduled_time is required.")
        
    from services.manager.youtube_service import youtube_service
    vid = youtube_service.schedule_video_upload(video_id, scheduled_time)
    if not vid:
        raise HTTPException(status_code=404, detail=f"Video project '{video_id}' not found.")
    return {"status": "success", "video": vid.dict()}


@app.get("/api/v2/youtube/analytics", tags=["YouTube"])
async def get_youtube_channel_analytics(channel_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.youtube_service import youtube_service
    data = youtube_service.get_analytics_summary(channel_id)
    return {"analytics": data}


@app.post("/api/v2/youtube/publish-cron", tags=["YouTube"])
async def trigger_youtube_publishing_cron(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.manager.youtube_service import youtube_service
    count = youtube_service.publish_scheduled_videos()
    return {"status": "success", "published_count": count}


# ── Enterprise Admin & Launch Endpoints ─────────────────────────────

@app.get("/api/v2/admin/audit-logs", tags=["Admin"])
async def list_security_audit_logs(limit: int = 50, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.auth.audit_service import audit_service
    logs = audit_service.list_logs(limit)
    return {"audit_logs": [log.dict() for log in logs]}


@app.get("/api/v2/admin/sso", tags=["Admin"])
async def get_sso_workspace_config(workspace_id: str, claims: Dict[str, Any] = Depends(get_authenticated_user)):
    from services.auth.audit_service import audit_service
    config = audit_service.get_sso_config(workspace_id)
    return {"sso_config": config.dict() if config else None}


@app.post("/api/v2/admin/sso", tags=["Admin"])
async def configure_sso_workspace(body: Dict[str, Any], claims: Dict[str, Any] = Depends(get_authenticated_user)):
    workspace_id = body.get("workspace_id")
    provider_name = body.get("provider_name")
    client_id = body.get("client_id")
    client_secret = body.get("client_secret")
    tenant_id = body.get("tenant_id")
    metadata_url = body.get("metadata_url")
    if not workspace_id or not provider_name or not client_id or not client_secret:
        raise HTTPException(status_code=400, detail="workspace_id, provider_name, client_id, and client_secret are required.")
        
    from services.auth.audit_service import audit_service
    config = audit_service.save_sso_config(
        workspace_id=workspace_id,
        provider_name=provider_name,
        client_id=client_id,
        client_secret=client_secret,
        tenant_id=tenant_id,
        metadata_url=metadata_url
    )
    audit_service.log_event(
        action=f"SSO_CONFIGURED_{provider_name.upper()}",
        user_id=claims.get("sub"),
        status="SUCCESS"
    )
    return {"status": "success", "sso_config": config.dict()}


@app.get("/api/v2/admin/sla", tags=["Admin"])
async def get_sla_monitoring_metrics(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    # Mock SLA analytics telemetry
    import random
    return {
        "sla_metrics": {
            "uptime_percentage": 99.98,
            "availability_status": "EXCELLENT",
            "active_container_nodes": 4,
            "avg_response_time_ms": round(random.uniform(42.5, 95.0), 1),
            "error_rate_percentage": 0.02,
            "system_load_cpu": round(random.uniform(5.0, 22.0), 1),
            "system_load_mem_mb": random.randint(310, 480)
        }
    }


@app.post("/api/v2/admin/backup", tags=["Admin"])
async def trigger_manual_db_backup(claims: Dict[str, Any] = Depends(get_authenticated_user)):
    import time
    from services.auth.audit_service import audit_service
    backup_file = f"data/backups/aios_backup_{int(time.time())}.tar.gz"
    
    success = audit_service.create_database_backup(backup_file)
    if not success:
        audit_service.log_event(
            action="DB_BACKUP_FAILED",
            user_id=claims.get("sub"),
            status="FAILED"
        )
        raise HTTPException(status_code=500, detail="Backup zip compression failed.")
        
    # Log success
    audit_service.log_event(
        action="DB_BACKUP_COMPLETED",
        user_id=claims.get("sub"),
        status="SUCCESS"
    )
    return {"status": "success", "backup_filepath": backup_file, "message": "Simulated backup tarball uploaded onto S3 production bucket."}


# ── AIOS V3 VOICE-FIRST ENDPOINTS (JARVIS ENGINE) ───────────────────────────

@app.post("/api/v3/voice/process", tags=["Jarvis V3"])
async def process_vocal_command(body: Dict[str, Any]):
    phrase = body.get("phrase", "").strip()
    if not phrase:
        raise HTTPException(status_code=400, detail="Vocal phrase query is required.")

    from services.voice.voice_engine import voice_engine
    from services.voice.intent_router import intent_router
    from services.manager.jarvis import jarvis_engine
    from services.memory.vector_store import vector_store

    # 1. Wake word verification
    wake_detected = voice_engine.detect_wake_word(phrase)
    
    # 2. Extract clean instruction
    clean_command = phrase.lower().replace("jarvis", "").strip()

    # 3. Intent Routing
    routing = intent_router.classify_intent(clean_command)

    # 4. Dispatch Task Execution through Jarvis Engine
    execution_result = await jarvis_engine.execute_chained_query(clean_command)

    # 5. Log context into SQLite similarity store
    vector_store.upsert_document(
        doc_id=f"voice-{uuid.uuid4().hex[:6]}",
        content=phrase,
        metadata={"intent": routing["intent"], "status": execution_result["status"]}
    )

    # 6. Synthesize TTS response
    tts_synthesis = voice_engine.text_to_speech(execution_result["voice_confirmation"])

    return {
        "wake_word_detected": wake_detected,
        "clean_command": clean_command,
        "intent": routing["intent"],
        "target_agent": routing["target_agent"],
        "execution_result": execution_result,
        "voice_synthesis": tts_synthesis
    }


@app.post("/api/v3/system/desktop", tags=["Jarvis V3"])
async def process_desktop_system_actions(body: Dict[str, Any]):
    action = body.get("action")
    level = body.get("level")

    from services.system.desktop_control import desktop_control

    if action == "volume":
        if level is None:
            raise HTTPException(status_code=400, detail="Volume level must be specified.")
        return desktop_control.adjust_volume(int(level))
    elif action == "brightness":
        if level is None:
            raise HTTPException(status_code=400, detail="Brightness level must be specified.")
        return desktop_control.adjust_brightness(int(level))
    elif action == "screenshot":
        return desktop_control.take_screenshot()
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported system action: '{action}'")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("services.api.main:app", host="0.0.0.0", port=8000, reload=True)
