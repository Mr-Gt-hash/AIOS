"""
AIOS YouTube Automation SaaS Service (v2.0)
Manages YouTube channel connections, content studio task pipelines, voiceover assets compilation simulations,
auto-publishing schedulers, and analytics dashboard aggregation.
"""
from __future__ import annotations

import sqlite3
import uuid
import random
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from shared.utils import get_logger, utc_now_iso
from integrations.youtube_social import youtube_social_client

logger = get_logger("aios.youtube.service")

# ── Models ────────────────────────────────────────────────────────

class YouTubeChannel(BaseModel):
    channel_id: str
    workspace_id: str
    title: str
    thumbnail_url: str
    status: str  # "CONNECTED"
    created_at: str


class YouTubeVideo(BaseModel):
    video_id: str
    channel_id: str
    title: str
    idea: Optional[str] = None
    script: Optional[str] = None
    thumbnail_prompt: Optional[str] = None
    voiceover_url: Optional[str] = None
    video_url: Optional[str] = None
    status: str  # "IDEA" | "SCRIPT" | "GENERATED" | "SCHEDULED" | "PUBLISHED"
    scheduled_time: Optional[str] = None
    created_at: str


class YouTubeAnalytics(BaseModel):
    video_id: str
    views: int
    watch_time: float
    ctr: float
    seo_score: int
    subscribers_gained: int


# ── YouTube Service Class ─────────────────────────────────────────

class YouTubeService:
    """SQLite-backed YouTube channel connection manager and content studio orchestrator."""

    def __init__(self, db_path: str = "auth.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Channels
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS youtube_channels (
                    channel_id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    thumbnail_url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Videos
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS youtube_videos (
                    video_id TEXT PRIMARY KEY,
                    channel_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    idea TEXT,
                    script TEXT,
                    thumbnail_prompt TEXT,
                    voiceover_url TEXT,
                    video_url TEXT,
                    status TEXT NOT NULL,
                    scheduled_time TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            # Analytics
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS youtube_analytics (
                    video_id TEXT PRIMARY KEY,
                    views INTEGER NOT NULL,
                    watch_time REAL NOT NULL,
                    ctr REAL NOT NULL,
                    seo_score INTEGER NOT NULL,
                    subscribers_gained INTEGER NOT NULL
                )
            """)
            conn.commit()
            logger.info("YouTube SaaS database tables verified/initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize YouTube tables: {e}")
        finally:
            conn.close()

    # ── Channel Management ────────────────────────────────────────

    def connect_channel(self, workspace_id: str, title: str, thumbnail_url: str = "") -> YouTubeChannel:
        channel_id = f"chan-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()
        thumb = thumbnail_url or f"https://api.dicebear.com/7.x/identicon/svg?seed={title}"

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO youtube_channels (channel_id, workspace_id, title, thumbnail_url, status, created_at)
                VALUES (?, ?, ?, ?, 'CONNECTED', ?)
            """, (channel_id, workspace_id, title, thumb, created_at))
            conn.commit()
            return YouTubeChannel(channel_id=channel_id, workspace_id=workspace_id, title=title, thumbnail_url=thumb, status="CONNECTED", created_at=created_at)
        except Exception as e:
            logger.error(f"Error connecting channel: {e}")
            raise
        finally:
            conn.close()

    def list_channels(self, workspace_id: str) -> List[YouTubeChannel]:
        chans = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM youtube_channels WHERE workspace_id = ?", (workspace_id,))
            for r in cursor.fetchall():
                chans.append(YouTubeChannel(
                    channel_id=r["channel_id"],
                    workspace_id=r["workspace_id"],
                    title=r["title"],
                    thumbnail_url=r["thumbnail_url"],
                    status=r["status"],
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing channels: {e}")
        finally:
            conn.close()
        return chans

    # ── Video Project Management ──────────────────────────────────

    def create_video_project(self, channel_id: str, title: str, idea: str = "") -> YouTubeVideo:
        video_id = f"vid-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO youtube_videos (video_id, channel_id, title, idea, status, created_at)
                VALUES (?, ?, ?, ?, 'IDEA', ?)
            """, (video_id, channel_id, title, idea, created_at))
            conn.commit()
            return YouTubeVideo(video_id=video_id, channel_id=channel_id, title=title, idea=idea, status="IDEA", created_at=created_at)
        except Exception as e:
            logger.error(f"Error creating video: {e}")
            raise
        finally:
            conn.close()

    def list_video_projects(self, channel_id: str) -> List[YouTubeVideo]:
        vids = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM youtube_videos WHERE channel_id = ? ORDER BY created_at DESC", (channel_id,))
            for r in cursor.fetchall():
                vids.append(YouTubeVideo(
                    video_id=r["video_id"],
                    channel_id=r["channel_id"],
                    title=r["title"],
                    idea=r["idea"],
                    script=r["script"],
                    thumbnail_prompt=r["thumbnail_prompt"],
                    voiceover_url=r["voiceover_url"],
                    video_url=r["video_url"],
                    status=r["status"],
                    scheduled_time=r["scheduled_time"],
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error listing videos: {e}")
        finally:
            conn.close()
        return vids

    def get_video_project(self, video_id: str) -> Optional[YouTubeVideo]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM youtube_videos WHERE video_id = ?", (video_id,))
            r = cursor.fetchone()
            if r:
                return YouTubeVideo(
                    video_id=r["video_id"],
                    channel_id=r["channel_id"],
                    title=r["title"],
                    idea=r["idea"],
                    script=r["script"],
                    thumbnail_prompt=r["thumbnail_prompt"],
                    voiceover_url=r["voiceover_url"],
                    video_url=r["video_url"],
                    status=r["status"],
                    scheduled_time=r["scheduled_time"],
                    created_at=r["created_at"]
                )
        except Exception as e:
            logger.error(f"Error getting video: {e}")
        finally:
            conn.close()
        return None

    # ── AI Content Studio Orchestrator ────────────────────────────

    async def generate_video_assets(self, video_id: str) -> Optional[YouTubeVideo]:
        """Dispatches subtasks to specialized registry agents to compile video assets."""
        video = self.get_video_project(video_id)
        if not video:
            return None

        # 1. Dispatch title optimization to youtube_ai
        from services.manager.orchestrator import manager_service
        yt_res = await manager_service.dispatch_task(
            target_employee="youtube_ai",
            action="youtube_keyword_research",
            parameters={"seed_keyword": video.title}
        )
        opt_title = yt_res.output_data.get("title_recommendation", video.title)

        # 2. Dispatch script writing to script_ai
        script_res = await manager_service.dispatch_task(
            target_employee="script_ai",
            action="write_long_form_script",
            parameters={"topic": video.idea or video.title, "duration_minutes": 5}
        )
        script_text = script_res.output_data.get("script", "Simulated script content generated by Script AI.")

        # 3. Dispatch thumbnail prompt design to thumbnail_ai
        thumb_res = await manager_service.dispatch_task(
            target_employee="thumbnail_ai",
            action="generic_task",
            parameters={"task": f"Generate midjourney prompt for thumbnail representing concept: {video.title}"}
        )
        thumbnail_prompt = thumb_res.output_data.get("thumbnail_prompt", "Midjourney prompt: 3D render of cyber HUD console, neon glow, cinematic lighting --ar 16:9")

        # 4. Compile simulated voiceover and video URLs
        voiceover_url = f"/assets/voiceovers/{video_id}.mp3"
        video_url = f"/assets/videos/{video_id}.mp4"

        # Update database
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE youtube_videos
                SET title = ?, script = ?, thumbnail_prompt = ?, voiceover_url = ?, video_url = ?, status = 'GENERATED'
                WHERE video_id = ?
            """, (opt_title, script_text, thumbnail_prompt, voiceover_url, video_url, video_id))
            conn.commit()
        except Exception as e:
            logger.error(f"Error updating assets: {e}")
        finally:
            conn.close()

        return self.get_video_project(video_id)

    # ── Scheduling & Auto-Publish Workflows ───────────────────────

    def schedule_video_upload(self, video_id: str, scheduled_time: str) -> Optional[YouTubeVideo]:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE youtube_videos
                SET scheduled_time = ?, status = 'SCHEDULED'
                WHERE video_id = ?
            """, (scheduled_time, video_id))
            conn.commit()
        except Exception as e:
            logger.error(f"Error scheduling video: {e}")
        finally:
            conn.close()
        return self.get_video_project(video_id)

    def publish_scheduled_videos(self) -> int:
        """Finds active scheduled videos, publishes, and populates analytics telemetry."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM youtube_videos WHERE status = 'SCHEDULED'")
        scheduled = cursor.fetchall()
        
        published_count = 0
        for r in scheduled:
            video_id = r["video_id"]
            title = r["title"]
            video_url = r["video_url"]
            
            # Dispatch simulated API upload call
            res = youtube_social_client.upload_youtube_video(video_title=title, filepath=video_url or "")
            
            # Mark status PUBLISHED
            cursor.execute("UPDATE youtube_videos SET status = 'PUBLISHED' WHERE video_id = ?", (video_id,))
            
            # Populate mockup analytics record
            views = random.randint(1500, 25000)
            watch_time = round(views * random.uniform(2.5, 4.8), 1)
            ctr = round(random.uniform(4.5, 12.8), 2)
            seo_score = random.randint(75, 98)
            subs = int(views * random.uniform(0.01, 0.035))

            cursor.execute("""
                INSERT OR REPLACE INTO youtube_analytics (video_id, views, watch_time, ctr, seo_score, subscribers_gained)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (video_id, views, watch_time, ctr, seo_score, subs))
            published_count += 1

        conn.commit()
        conn.close()
        if published_count > 0:
            logger.info(f"Published {published_count} scheduled videos.")
        return published_count

    # ── Channel Performance Analytics ──────────────────────────────

    def get_analytics_summary(self, channel_id: str) -> Dict[str, Any]:
        """Aggregates views, watch time, CTR across all published videos for channel."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT SUM(a.views) as total_views, SUM(a.watch_time) as total_watch_time,
                   AVG(a.ctr) as avg_ctr, AVG(a.seo_score) as avg_seo,
                   SUM(a.subscribers_gained) as total_subs, COUNT(v.video_id) as video_count
            FROM youtube_analytics a
            JOIN youtube_videos v ON a.video_id = v.video_id
            WHERE v.channel_id = ?
        """, (channel_id,))
        r = cursor.fetchone()
        conn.close()

        # Build mock series charts list
        monthly_trend = [
            {"month": "May", "views": random.randint(10000, 50000), "subs": random.randint(100, 1000)},
            {"month": "Jun", "views": random.randint(30000, 120000), "subs": random.randint(500, 3000)},
            {"month": "Jul", "views": r["total_views"] if r and r["total_views"] else 150000, "subs": r["total_subs"] if r and r["total_subs"] else 4000}
        ]

        if r and r["video_count"] > 0:
            return {
                "total_views": r["total_views"] or 0,
                "total_watch_time": round(r["total_watch_time"] or 0.0, 1),
                "avg_ctr": round(r["avg_ctr"] or 0.0, 2),
                "avg_seo_score": round(r["avg_seo"] or 0.0, 1),
                "total_subscribers": r["total_subs"] or 0,
                "video_count": r["video_count"] or 0,
                "trend": monthly_trend
            }
        
        return {
            "total_views": 0,
            "total_watch_time": 0.0,
            "avg_ctr": 0.0,
            "avg_seo_score": 0.0,
            "total_subscribers": 0,
            "video_count": 0,
            "trend": monthly_trend
        }


# Singleton instance
youtube_service = YouTubeService()
