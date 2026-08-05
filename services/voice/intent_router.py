"""
AIOS Intent Router
Categorizes voice command translations into targeted system components (SYSTEM, BROWSER, CODING, YOUTUBE, MESSAGING, AI, FILES).
"""
import re
from typing import Dict, Any
from shared.utils import get_logger

logger = get_logger("aios.voice.intent_router")

class IntentRouter:
    def classify_intent(self, command: str) -> Dict[str, Any]:
        """Classify natural language translation to system-intent routing profile."""
        cmd_lower = command.lower().strip()
        logger.info(f"IntentRouter: parsing translated command intent: '{cmd_lower}'")

        # 1. YouTube Intent
        if any(k in cmd_lower for k in ["youtube", "video", "channel", "upload", "publish"]):
            return {
                "intent": "YOUTUBE",
                "target_agent": "youtube_ai",
                "parameters": {
                    "action": "content_studio_operation",
                    "query": command
                }
            }

        # 2. Browser Intent
        elif any(k in cmd_lower for k in ["search web", "open tab", "fill form", "playwright", "google"]):
            return {
                "intent": "BROWSER",
                "target_agent": "browser_ai",
                "parameters": {
                    "action": "browser_automation",
                    "url": self._extract_url(cmd_lower) or "https://google.com",
                    "query": command
                }
            }

        # 3. Coding Intent
        elif any(k in cmd_lower for k in ["coding", "write script", "develop", "python", "compile"]):
            return {
                "intent": "CODING",
                "target_agent": "developer_ai",
                "parameters": {
                    "action": "develop_code",
                    "language": "python" if "python" in cmd_lower else "javascript",
                    "query": command
                }
            }

        # 4. Files Intent
        elif any(k in cmd_lower for k in ["backup database", "file", "compact db", "export"]):
            return {
                "intent": "FILES",
                "target_agent": "manager_ai",
                "parameters": {
                    "action": "database_backup",
                    "query": command
                }
            }

        # 5. Messaging Intent
        elif any(k in cmd_lower for k in ["message", "discord", "telegram", "slack", "email"]):
            return {
                "intent": "MESSAGING",
                "target_agent": "email_assistant_ai",
                "parameters": {
                    "action": "send_alert",
                    "query": command
                }
            }

        # 6. AI Strategic Intent
        elif any(k in cmd_lower for k in ["ceo", "strategic", "health check", "sla"]):
            return {
                "intent": "AI",
                "target_agent": "ceo_ai",
                "parameters": {
                    "action": "sla_diagnostics",
                    "query": command
                }
            }

        # 7. Default System Intent
        else:
            return {
                "intent": "SYSTEM",
                "target_agent": "manager_ai",
                "parameters": {
                    "action": "general_system_control",
                    "query": command
                }
            }

    def _extract_url(self, text: str) -> str:
        match = re.search(r"https?://\S+", text)
        return match.group(0) if match else ""

# Singleton instance
intent_router = IntentRouter()
