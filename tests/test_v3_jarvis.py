import sys
import os
import pytest
from fastapi.testclient import TestClient

# Ensure root directory is on the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.voice.voice_engine import voice_engine
from services.voice.intent_router import intent_router
from services.system.desktop_control import desktop_control
from services.system.browser_automation import browser_automation
from services.memory.vector_store import vector_store
from services.api.main import app

client = TestClient(app)

def test_voice_engine_wake_word():
    assert voice_engine.detect_wake_word("Jarvis backup database") is True
    assert voice_engine.detect_wake_word("hello system") is False

def test_intent_router_classification():
    res_yt = intent_router.classify_intent("connect youtube channel")
    assert res_yt["intent"] == "YOUTUBE"
    assert res_yt["target_agent"] == "youtube_ai"

    res_code = intent_router.classify_intent("write python script to clean logs")
    assert res_code["intent"] == "CODING"
    assert res_code["target_agent"] == "developer_ai"

def test_desktop_control_actions():
    res_vol = desktop_control.adjust_volume(45)
    assert res_vol["status"] == "SUCCESS"
    assert res_vol["volume"] == 45

    res_bright = desktop_control.adjust_brightness(90)
    assert res_bright["status"] == "SUCCESS"
    assert res_bright["brightness"] == 90

    res_screenshot = desktop_control.take_screenshot("test_screen.png")
    assert res_screenshot["status"] == "SUCCESS"
    assert os.path.exists(res_screenshot["filepath"])

def test_browser_automation_actions():
    res_tab = browser_automation.open_tab("https://github.com")
    assert res_tab["status"] == "SUCCESS"
    assert "https://github.com" in res_tab["active_tabs"]

    res_search = browser_automation.search_web("neural networks")
    assert len(res_search) > 0
    assert "neural" in res_search[0]["title"].lower()

def test_vector_store_memory():
    res_upsert = vector_store.upsert_document("doc-test-1", "deep learning models and transformers")
    assert res_upsert["status"] == "SUCCESS"

    res_query = vector_store.query_similarity("transformers")
    assert len(res_query) > 0
    assert res_query[0]["doc_id"] == "doc-test-1"
    assert res_query[0]["score"] > 0.0

def test_api_v3_voice_processing_route():
    payload = {"phrase": "Jarvis backup database then get sla metrics"}
    response = client.post("/api/v3/voice/process", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["wake_word_detected"] is True
    assert data["intent"] == "FILES"
    assert "voice_synthesis" in data

def test_api_v3_system_desktop_route():
    response = client.post("/api/v3/system/desktop", json={"action": "volume", "level": 80})
    assert response.status_code == 200
    assert response.json()["volume"] == 80
