"""
AIOS SaaS Operations Service (v2.0)
Implements workspaces, role-based memberships, billing, subscriptions,
checkout session mocks, and admin consolidation query metrics.
"""
from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.saas")

# ── Models ────────────────────────────────────────────────────────

class Workspace(BaseModel):
    workspace_id: str
    name: str
    type: str  # "personal" | "team"
    created_at: str


class WorkspaceMember(BaseModel):
    workspace_id: str
    user_id: str
    username: str
    role: str  # "owner" | "admin" | "member"
    joined_at: str


class Subscription(BaseModel):
    workspace_id: str
    plan: str  # "free" | "pro" | "enterprise"
    billing_cycle: str  # "monthly" | "yearly"
    status: str  # "active" | "canceled"
    expires_at: str


class Transaction(BaseModel):
    transaction_id: str
    user_id: str
    amount: float
    currency: str
    status: str  # "success" | "pending" | "failed"
    invoice_url: str
    created_at: str


# ── SaaS Service Class ────────────────────────────────────────────

class SaaSService:
    """SQLite-backed workspace and billing subscriptions data layer."""

    def __init__(self, db_path: str = "auth.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Workspaces table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workspaces (
                    workspace_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Workspace Members table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS members (
                    workspace_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    joined_at TEXT NOT NULL,
                    PRIMARY KEY (workspace_id, user_id)
                )
            """)
            # Workspace Invitations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS invitations (
                    invite_id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    email TEXT NOT NULL,
                    token TEXT UNIQUE NOT NULL,
                    role TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Subscriptions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS subscriptions (
                    workspace_id TEXT PRIMARY KEY,
                    plan TEXT NOT NULL,
                    billing_cycle TEXT NOT NULL,
                    status TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
            """)
            # Transactions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    amount REAL NOT NULL,
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL,
                    invoice_url TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # User Credits table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_credits (
                    user_id TEXT PRIMARY KEY,
                    credits_remaining REAL NOT NULL,
                    credits_total REAL NOT NULL
                )
            """)
            conn.commit()
            logger.info("SaaS Foundation database tables verified/initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize SaaS tables: {e}")
        finally:
            conn.close()

    # ── Workspace Methods ─────────────────────────────────────────

    def create_workspace(self, name: str, wtype: str, owner_id: str) -> Workspace:
        """Create a workspace and assign owner_id as Owner."""
        workspace_id = f"wsp-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # 1. Insert Workspace
            cursor.execute("""
                INSERT INTO workspaces (workspace_id, name, type, created_at)
                VALUES (?, ?, ?, ?)
            """, (workspace_id, name, wtype, created_at))
            
            # 2. Insert Owner Member
            cursor.execute("""
                INSERT INTO members (workspace_id, user_id, role, joined_at)
                VALUES (?, ?, 'owner', ?)
            """, (workspace_id, owner_id, created_at))
            
            # 3. Initialize Subscription (Free by default)
            expires_at = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
            cursor.execute("""
                INSERT OR IGNORE INTO subscriptions (workspace_id, plan, billing_cycle, status, expires_at)
                VALUES (?, 'free', 'monthly', 'active', ?)
            """, (workspace_id, expires_at))

            # 4. Initialize User credits (100 credits for free tier)
            cursor.execute("""
                INSERT OR IGNORE INTO user_credits (user_id, credits_remaining, credits_total)
                VALUES (?, 100.0, 100.0)
            """, (owner_id,))

            conn.commit()
            logger.info(f"Workspace created: {name} ({workspace_id}) by owner={owner_id}")
            return Workspace(workspace_id=workspace_id, name=name, type=wtype, created_at=created_at)
        except Exception as e:
            logger.error(f"Error creating workspace: {e}")
            raise
        finally:
            conn.close()

    def list_workspaces(self, user_id: str) -> List[Workspace]:
        """List all workspaces the user belongs to."""
        workspaces: List[Workspace] = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT w.* FROM workspaces w
                JOIN members m ON w.workspace_id = m.workspace_id
                WHERE m.user_id = ?
            """, (user_id,))
            rows = cursor.fetchall()
            for row in rows:
                workspaces.append(Workspace(
                    workspace_id=row["workspace_id"],
                    name=row["name"],
                    type=row["type"],
                    created_at=row["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing workspaces for {user_id}: {e}")
        finally:
            conn.close()
        return workspaces

    def add_workspace_member(self, workspace_id: str, user_id: str, role: str = "member") -> bool:
        """Add a member to a workspace."""
        joined_at = utc_now_iso()
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO members (workspace_id, user_id, role, joined_at)
                VALUES (?, ?, ?, ?)
            """, (workspace_id, user_id, role, joined_at))
            conn.commit()
            logger.info(f"Workspace member added: {user_id} joined {workspace_id} as {role}")
            return True
        except Exception as e:
            logger.error(f"Error adding workspace member: {e}")
            return False
        finally:
            conn.close()

    def remove_workspace_member(self, workspace_id: str, user_id: str) -> bool:
        """Remove a member from a workspace."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM members WHERE workspace_id = ? AND user_id = ?", (workspace_id, user_id))
            conn.commit()
            logger.info(f"Workspace member removed: {user_id} from {workspace_id}")
            return True
        except Exception as e:
            logger.error(f"Error removing workspace member: {e}")
            return False
        finally:
            conn.close()

    def get_workspace_members(self, workspace_id: str) -> List[WorkspaceMember]:
        """Get members of a workspace."""
        members: List[WorkspaceMember] = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT m.workspace_id, m.user_id, m.role, m.joined_at, u.username 
                FROM members m
                JOIN users u ON m.user_id = u.user_id
                WHERE m.workspace_id = ?
            """, (workspace_id,))
            rows = cursor.fetchall()
            for row in rows:
                members.append(WorkspaceMember(
                    workspace_id=row["workspace_id"],
                    user_id=row["user_id"],
                    username=row["username"],
                    role=row["role"],
                    joined_at=row["joined_at"]
                ))
        except Exception as e:
            logger.error(f"Error getting workspace members: {e}")
        finally:
            conn.close()
        return members

    # ── Invite Methods ────────────────────────────────────────────

    def generate_invite(self, workspace_id: str, email: str, role: str = "member") -> str:
        """Generate an invite token valid for 7 days."""
        invite_id = f"inv-{uuid.uuid4().hex[:8]}"
        token = f"tok_{uuid.uuid4().hex}"
        expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        created_at = utc_now_iso()

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO invitations (invite_id, workspace_id, email, token, role, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (invite_id, workspace_id, email, token, role, expires_at, created_at))
            conn.commit()
            logger.info(f"Invite generated for {email} to join {workspace_id} as {role}")
            return token
        except Exception as e:
            logger.error(f"Error generating invite: {e}")
            raise
        finally:
            conn.close()

    def use_invite(self, token: str, user_id: str) -> Optional[str]:
        """Join a workspace via invitation token, returns workspace_id if successful."""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM invitations WHERE token = ?", (token,))
            row = cursor.fetchone()
            if not row:
                return None
            
            # Check expiry
            expires = datetime.fromisoformat(row["expires_at"])
            if expires < datetime.now(timezone.utc):
                logger.warning(f"Invite token {token} has expired.")
                return None
            
            workspace_id = row["workspace_id"]
            role = row["role"]
            joined_at = utc_now_iso()

            # Add member
            cursor.execute("""
                INSERT OR REPLACE INTO members (workspace_id, user_id, role, joined_at)
                VALUES (?, ?, ?, ?)
            """, (workspace_id, user_id, role, joined_at))

            # Delete invitation
            cursor.execute("DELETE FROM invitations WHERE token = ?", (token,))
            conn.commit()
            logger.info(f"User {user_id} joined workspace {workspace_id} via invite token")
            return workspace_id
        except Exception as e:
            logger.error(f"Error using invite: {e}")
        finally:
            conn.close()
        return None

    # ── Subscription & Billing Methods ────────────────────────────

    def get_subscription(self, workspace_id: str) -> Optional[Subscription]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM subscriptions WHERE workspace_id = ?", (workspace_id,))
            row = cursor.fetchone()
            if row:
                return Subscription(
                    workspace_id=row["workspace_id"],
                    plan=row["plan"],
                    billing_cycle=row["billing_cycle"],
                    status=row["status"],
                    expires_at=row["expires_at"]
                )
        except Exception as e:
            logger.error(f"Error loading subscription: {e}")
        finally:
            conn.close()
        return None

    def update_subscription(self, workspace_id: str, plan: str, billing_cycle: str) -> bool:
        expires_at = (datetime.now(timezone.utc) + timedelta(days=365 if billing_cycle == "yearly" else 30)).isoformat()
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO subscriptions (workspace_id, plan, billing_cycle, status, expires_at)
                VALUES (?, ?, ?, 'active', ?)
            """, (workspace_id, plan, billing_cycle, expires_at))
            conn.commit()
            logger.info(f"Subscription updated for workspace {workspace_id}: {plan} ({billing_cycle})")
            return True
        except Exception as e:
            logger.error(f"Error updating subscription: {e}")
            return False
        finally:
            conn.close()

    def log_transaction(self, user_id: str, amount: float, currency: str, status: str = "success") -> Transaction:
        transaction_id = f"tx-{uuid.uuid4().hex[:8]}"
        invoice_url = f"https://aios-invoices.s3.amazonaws.com/{transaction_id}.pdf"
        created_at = utc_now_iso()

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO transactions (transaction_id, user_id, amount, currency, status, invoice_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (transaction_id, user_id, amount, currency, status, invoice_url, created_at))
            conn.commit()
            logger.info(f"Transaction logged: {transaction_id} (user={user_id}, amt={amount})")
            return Transaction(
                transaction_id=transaction_id,
                user_id=user_id,
                amount=amount,
                currency=currency,
                status=status,
                invoice_url=invoice_url,
                created_at=created_at
            )
        except Exception as e:
            logger.error(f"Error logging transaction: {e}")
            raise
        finally:
            conn.close()

    def list_transactions(self, user_id: str) -> List[Transaction]:
        txs: List[Transaction] = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
            rows = cursor.fetchall()
            for row in rows:
                txs.append(Transaction(
                    transaction_id=row["transaction_id"],
                    user_id=row["user_id"],
                    amount=row["amount"],
                    currency=row["currency"],
                    status=row["status"],
                    invoice_url=row["invoice_url"],
                    created_at=row["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing transactions: {e}")
        finally:
            conn.close()
        return txs

    # ── User Credits Methods ──────────────────────────────────────

    def get_user_credits(self, user_id: str) -> Dict[str, float]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM user_credits WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return {
                    "credits_remaining": row["credits_remaining"],
                    "credits_total": row["credits_total"]
                }
        except Exception as e:
            logger.error(f"Error loading user credits: {e}")
        finally:
            conn.close()
        # Default fallback
        return {"credits_remaining": 100.0, "credits_total": 100.0}

    def add_user_credits(self, user_id: str, amount: float) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_credits (user_id, credits_remaining, credits_total)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET 
                  credits_remaining = credits_remaining + excluded.credits_remaining,
                  credits_total = credits_total + excluded.credits_total
            """, (user_id, amount, amount))
            conn.commit()
            logger.info(f"Added {amount} credits to user {user_id}")
        except Exception as e:
            logger.error(f"Error updating user credits: {e}")
        finally:
            conn.close()

    # ── Admin Panel Statistics Consolidator ────────────────────────

    def get_admin_metrics(self) -> Dict[str, Any]:
        """Aggregate stats for administrator dashboards."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            
            # Total Users
            cursor.execute("SELECT COUNT(*) FROM users")
            total_users = cursor.fetchone()[0]

            # Total Workspaces
            cursor.execute("SELECT COUNT(*) FROM workspaces")
            total_workspaces = cursor.fetchone()[0]

            # Plan breakdown
            cursor.execute("SELECT plan, COUNT(*) FROM subscriptions GROUP BY plan")
            plans = dict(cursor.fetchall())

            # Total Revenue
            cursor.execute("SELECT SUM(amount) FROM transactions WHERE status = 'success'")
            revenue = cursor.fetchone()[0] or 0.0

            return {
                "total_users": total_users,
                "total_workspaces": total_workspaces,
                "plans_breakdown": plans,
                "total_revenue_usd": float(revenue),
                "system_health": "nominal"
            }
        except Exception as e:
            logger.error(f"Error loading admin metrics: {e}")
            return {"error": str(e)}
        finally:
            conn.close()

    def get_all_users_list(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        users = []
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u.user_id, u.username, u.email, u.is_verified, u.created_at, s.plan
                FROM users u
                LEFT JOIN members m ON u.user_id = m.user_id AND m.role = 'owner'
                LEFT JOIN subscriptions s ON m.workspace_id = s.workspace_id
            """)
            rows = cursor.fetchall()
            for r in rows:
                users.append({
                    "user_id": r["user_id"],
                    "username": r["username"],
                    "email": r["email"],
                    "is_verified": bool(r["is_verified"]),
                    "created_at": r["created_at"],
                    "plan": r["plan"] or "free"
                })
        except Exception as e:
            logger.error(f"Error loading user list: {e}")
        finally:
            conn.close()
        return users


# Singleton instance
saas_service = SaaSService()
