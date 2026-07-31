import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.manager.jarvis import jarvis_engine
from shared.notifications import notifications_center


def test_jarvis_split_chained_commands():
    # Split by "then"
    parts1 = jarvis_engine.split_chained_commands("check health then run audit")
    assert parts1 == ["check health", "run audit"]
    
    # Split by "and then"
    parts2 = jarvis_engine.split_chained_commands("generate script and then update sheet")
    assert parts2 == ["generate script", "update sheet"]
    
    # Split by "after that"
    parts3 = jarvis_engine.split_chained_commands("do research after that post tweet")
    assert parts3 == ["do research", "post tweet"]


@pytest.mark.asyncio
async def test_jarvis_chained_execution_success():
    # Execute double commands
    res = await jarvis_engine.execute_chained_query("check health then smoke test")
    assert res["status"] == "SUCCESS"
    assert res["steps_executed"] == 2
    assert len(res["voice_confirmation"]) > 0


def test_notifications_alerts():
    # Test Discord
    disc_res = notifications_center.send_discord_alert("https://discord.com/api/webhooks/123", "System test warning alert.")
    assert disc_res["status"] == "success"
    
    # Test Telegram
    tele_res = notifications_center.send_telegram_alert("token-xyz", "chat-id-456", "Diagnostic alert message.")
    assert tele_res["status"] == "success"
