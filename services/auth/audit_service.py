"""
AIOS Enterprise Audit Trails & Single Sign-On (SSO) Service (v2.0)
Implements SQLite security audit logs, Okta/AzureAD SSO configuration managers,
and Python-native gzip database backup zipping.
"""
from __future__ import annotations

import os
import sqlite3
import uuid
import base64
import tarfile
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.auth.audit")

# ── Models ────────────────────────────────────────────────────────

class AuditLogEntry(BaseModel):
    log_id: str
    user_id: Optional[str] = None
    action: str
    ip_address: Optional[str] = None
    status: str  # "SUCCESS" | "FAILED"
    created_at: str


class SSOConfig(BaseModel):
    config_id: str
    workspace_id: str
    provider_name: str  # "okta" | "azure_ad"
    client_id: str
    tenant_id: Optional[str] = None
    metadata_url: Optional[str] = None
    created_at: str


# ── Audit Service Class ───────────────────────────────────────────

class AuditService:
    """SQLite-backed security audit log tracker, SSO configuration engine, and backups controller."""

    def __init__(self, db_path: str = "auth.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Audit Logs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    log_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    action TEXT NOT NULL,
                    ip_address TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # SSO config
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sso_configurations (
                    config_id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    provider_name TEXT NOT NULL,
                    client_id TEXT NOT NULL,
                    client_secret_encrypted TEXT NOT NULL,
                    tenant_id TEXT,
                    metadata_url TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()
            logger.info("Audit log database tables verified/initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize audit tables: {e}")
        finally:
            conn.close()

    # ── Audit Log Trails ──────────────────────────────────────────

    def log_event(self, action: str, user_id: Optional[str] = None, ip_address: str = "127.0.0.1", status: str = "SUCCESS") -> AuditLogEntry:
        log_id = f"aud-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_logs (log_id, user_id, action, ip_address, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (log_id, user_id, action, ip_address, status, created_at))
            conn.commit()
            return AuditLogEntry(log_id=log_id, user_id=user_id, action=action, ip_address=ip_address, status=status, created_at=created_at)
        except Exception as e:
            logger.error(f"Error logging event: {e}")
            raise
        finally:
            conn.close()

    def list_logs(self, limit: int = 50) -> List[AuditLogEntry]:
        logs = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,))
            for r in cursor.fetchall():
                logs.append(AuditLogEntry(
                    log_id=r["log_id"],
                    user_id=r["user_id"],
                    action=r["action"],
                    ip_address=r["ip_address"],
                    status=r["status"],
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing logs: {e}")
        finally:
            conn.close()
        return logs

    # ── Single Sign-On (SSO) Provisioning ─────────────────────────

    def save_sso_config(self, workspace_id: str, provider_name: str, client_id: str, client_secret: str, tenant_id: Optional[str] = None, metadata_url: Optional[str] = None) -> SSOConfig:
        config_id = f"sso-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        
        # Simple simulated credential encryption
        encrypted_secret = base64.b64encode(client_secret.encode("utf-8")).decode("utf-8")

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO sso_configurations (config_id, workspace_id, provider_name, client_id, client_secret_encrypted, tenant_id, metadata_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (config_id, workspace_id, provider_name, client_id, encrypted_secret, tenant_id, metadata_url, created_at))
            conn.commit()
            return SSOConfig(
                config_id=config_id,
                workspace_id=workspace_id,
                provider_name=provider_name,
                client_id=client_id,
                tenant_id=tenant_id,
                metadata_url=metadata_url,
                created_at=created_at
            )
        except Exception as e:
            logger.error(f"Error saving SSO config: {e}")
            raise
        finally:
            conn.close()

    def get_sso_config(self, workspace_id: str) -> Optional[SSOConfig]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sso_configurations WHERE workspace_id = ?", (workspace_id,))
            r = cursor.fetchone()
            if r:
                return SSOConfig(
                    config_id=r["config_id"],
                    workspace_id=r["workspace_id"],
                    provider_name=r["provider_name"],
                    client_id=r["client_id"],
                    tenant_id=r["tenant_id"],
                    metadata_url=r["metadata_url"],
                    created_at=r["created_at"]
                )
        except Exception as e:
            logger.error(f"Error loading SSO config: {e}")
        finally:
            conn.close()
        return None

    # ── Python-Native Tarball Database Backup ─────────────────────

    def create_database_backup(self, backup_filepath: str) -> bool:
        """Compresses active auth.db and memory.db SQLite files into a gzip tarball."""
        try:
            # Ensure folder exists
            dir_name = os.path.dirname(backup_filepath)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
                
            with tarfile.open(backup_filepath, "w:gz") as tar:
                # Add database files if they exist in current context
                for db in ["auth.db", "memory.db"]:
                    if os.path.exists(db):
                        tar.add(db)
            logger.info(f"Database compressed tarball backup generated successfully: {backup_filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to generate backup tarball: {e}")
            return False


# Singleton instance
audit_service = AuditService()
