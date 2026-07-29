import httpx
import hmac
import hashlib
from typing import Dict, Any, Optional
from app.core.config import settings
from app.core.logging import logger


class N8NConnector:
    """Integration connector for communicating with n8n workflow engine."""

    def __init__(self, webhook_url: Optional[str] = None, api_key: Optional[str] = None):
        self.webhook_url = webhook_url or settings.N8N_WEBHOOK_URL
        self.api_key = api_key or settings.N8N_API_KEY

    def verify_signature(self, payload: bytes, signature: str, secret: Optional[str] = None) -> bool:
        """Verify HMAC SHA256 signature for incoming webhooks."""
        signing_secret = secret or settings.JWT_SECRET_KEY
        expected_sig = hmac.new(
            signing_secret.encode("utf-8"),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected_sig, signature)

    async def trigger_workflow(
        self,
        workflow_id: str,
        payload: Dict[str, Any],
        max_retries: int = 3,
    ) -> Dict[str, Any]:
        """Trigger an n8n workflow with retry strategy and error logging."""
        headers = {
            "Content-Type": "application/json",
            "X-AIOS-Source": "FastAPI-Core",
        }
        if self.api_key:
            headers["X-N8N-API-KEY"] = self.api_key

        url = f"{self.webhook_url}/{workflow_id}"
        
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"Triggering n8n workflow '{workflow_id}' (Attempt {attempt}/{max_retries})")
                async with httpx.AsyncClient(timeout=15.0) as client:
                    response = await client.post(url, json=payload, headers=headers)
                    response.raise_for_status()
                    return response.json()
            except Exception as e:
                logger.warning(f"n8n trigger '{workflow_id}' attempt {attempt} failed: {str(e)}")
                if attempt == max_retries:
                    logger.error(f"n8n trigger '{workflow_id}' completely failed after {max_retries} retries.")
                    return {
                        "status": "FAILED",
                        "error": str(e),
                        "workflow_id": workflow_id,
                    }

        return {"status": "FAILED", "workflow_id": workflow_id}


n8n_connector = N8NConnector()
