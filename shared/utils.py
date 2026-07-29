"""
AIOS Shared Utilities (v2.0)
Reusable helpers across all micro-services and agents.
"""
import sys
import json
import logging
import hashlib
import hmac
from datetime import datetime, timezone
from typing import Any, Dict, Optional


# ── Structured JSON Logger ───────────────────────────────────────

class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
        }
        for extra_key in ("employee_id", "task_id", "service_name", "workflow"):
            if hasattr(record, extra_key):
                log_obj[extra_key] = getattr(record, extra_key)
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_obj)


def get_logger(name: str = "aios") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
    return logger


# ── HMAC Signature Helper ────────────────────────────────────────

def generate_signature(payload: bytes, secret: str) -> str:
    """Generate HMAC SHA256 signature for webhook security."""
    return hmac.new(
        secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()


def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC SHA256 signature from incoming webhook request."""
    expected = generate_signature(payload, secret)
    return hmac.compare_digest(expected, signature)


# ── Timestamp Helper ─────────────────────────────────────────────

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Task ID Generator ────────────────────────────────────────────

def generate_task_id(prefix: str = "task") -> str:
    """Generate deterministic short task ID with timestamp."""
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    return f"{prefix}-{ts}"
