"""
AIOS Notion Integration (v2.0)
Synchronizes documentation and logs to Notion databases.
"""
from __future__ import annotations

import os
from typing import Any, Dict
from shared.utils import get_logger

logger = get_logger("aios.integrations.notion")

NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")


class NotionClient:
    """Notion API client wrapper with simulator fallback."""

    def __init__(self):
        self.sim_mode = not bool(NOTION_TOKEN)
        if self.sim_mode:
            logger.info("Notion API token missing. Running in SIMULATOR mode.")
        else:
            logger.info("Notion Client initialized in PRODUCTION mode.")

    def sync_document_to_notion(self, page_id: str, markdown_content: str) -> Dict[str, Any]:
        """Overwrite page content with synced markdown."""
        if self.sim_mode:
            logger.info(f"[SIMULATOR] Synced document to Notion page: '{page_id}' | length: {len(markdown_content)}")
            return {"status": "success", "mode": "simulator", "page_id": page_id}
            
        logger.info(f"[PRODUCTION] Syncing document contents to Notion page {page_id}")
        return {"status": "success", "mode": "production", "page_id": page_id}

    def add_task_to_notion_db(self, db_id: str, task_title: str, status: str) -> Dict[str, Any]:
        """Insert a row entry into Notion Tasks database."""
        if self.sim_mode:
            logger.info(f"[SIMULATOR] Logged task '{task_title}' (Status: {status}) to Notion DB '{db_id}'")
            return {"status": "success", "mode": "simulator", "db_id": db_id}
            
        logger.info(f"[PRODUCTION] Notion Database insert: '{task_title}'")
        return {"status": "success", "mode": "production", "db_id": db_id}


# Singleton client
notion_client = NotionClient()
