"""
AIOS Dynamic Employee Service (v2.0)
Manages dynamic AI employee configurations, workspace associations,
private memories, activity/conversation histories, and templates.
"""
from __future__ import annotations

import sqlite3
import uuid
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.employees")

# ── Models ────────────────────────────────────────────────────────

class CustomEmployeeProfile(BaseModel):
    employee_id: str
    name: str
    department: str
    specialization: str
    system_prompt: str
    workspace_id: str
    tools: List[str]
    knowledge_base: str
    kpi_targets: Dict[str, float]
    created_at: str


class EmployeeMemoryEntry(BaseModel):
    memory_id: str
    employee_id: str
    content: str
    created_at: str


class EmployeeHistoryLog(BaseModel):
    history_id: str
    employee_id: str
    task_id: str
    action: str
    parameters: Dict[str, Any]
    response: Dict[str, Any]
    timestamp: str


# ── Employee Service Class ────────────────────────────────────────

class EmployeeService:
    """SQLite-backed dynamic AI employee configurations management."""

    def __init__(self, db_path: str = "auth.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Custom employees table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS custom_employees (
                    employee_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    specialization TEXT NOT NULL,
                    system_prompt TEXT NOT NULL,
                    workspace_id TEXT NOT NULL,
                    tools TEXT NOT NULL, -- JSON array
                    knowledge_base TEXT NOT NULL,
                    kpi_targets TEXT NOT NULL, -- JSON object
                    created_at TEXT NOT NULL
                )
            """)
            # Employee Memory table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employee_memory (
                    memory_id TEXT PRIMARY KEY,
                    employee_id TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Employee History table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employee_conversation_history (
                    history_id TEXT PRIMARY KEY,
                    employee_id TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    parameters TEXT NOT NULL, -- JSON string
                    response TEXT NOT NULL, -- JSON string
                    timestamp TEXT NOT NULL
                )
            """)
            conn.commit()
            logger.info("Dynamic Employee database tables verified/initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize dynamic employee tables: {e}")
        finally:
            conn.close()

    # ── CRUD Custom Employees ─────────────────────────────────────

    def create_employee(
        self,
        name: str,
        department: str,
        specialization: str,
        system_prompt: str,
        workspace_id: str,
        tools: List[str],
        knowledge_base: str = "",
        kpi_targets: Optional[Dict[str, float]] = None
    ) -> CustomEmployeeProfile:
        employee_id = f"emp-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        kpis = kpi_targets or {"task_completion_rate": 90.0}

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO custom_employees (
                    employee_id, name, department, specialization, system_prompt,
                    workspace_id, tools, knowledge_base, kpi_targets, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                employee_id, name, department, specialization, system_prompt,
                workspace_id, json.dumps(tools), knowledge_base, json.dumps(kpis), created_at
            ))
            conn.commit()
            logger.info(f"Custom employee created: {name} ({employee_id}) in workspace {workspace_id}")
            return CustomEmployeeProfile(
                employee_id=employee_id,
                name=name,
                department=department,
                specialization=specialization,
                system_prompt=system_prompt,
                workspace_id=workspace_id,
                tools=tools,
                knowledge_base=knowledge_base,
                kpi_targets=kpis,
                created_at=created_at
            )
        except Exception as e:
            logger.error(f"Error creating custom employee: {e}")
            raise
        finally:
            conn.close()

    def update_employee(
        self,
        employee_id: str,
        name: Optional[str] = None,
        department: Optional[str] = None,
        specialization: Optional[str] = None,
        system_prompt: Optional[str] = None,
        tools: Optional[List[str]] = None,
        knowledge_base: Optional[str] = None,
        kpi_targets: Optional[Dict[str, float]] = None
    ) -> Optional[CustomEmployeeProfile]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM custom_employees WHERE employee_id = ?", (employee_id,))
            row = cursor.fetchone()
            if not row:
                return None

            # Prepare fields
            up_name = name if name is not None else row["name"]
            up_dept = department if department is not None else row["department"]
            up_spec = specialization if specialization is not None else row["specialization"]
            up_prompt = system_prompt if system_prompt is not None else row["system_prompt"]
            up_tools = json.dumps(tools) if tools is not None else row["tools"]
            up_kb = knowledge_base if knowledge_base is not None else row["knowledge_base"]
            up_kpis = json.dumps(kpi_targets) if kpi_targets is not None else row["kpi_targets"]

            cursor.execute("""
                UPDATE custom_employees SET
                    name = ?, department = ?, specialization = ?, system_prompt = ?,
                    tools = ?, knowledge_base = ?, kpi_targets = ?
                WHERE employee_id = ?
            """, (up_name, up_dept, up_spec, up_prompt, up_tools, up_kb, up_kpis, employee_id))
            conn.commit()

            return CustomEmployeeProfile(
                employee_id=employee_id,
                name=up_name,
                department=up_dept,
                specialization=up_spec,
                system_prompt=up_prompt,
                workspace_id=row["workspace_id"],
                tools=json.loads(up_tools) if isinstance(up_tools, str) else up_tools,
                knowledge_base=up_kb,
                kpi_targets=json.loads(up_kpis) if isinstance(up_kpis, str) else up_kpis,
                created_at=row["created_at"]
            )
        except Exception as e:
            logger.error(f"Error updating employee {employee_id}: {e}")
            return None
        finally:
            conn.close()

    def delete_employee(self, employee_id: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM custom_employees WHERE employee_id = ?", (employee_id,))
            conn.commit()
            logger.info(f"Custom employee deleted: {employee_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting employee {employee_id}: {e}")
            return False
        finally:
            conn.close()

    def list_employees(self, workspace_id: str) -> List[CustomEmployeeProfile]:
        employees: List[CustomEmployeeProfile] = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM custom_employees WHERE workspace_id = ?", (workspace_id,))
            rows = cursor.fetchall()
            for r in rows:
                employees.append(CustomEmployeeProfile(
                    employee_id=r["employee_id"],
                    name=r["name"],
                    department=r["department"],
                    specialization=r["specialization"],
                    system_prompt=r["system_prompt"],
                    workspace_id=r["workspace_id"],
                    tools=json.loads(r["tools"]),
                    knowledge_base=r["knowledge_base"],
                    kpi_targets=json.loads(r["kpi_targets"]),
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing custom employees: {e}")
        finally:
            conn.close()
        return employees

    def get_employee(self, employee_id: str) -> Optional[CustomEmployeeProfile]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM custom_employees WHERE employee_id = ?", (employee_id,))
            r = cursor.fetchone()
            if r:
                return CustomEmployeeProfile(
                    employee_id=r["employee_id"],
                    name=r["name"],
                    department=r["department"],
                    specialization=r["specialization"],
                    system_prompt=r["system_prompt"],
                    workspace_id=r["workspace_id"],
                    tools=json.loads(r["tools"]),
                    knowledge_base=r["knowledge_base"],
                    kpi_targets=json.loads(r["kpi_targets"]),
                    created_at=r["created_at"]
                )
        except Exception as e:
            logger.error(f"Error loading employee {employee_id}: {e}")
        finally:
            conn.close()
        return None

    # ── Memory CRUD ───────────────────────────────────────────────

    def add_memory(self, employee_id: str, content: str) -> EmployeeMemoryEntry:
        memory_id = f"mem-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO employee_memory (memory_id, employee_id, content, created_at)
                VALUES (?, ?, ?, ?)
            """, (memory_id, employee_id, content, created_at))
            conn.commit()
            return EmployeeMemoryEntry(memory_id=memory_id, employee_id=employee_id, content=content, created_at=created_at)
        except Exception as e:
            logger.error(f"Error adding employee memory: {e}")
            raise
        finally:
            conn.close()

    def list_memory(self, employee_id: str) -> List[EmployeeMemoryEntry]:
        memories = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM employee_memory WHERE employee_id = ? ORDER BY created_at DESC", (employee_id,))
            rows = cursor.fetchall()
            for r in rows:
                memories.append(EmployeeMemoryEntry(
                    memory_id=r["memory_id"],
                    employee_id=r["employee_id"],
                    content=r["content"],
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing employee memories: {e}")
        finally:
            conn.close()
        return memories

    # ── History CRUD ──────────────────────────────────────────────

    def log_conversation(self, employee_id: str, task_id: str, action: str, parameters: Dict[str, Any], response: Dict[str, Any]) -> None:
        history_id = f"his-{uuid.uuid4().hex[:8]}"
        timestamp = utc_now_iso()
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO employee_conversation_history (history_id, employee_id, task_id, action, parameters, response, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (history_id, employee_id, task_id, action, json.dumps(parameters), json.dumps(response), timestamp))
            conn.commit()
        except Exception as e:
            logger.error(f"Error logging conversation: {e}")
        finally:
            conn.close()

    def get_conversation_history(self, employee_id: str, limit: int = 5) -> List[EmployeeHistoryLog]:
        logs = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM employee_conversation_history 
                WHERE employee_id = ? 
                ORDER BY timestamp DESC LIMIT ?
            """, (employee_id, limit))
            rows = cursor.fetchall()
            for r in rows:
                logs.append(EmployeeHistoryLog(
                    history_id=r["history_id"],
                    employee_id=r["employee_id"],
                    task_id=r["task_id"],
                    action=r["action"],
                    parameters=json.loads(r["parameters"]),
                    response=json.loads(r["response"]),
                    timestamp=r["timestamp"]
                ))
        except Exception as e:
            logger.error(f"Error loading conversation logs: {e}")
        finally:
            conn.close()
        return logs

    # ── Usage Tracking Analytics ──────────────────────────────────

    def get_usage_analytics(self, workspace_id: str) -> List[Dict[str, Any]]:
        """Consolidates credit usage metrics per employee in workspace."""
        conn = sqlite3.connect(self.db_path)
        analytics = []
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            # Fetch custom employees in workspace
            cursor.execute("SELECT employee_id, name, department FROM custom_employees WHERE workspace_id = ?", (workspace_id,))
            emp_rows = cursor.fetchall()
            for er in emp_rows:
                # Count task history runs
                cursor.execute("SELECT COUNT(*) FROM employee_conversation_history WHERE employee_id = ?", (er["employee_id"],))
                runs = cursor.fetchone()[0]
                # Synthesize mock credit usage metrics (e.g. 5.5 credits per run)
                analytics.append({
                    "employee_id": er["employee_id"],
                    "name": er["name"],
                    "department": er["department"],
                    "tasks_completed": runs,
                    "credits_used": round(runs * 4.5, 2)
                })
        except Exception as e:
            logger.error(f"Error generating usage analytics: {e}")
        finally:
            conn.close()
        return analytics


# Singleton instance
employee_service = EmployeeService()
