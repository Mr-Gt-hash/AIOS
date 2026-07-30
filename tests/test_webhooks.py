import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.integrations.n8n_connector import N8NConnector


@pytest.mark.asyncio
async def test_workflow_dispatch_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/workflows/dispatch",
            json={
                "workflow_name": "Test Workflow",
                "trigger_type": "event",
                "payload": {"test_key": "test_val"},
                "context": {"source": "unit_test"}
            }
        )
    assert response.status_code == 200
    data = response.json()
    assert data["employee_id"] == "emp-01-ceo"
    assert data["status"] in ["SUCCESS", "PENDING_APPROVAL"]


@pytest.mark.asyncio
async def test_daily_briefing_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/workflows/daily-briefing",
            json={
                "workflow_name": "Daily Briefing",
                "trigger_type": "cron",
                "payload": {"date": "2026-07-29"},
                "context": {}
            }
        )
    assert response.status_code == 200
    data = response.json()
    assert "output_data" in data


def test_n8n_signature_verification():
    connector = N8NConnector()
    payload = b'{"test": "payload"}'
    secret = "my_secret_key"
    
    # Calculate valid signature
    import hmac, hashlib
    valid_sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    
    assert connector.verify_signature(payload, valid_sig, secret=secret) is True
    assert connector.verify_signature(payload, "invalid_sig", secret=secret) is False
