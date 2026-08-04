"""
AIOS Authentication Service (v2.0)
Hashed credentials, user registration, JWT generation, Role-Based Access Control,
API key provisioning, and active session tracking.
"""
from __future__ import annotations

import sqlite3
import uuid
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, Field

from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.auth")

# Use pbkdf2_sha256 for cross-platform compatibility and to bypass bcrypt's 72-byte password limit
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

JWT_SECRET_KEY = "aios_super_secret_jwt_key_change_in_production_32bytes"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440


# ── Models ────────────────────────────────────────────────────────

class User(BaseModel):
    user_id: str
    username: str
    roles: List[str]
    created_at: str
    email: Optional[str] = None
    is_verified: bool = False
    avatar_url: Optional[str] = None
    forgot_token: Optional[str] = None


class Session(BaseModel):
    session_id: str
    user_id: str
    username: str
    expires_at: str


class APIKey(BaseModel):
    key_id: str
    description: str
    hashed_key: str
    owner_id: str
    expires_at: str
    created_at: str


# ── Authentication Provider / Database ────────────────────────────

class AuthService:
    """SQLite-backed authentication and user database service."""

    def __init__(self, db_path: str = "auth.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    hashed_password TEXT NOT NULL,
                    roles TEXT NOT NULL, -- JSON array
                    created_at TEXT NOT NULL,
                    email TEXT,
                    is_verified INTEGER DEFAULT 0,
                    avatar_url TEXT,
                    forgot_token TEXT
                )
            """)
            # Run schema migrations to add columns if they are missing
            cursor.execute("PRAGMA table_info(users)")
            columns = [col[1] for col in cursor.fetchall()]
            if "email" not in columns:
                cursor.execute("ALTER TABLE users ADD COLUMN email TEXT")
            if "is_verified" not in columns:
                cursor.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0")
            if "avatar_url" not in columns:
                cursor.execute("ALTER TABLE users ADD COLUMN avatar_url TEXT")
            if "forgot_token" not in columns:
                cursor.execute("ALTER TABLE users ADD COLUMN forgot_token TEXT")
            # API Keys table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS api_keys (
                    key_id TEXT PRIMARY KEY,
                    description TEXT NOT NULL,
                    hashed_key TEXT NOT NULL UNIQUE,
                    owner_id TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    username TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
            """)
            conn.commit()
            logger.info("Authentication database initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize authentication database: {e}")
        finally:
            conn.close()

    # ── User Account Operations ──────────────────────────────────

    def register_user(self, username: str, password_raw: str, roles: List[str], email: Optional[str] = None) -> User:
        """Register a new user account with secure password hash."""
        hashed_password = pwd_context.hash(password_raw)
        user_id = f"usr-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        roles_json = json_dumps(roles)
        avatar_url = f"https://api.dicebear.com/7.x/bottts/svg?seed={username}"
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (user_id, username, hashed_password, roles, created_at, email, is_verified, avatar_url, forgot_token)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?, NULL)
            """, (user_id, username, hashed_password, roles_json, created_at, email, avatar_url))
            conn.commit()
            logger.info(f"User registered: {username} ({user_id}) | roles={roles}")
            return User(
                user_id=user_id, 
                username=username, 
                roles=roles, 
                created_at=created_at,
                email=email,
                is_verified=False,
                avatar_url=avatar_url,
                forgot_token=None
            )
        except sqlite3.IntegrityError:
            raise ValueError(f"Username '{username}' is already taken.")
        finally:
            conn.close()

    def authenticate_user(self, username: str, password_raw: str) -> Optional[User]:
        """Authenticate username/password and return user if correct."""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            if row and pwd_context.verify(password_raw, row["hashed_password"]):
                roles = json_loads(row["roles"])
                return User(
                    user_id=row["user_id"],
                    username=row["username"],
                    roles=roles,
                    created_at=row["created_at"],
                    email=row["email"],
                    is_verified=bool(row["is_verified"]),
                    avatar_url=row["avatar_url"],
                    forgot_token=row["forgot_token"]
                )
        except Exception as e:
            logger.error(f"Error during authenticate_user: {e}")
        finally:
            conn.close()
        return None

    # ── Token Management ─────────────────────────────────────────

    def create_access_token(self, user: User, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT bearer token for API authorization."""
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            
        payload = {
            "sub": user.user_id,
            "username": user.username,
            "roles": user.roles,
            "exp": expire
        }
        encoded_jwt = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
        
        # Track active session
        session_id = f"sess-{uuid.uuid4().hex[:8]}"
        self._save_session(session_id, user.user_id, user.username, expire.isoformat())
        
        return encoded_jwt

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT signature and return decoded claims."""
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            return payload
        except JWTError:
            raise ValueError("Token is invalid or has expired.")

    # ── API Key Management ────────────────────────────────────────

    def generate_api_key(self, owner_id: str, description: str, days_valid: int = 365) -> str:
        """Generate and save an API key for programmatic integrations (e.g. n8n)."""
        raw_key = f"aios_{secrets.token_urlsafe(32)}"
        hashed_key = pwd_context.hash(raw_key)
        key_id = f"key-{uuid.uuid4().hex[:8]}"
        expires_at = (datetime.now(timezone.utc) + timedelta(days=days_valid)).isoformat()
        created_at = utc_now_iso()
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO api_keys (key_id, description, hashed_key, owner_id, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (key_id, description, hashed_key, owner_id, expires_at, created_at))
            conn.commit()
            logger.info(f"API key created: {key_id} (owner={owner_id}, desc={description})")
            return raw_key
        except Exception as e:
            logger.error(f"Failed to generate api key: {e}")
            raise
        finally:
            conn.close()

    def validate_api_key(self, api_key_raw: str) -> Optional[APIKey]:
        """Validate API key by querying all keys and verifying hash match."""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM api_keys")
            rows = cursor.fetchall()
            for row in rows:
                if pwd_context.verify(api_key_raw, row["hashed_key"]):
                    # Check expiry
                    expires_at = datetime.fromisoformat(row["expires_at"])
                    if expires_at > datetime.now(timezone.utc):
                        return APIKey(
                            key_id=row["key_id"],
                            description=row["description"],
                            hashed_key=row["hashed_key"],
                            owner_id=row["owner_id"],
                            expires_at=row["expires_at"],
                            created_at=row["created_at"]
                        )
                    else:
                        logger.warning(f"API key {row['key_id']} validation failed: expired.")
        except Exception as e:
            logger.error(f"Error validating API key: {e}")
        finally:
            conn.close()
        return None

    # ── Session Tracker Helpers ────────────────────────────────────

    def _save_session(self, session_id: str, user_id: str, username: str, expires_at: str) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sessions (session_id, user_id, username, expires_at)
                VALUES (?, ?, ?, ?)
            """, (session_id, user_id, username, expires_at))
            conn.commit()
        except Exception as e:
            logger.error(f"Failed to track active session: {e}")
        finally:
            conn.close()

    def list_active_sessions(self) -> List[Session]:
        """Get all currently active tracked login sessions."""
        sessions: List[Session] = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sessions")
            rows = cursor.fetchall()
            now = datetime.now(timezone.utc)
            for row in rows:
                # Filter expired sessions
                expires = datetime.fromisoformat(row["expires_at"])
                if expires > now:
                    sessions.append(Session(
                        session_id=row["session_id"],
                        user_id=row["user_id"],
                        username=row["username"],
                        expires_at=row["expires_at"]
                    ))
                else:
                    # Clean expired entry
                    cursor.execute("DELETE FROM sessions WHERE session_id = ?", (row["session_id"],))
            conn.commit()
        except Exception as e:
            logger.error(f"Error fetching active sessions: {e}")
        finally:
            conn.close()
        return sessions


# ── JSON helpers ──────────────────────────────────────────────────

def json_dumps(obj: Any) -> str:
    return json.dumps(obj)

def json_loads(s: str) -> Any:
    return json.loads(s)


# Singleton
auth_service = AuthService()
