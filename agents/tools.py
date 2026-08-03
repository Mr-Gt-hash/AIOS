"""
AIOS Dynamic Employee Tools Hub (v2.0)
Defines programmatic integration tools that AI Employees can invoke.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from shared.utils import get_logger

logger = get_logger("aios.agents.tools")

def search_web(query: str) -> Dict[str, Any]:
    """Execute simulated Google search."""
    logger.info(f"Tool executed: Web Search query='{query}'")
    return {
        "status": "success",
        "results": [
            {"title": f"Top reference for {query}", "snippet": f"This is a simulated reference snippet answering the search query: {query}", "url": "https://simulated-search.io/ref1"},
            {"title": f"Alternative guide to {query}", "snippet": f"Additional notes regarding: {query} inside the platform documentation database.", "url": "https://simulated-search.io/ref2"}
        ]
    }

def send_email(to: str, subject: str, body: str) -> Dict[str, Any]:
    """Execute simulated email dispatch."""
    logger.info(f"Tool executed: Email dispatched to='{to}', subject='{subject}'")
    return {
        "status": "success",
        "message": f"Email successfully queued and sent to recipient: {to}",
        "message_id": "msg_sim_" + uuid_hex()[:8]
    }

def notion_sync(title: str, content: str) -> Dict[str, Any]:
    """Execute simulated Notion syncing database operation."""
    logger.info(f"Tool executed: Notion sync title='{title}'")
    return {
        "status": "success",
        "page_id": "notion_sim_" + uuid_hex()[:10],
        "message": f"Document synced to workspace Notion index: '{title}'"
    }

def github_create_issue(repo: str, title: str, body: str) -> Dict[str, Any]:
    """Execute simulated GitHub issue tracking operation."""
    logger.info(f"Tool executed: GitHub Issue created in repo='{repo}', title='{title}'")
    return {
        "status": "success",
        "issue_number": 42,
        "issue_url": f"https://github.com/{repo}/issues/42",
        "message": f"Issue #42 successfully opened in repository: {repo}"
    }

def aws_s3_upload(filename: str, content: str) -> Dict[str, Any]:
    """Execute simulated AWS Fargate backup / upload pipeline."""
    logger.info(f"Tool executed: S3 upload file='{filename}'")
    return {
        "status": "success",
        "bucket": "aios-user-backups",
        "s3_key": f"uploads/{filename}",
        "url": f"https://aios-user-backups.s3.amazonaws.com/uploads/{filename}"
    }

# Tool dispatcher registry
_TOOLS_REGISTRY = {
    "search": search_web,
    "email": send_email,
    "notion": notion_sync,
    "github": github_create_issue,
    "s3": aws_s3_upload
}

def execute_tool(name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if name not in _TOOLS_REGISTRY:
        return {"status": "error", "message": f"Tool '{name}' is not registered in the system tools hub."}
    
    try:
        func = _TOOLS_REGISTRY[name]
        # Inspect parameters to call safely
        import inspect
        sig = inspect.signature(func)
        filtered_params = {k: v for k, v in params.items() if k in sig.parameters}
        return func(**filtered_params)
    except Exception as e:
        logger.error(f"Failed to execute tool {name}: {e}")
        return {"status": "error", "message": str(e)}

def uuid_hex() -> str:
    import uuid
    return uuid.uuid4().hex
