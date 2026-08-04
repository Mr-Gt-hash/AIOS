import pytest
import os
import sys
import sqlite3
import json

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.manager.youtube_service import YouTubeService, YouTubeChannel, YouTubeVideo, YouTubeAnalytics
from shared.schemas import TaskInput


def test_youtube_database_initialization():
    test_db = "auth_youtube_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = YouTubeService(db_path=test_db)

    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert "youtube_channels" in tables
    assert "youtube_videos" in tables
    assert "youtube_analytics" in tables

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)


def test_youtube_channel_oauth_connections():
    test_db = "auth_youtube_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = YouTubeService(db_path=test_db)
    workspace_id = "wsp-yt-111"

    # 1. Connect Channel
    chan = service.connect_channel(workspace_id=workspace_id, title="Tech Automation AI")
    assert chan.title == "Tech Automation AI"
    assert chan.status == "CONNECTED"
    assert len(chan.channel_id) > 0

    # 2. List Channels
    chans = service.list_channels(workspace_id)
    assert len(chans) == 1
    assert chans[0].channel_id == chan.channel_id

    if os.path.exists(test_db):
        os.remove(test_db)


@pytest.mark.asyncio
async def test_youtube_content_studio_generation_and_compiles(monkeypatch):
    test_db = "auth_youtube_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = YouTubeService(db_path=test_db)
    monkeypatch.setattr(service, "db_path", test_db)

    # Connect channel + create project
    chan = service.connect_channel("wsp-yt-111", "MKBHD Mock Channel")
    vid = service.create_video_project(chan.channel_id, "Optimizing AI OS workflows", "Discussing task velocity aggregates")
    
    assert vid.status == "IDEA"

    # Mock dispatch_task of manager_service
    class MockResult:
        def __init__(self, output):
            self.task_id = "task-mock-studio"
            self.status = "SUCCESS"
            self.tokens_used = 120
            self.executed_at = "2026-08-04T12:00:00Z"
            self.employee_id = "mock_ai"
            self.employee_name = "Mock AI"
            self.output_data = output
            self.error_message = ""

    async def mock_dispatch(target_employee, action, parameters, priority="NORMAL"):
        if target_employee == "youtube_ai":
            return MockResult({"title_recommendation": "Optimizing AI OS Workflows: 10x Velocity"})
        elif target_employee == "script_ai":
            return MockResult({"script": "Intro: Hello guys. Today we look at AIOS..."})
        elif target_employee == "thumbnail_ai":
            return MockResult({"thumbnail_prompt": "Midjourney: Neon cyber deck --ar 16:9"})
        return MockResult({})

    from services.manager.orchestrator import manager_service
    monkeypatch.setattr(manager_service, "dispatch_task", mock_dispatch)

    # Generate assets
    updated = await service.generate_video_assets(vid.video_id)
    
    assert updated is not None
    assert updated.status == "GENERATED"
    assert updated.title == "Optimizing AI OS Workflows: 10x Velocity"
    assert "AIOS" in updated.script
    assert "Midjourney" in updated.thumbnail_prompt
    assert updated.voiceover_url is not None
    assert updated.video_url is not None

    if os.path.exists(test_db):
        os.remove(test_db)


def test_youtube_scheduling_publishing_and_analytics_aggregation():
    test_db = "auth_youtube_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = YouTubeService(db_path=test_db)

    # Setup database with a compiled video project
    chan = service.connect_channel("wsp-yt-111", "Marketing Studio")
    vid = service.create_video_project(chan.channel_id, "SEO Video Title", "Idea outline")
    
    # Simulate generated video properties
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE youtube_videos
        SET status = 'GENERATED', video_url = '/assets/videos/mock.mp4'
        WHERE video_id = ?
    """, (vid.video_id,))
    conn.commit()
    conn.close()

    # 1. Schedule Video
    scheduled = service.schedule_video_upload(vid.video_id, "2026-08-04T18:00:00Z")
    assert scheduled.status == "SCHEDULED"
    assert scheduled.scheduled_time == "2026-08-04T18:00:00Z"

    # 2. Publish Scheduled Video (Cron trigger)
    count = service.publish_scheduled_videos()
    assert count == 1

    # Verify video project was updated to PUBLISHED
    pub_vid = service.get_video_project(vid.video_id)
    assert pub_vid.status == "PUBLISHED"

    # 3. Analytics Aggregates Summary
    analytics = service.get_analytics_summary(chan.channel_id)
    assert analytics["video_count"] == 1
    assert analytics["total_views"] > 0
    assert analytics["avg_ctr"] > 0.0
    assert analytics["total_subscribers"] > 0
    assert len(analytics["trend"]) == 3

    if os.path.exists(test_db):
        os.remove(test_db)
