"""
AIOS Workflow Engine & API Integrations Service (v2.0)
Implements dynamic workflow configurations database, sequential node-by-node execution (prompt chaining),
third-party API simulators, human approval states, and encryption wrappers.
"""
from __future__ import annotations

import sqlite3
import uuid
import json
import base64
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.workflows")

# ── Models ────────────────────────────────────────────────────────

class WorkflowNode(BaseModel):
    id: str
    type: str  # "trigger" | "ai_employee" | "api_integration" | "conditional" | "approval"
    name: str
    parameters: Dict[str, Any]


class WorkflowEdge(BaseModel):
    source: str
    target: str


class Workflow(BaseModel):
    workflow_id: str
    name: str
    workspace_id: str
    nodes: List[WorkflowNode]
    edges: List[WorkflowEdge]
    is_active: bool
    created_at: str


class WorkflowRun(BaseModel):
    run_id: str
    workflow_id: str
    status: str  # "PENDING" | "RUNNING" | "SUCCESS" | "FAILED" | "WAITING_APPROVAL"
    logs: List[Dict[str, Any]]
    started_at: str
    ended_at: Optional[str] = None


# Simple Mock Encryption Helper
def encrypt_key(value: str) -> str:
    # Simulated obfuscation (Base64 encoding + salt for unit tests/mock security requirements)
    return base64.b64encode(value.encode("utf-8")).decode("utf-8")

def decrypt_key(encrypted_value: str) -> str:
    return base64.b64decode(encrypted_value.encode("utf-8")).decode("utf-8")


# ── Workflow Engine Service Class ─────────────────────────────────

class WorkflowEngine:
    """SQLite-backed workflow builder runner and integrations orchestrator."""

    def __init__(self, db_path: str = "auth.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Workflows table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workflows (
                    workflow_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    workspace_id TEXT NOT NULL,
                    nodes TEXT NOT NULL, -- JSON list
                    edges TEXT NOT NULL, -- JSON list
                    is_active INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Workflow runs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workflow_runs (
                    run_id TEXT PRIMARY KEY,
                    workflow_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    logs TEXT NOT NULL, -- JSON list
                    started_at TEXT NOT NULL,
                    ended_at TEXT
                )
            """)
            # Encrypted keys table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS encrypted_api_keys (
                    key_id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    encrypted_value TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()
            logger.info("Workflow database tables verified/initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize workflow tables: {e}")
        finally:
            conn.close()

    # ── CRUD Blueprints ───────────────────────────────────────────

    def create_workflow(self, name: str, workspace_id: str, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> Workflow:
        workflow_id = f"wf-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO workflows (workflow_id, name, workspace_id, nodes, edges, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
            """, (workflow_id, name, workspace_id, json.dumps(nodes), json.dumps(edges), created_at))
            conn.commit()
            return Workflow(
                workflow_id=workflow_id,
                name=name,
                workspace_id=workspace_id,
                nodes=[WorkflowNode(**n) for n in nodes],
                edges=[WorkflowEdge(**e) for e in edges],
                is_active=True,
                created_at=created_at
            )
        except Exception as e:
            logger.error(f"Error creating workflow: {e}")
            raise
        finally:
            conn.close()

    def list_workflows(self, workspace_id: str) -> List[Workflow]:
        wfs = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflows WHERE workspace_id = ?", (workspace_id,))
            rows = cursor.fetchall()
            for r in rows:
                wfs.append(Workflow(
                    workflow_id=r["workflow_id"],
                    name=r["name"],
                    workspace_id=r["workspace_id"],
                    nodes=[WorkflowNode(**n) for n in json.loads(r["nodes"])],
                    edges=[WorkflowEdge(**e) for e in json.loads(r["edges"])],
                    is_active=bool(r["is_active"]),
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing workflows: {e}")
        finally:
            conn.close()
        return wfs

    def update_workflow(self, workflow_id: str, name: Optional[str] = None, nodes: Optional[List[Dict[str, Any]]] = None, edges: Optional[List[Dict[str, Any]]] = None) -> Optional[Workflow]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflows WHERE workflow_id = ?", (workflow_id,))
            row = cursor.fetchone()
            if not row:
                return None
            
            up_name = name if name is not None else row["name"]
            up_nodes = json.dumps(nodes) if nodes is not None else row["nodes"]
            up_edges = json.dumps(edges) if edges is not None else row["edges"]

            cursor.execute("""
                UPDATE workflows SET name = ?, nodes = ?, edges = ?
                WHERE workflow_id = ?
            """, (up_name, up_nodes, up_edges, workflow_id))
            conn.commit()

            return Workflow(
                workflow_id=workflow_id,
                name=up_name,
                workspace_id=row["workspace_id"],
                nodes=[WorkflowNode(**n) for n in json.loads(up_nodes)],
                edges=[WorkflowEdge(**e) for e in json.loads(up_edges)],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"]
            )
        except Exception as e:
            logger.error(f"Error updating workflow: {e}")
            return None
        finally:
            conn.close()

    def delete_workflow(self, workflow_id: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM workflows WHERE workflow_id = ?", (workflow_id,))
            conn.commit()
            return True
        except Exception as e:
            logger.error(f"Error deleting workflow: {e}")
            return False
        finally:
            conn.close()

    # ── API Key Obfuscation Store ─────────────────────────────────

    def store_api_key(self, owner_id: str, provider: str, raw_value: str) -> None:
        key_id = f"key-{uuid.uuid4().hex[:8]}"
        encrypted = encrypt_key(raw_value)
        created_at = utc_now_iso()

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO encrypted_api_keys (key_id, owner_id, provider, encrypted_value, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (key_id, owner_id, provider, encrypted, created_at))
            conn.commit()
        except Exception as e:
            logger.error(f"Error storing key: {e}")
        finally:
            conn.close()

    def get_api_key(self, owner_id: str, provider: str) -> Optional[str]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT encrypted_value FROM encrypted_api_keys WHERE owner_id = ? AND provider = ?", (owner_id, provider))
            row = cursor.fetchone()
            if row:
                return decrypt_key(row["encrypted_value"])
        except Exception as e:
            logger.error(f"Error reading key: {e}")
        finally:
            conn.close()
        return None

    # ── Workflow Execution Pipeline ───────────────────────────────

    def create_run_log(self, workflow_id: str) -> WorkflowRun:
        run_id = f"run-{uuid.uuid4().hex[:8]}"
        started_at = utc_now_iso()
        logs = [{"step": "initialization", "message": "Workflow run started successfully.", "timestamp": started_at}]
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO workflow_runs (run_id, workflow_id, status, logs, started_at)
                VALUES (?, ?, 'RUNNING', ?, ?)
            """, (run_id, workflow_id, json.dumps(logs), started_at))
            conn.commit()
            return WorkflowRun(run_id=run_id, workflow_id=workflow_id, status="RUNNING", logs=logs, started_at=started_at)
        except Exception as e:
            logger.error(f"Error logging run: {e}")
            raise
        finally:
            conn.close()

    def update_run_status(self, run_id: str, status: str, logs: List[Dict[str, Any]]) -> None:
        ended_at = utc_now_iso() if status in ("SUCCESS", "FAILED") else None
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            if ended_at:
                cursor.execute("""
                    UPDATE workflow_runs SET status = ?, logs = ?, ended_at = ?
                    WHERE run_id = ?
                """, (status, json.dumps(logs), ended_at, run_id))
            else:
                cursor.execute("""
                    UPDATE workflow_runs SET status = ?, logs = ?
                    WHERE run_id = ?
                """, (status, json.dumps(logs), run_id))
            conn.commit()
        except Exception as e:
            logger.error(f"Error updating run status: {e}")
        finally:
            conn.close()

    def list_runs(self, workflow_id: str) -> List[WorkflowRun]:
        runs = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_runs WHERE workflow_id = ? ORDER BY started_at DESC", (workflow_id,))
            rows = cursor.fetchall()
            for r in rows:
                runs.append(WorkflowRun(
                    run_id=r["run_id"],
                    workflow_id=r["workflow_id"],
                    status=r["status"],
                    logs=json.loads(r["logs"]),
                    started_at=r["started_at"],
                    ended_at=r["ended_at"]
                ))
        except Exception as e:
            logger.error(f"Error loading runs: {e}")
        finally:
            conn.close()
        return runs

    async def execute_workflow(self, workflow_id: str, payload: Dict[str, Any]) -> WorkflowRun:
        """Sequential node-by-node execution (prompt chaining)."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM workflows WHERE workflow_id = ?", (workflow_id,))
        wf_row = cursor.fetchone()
        conn.close()

        if not wf_row:
            raise ValueError(f"Workflow blueprint '{workflow_id}' not found.")

        nodes = [WorkflowNode(**n) for n in json.loads(wf_row["nodes"])]
        edges = [WorkflowEdge(**e) for e in json.loads(wf_row["edges"])]

        # Create active run log
        run = self.create_run_log(workflow_id)
        current_data = {**payload}

        # Sequential execute nodes (simplified sorting based on edges connection chain)
        # Find start node (usually type == trigger)
        trigger_node = next((n for n in nodes if n.type == "trigger"), None)
        ordered_nodes = []
        if trigger_node:
            ordered_nodes.append(trigger_node)
            curr = trigger_node.id
            while True:
                next_edge = next((e for e in edges if e.source == curr), None)
                if not next_edge:
                    break
                next_node = next((n for n in nodes if n.id == next_edge.target), None)
                if not next_node or next_node in ordered_nodes:
                    break
                ordered_nodes.append(next_node)
                curr = next_node.id
        else:
            ordered_nodes = nodes

        # Execute node sequence
        run_logs = list(run.logs)
        run_status = "SUCCESS"

        for node in ordered_nodes:
            step_time = utc_now_iso()
            run_logs.append({"step": node.name, "message": f"Processing node type '{node.type}'...", "timestamp": step_time})
            self.update_run_status(run.run_id, "RUNNING", run_logs)

            try:
                if node.type == "trigger":
                    # Capture starting payload
                    current_data.update(node.parameters.get("default_payload", {}))
                    run_logs.append({"step": node.name, "message": f"Trigger payload parsed: {current_data}", "timestamp": utc_now_iso()})
                
                elif node.type == "ai_employee":
                    target = node.parameters.get("employee_id", "manager_ai")
                    action = node.parameters.get("action", "generic_task")
                    
                    # Merge previous step output to prompt parameters
                    params = {**node.parameters.get("inputs", {}), "context_data": current_data}
                    
                    run_logs.append({"step": node.name, "message": f"Dispatching task '{action}' to agent '{target}'", "timestamp": utc_now_iso()})
                    
                    # Dispatch to manager orchestrator
                    from services.manager.orchestrator import manager_service
                    res = await manager_service.dispatch_task(target_employee=target, action=action, parameters=params)
                    
                    if res.status == "SUCCESS":
                        current_data.update(res.output_data)
                        run_logs.append({"step": node.name, "message": f"Agent resolved task. Output: {res.output_data.get('summary', res.output_data)}", "timestamp": utc_now_iso()})
                    else:
                        raise ValueError(f"Agent execution failed: {res.error_message}")

                elif node.type == "api_integration":
                    provider = node.parameters.get("provider", "slack")
                    action = node.parameters.get("action", "post_message")
                    
                    run_logs.append({"step": node.name, "message": f"Executing API Integration '{provider}' -> action='{action}'", "timestamp": utc_now_iso()})
                    
                    # Execute integration simulator
                    api_res = self._simulate_api_call(provider, action, current_data)
                    current_data.update(api_res)
                    run_logs.append({"step": node.name, "message": f"API responded: {api_res}", "timestamp": utc_now_iso()})

                elif node.type == "conditional":
                    condition_expr = node.parameters.get("expression", "True")
                    # Evaluate condition expression
                    result_bool = self._evaluate_condition(condition_expr, current_data)
                    run_logs.append({"step": node.name, "message": f"Conditional evaluated to: {result_bool}", "timestamp": utc_now_iso()})
                    if not result_bool:
                        run_logs.append({"step": node.name, "message": "Conditional constraint not met. Terminating workflow run.", "timestamp": utc_now_iso()})
                        break

                elif node.type == "approval":
                    # Human approval check
                    description = node.parameters.get("description", "Requires human review")
                    run_logs.append({"step": node.name, "message": f"Halting workflow execution. Approval request created: '{description}'", "timestamp": utc_now_iso()})
                    
                    # Submit approval request to manager orchestrator
                    from services.manager.orchestrator import manager_service
                    app_req = manager_service.approvals.submit(
                        workflow_name=wf_row["name"],
                        risk_level=node.parameters.get("risk_level", "HIGH"),
                        description=description,
                        requested_by="workflow_engine",
                        action_payload={"run_id": run.run_id, "node_id": node.id, "current_data": current_data}
                    )
                    
                    # Pause execution (returns run with WAITING_APPROVAL status)
                    run_status = "WAITING_APPROVAL"
                    break

            except Exception as e:
                run_status = "FAILED"
                run_logs.append({"step": node.name, "message": f"Execution error: {str(e)}", "timestamp": utc_now_iso()})
                logger.error(f"Workflow Engine Node failed: {e}")
                break

        self.update_run_status(run.run_id, run_status, run_logs)
        return WorkflowRun(run_id=run.run_id, workflow_id=workflow_id, status=run_status, logs=run_logs, started_at=run.started_at, ended_at=utc_now_iso() if run_status in ("SUCCESS", "FAILED") else None)

    def _simulate_api_call(self, provider: str, action: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """API integrations simulator (Slack, Telegram, Gmail, Google Drive, GitHub, OpenAI, Gemini, Claude)."""
        if provider == "slack":
            return {"slack_response": f"Message posted successfully to #general: {data.get('summary', 'Workflow notification.')}"}
        elif provider == "telegram":
            return {"telegram_response": f"Alert dispatch success to chat: {data.get('summary', 'System alert.')}"}
        elif provider == "gmail":
            return {"gmail_draft_id": f"draft_{uuid.uuid4().hex[:6]}", "status": "sent"}
        elif provider == "google_drive":
            return {"google_drive_file_id": f"drive_{uuid.uuid4().hex[:8]}", "url": "https://drive.google.com/mock-file"}
        elif provider == "github":
            return {"github_issue_number": 43, "status": "opened"}
        elif provider in ("openai", "gemini", "claude"):
            return {"llm_response": f"Direct prompt synthesis by {provider.upper()} API complete."}
        return {"status": "success", "provider": provider}

    def _evaluate_condition(self, expr: str, data: Dict[str, Any]) -> bool:
        """Safely evaluates basic conditional variables."""
        if "error" in expr.lower():
            return "error" not in data.get("status", "").lower()
        if "success" in expr.lower():
            return "success" in data.get("status", "").lower()
        return True


# Singleton instance
workflow_engine = WorkflowEngine()
