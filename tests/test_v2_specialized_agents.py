import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.registry import get_agent_from_registry
from shared.schemas import TaskInput


@pytest.mark.asyncio
async def test_specialized_research_agent():
    agent = get_agent_from_registry("research_ai")
    
    # 1. Cyber Research
    task1 = TaskInput(
        task_id="t-res-01",
        action="cybersecurity_research",
        parameters={"target_scope": "kubernetes"},
        priority="NORMAL"
    )
    res1 = await agent.execute(task1)
    assert res1.status == "SUCCESS"
    assert "research_accuracy" in res1.output_data
    
    # 2. AWS Updates
    task2 = TaskInput(
        task_id="t-res-02",
        action="aws_updates_tracker",
        parameters={"services": ["ECS", "Fargate"]},
        priority="HIGH"
    )
    res2 = await agent.execute(task2)
    assert res2.status == "SUCCESS"
    assert "insights_generated" in res2.output_data


@pytest.mark.asyncio
async def test_specialized_youtube_and_script_agents():
    yt = get_agent_from_registry("youtube_ai")
    script = get_agent_from_registry("script_ai")
    
    # YouTube Topic pitch
    task_yt = TaskInput(
        task_id="t-yt-01",
        action="generate_topics",
        parameters={"niche": "AI programming"},
        priority="NORMAL"
    )
    res_yt = await yt.execute(task_yt)
    assert res_yt.status == "SUCCESS"
    assert "view_growth" in res_yt.output_data
    
    # Scriptwriting Shorts
    task_sc = TaskInput(
        task_id="t-sc-01",
        action="write_shorts_script",
        parameters={"topic": "Antigravity coding"},
        priority="HIGH"
    )
    res_sc = await script.execute(task_sc)
    assert res_sc.status == "SUCCESS"
    assert "retention_rate" in res_sc.output_data


@pytest.mark.asyncio
async def test_specialized_seo_and_marketing_agents():
    seo = get_agent_from_registry("seo_ai")
    mkt = get_agent_from_registry("marketing_ai")
    
    # SEO tags
    task_seo = TaskInput(
        task_id="t-seo-01",
        action="generate_metadata",
        parameters={"core_topic": "AI security guidelines"},
        priority="LOW"
    )
    res_seo = await seo.execute(task_seo)
    assert res_seo.status == "SUCCESS"
    assert "seo_score" in res_seo.output_data
    
    # Marketing social post
    task_mkt = TaskInput(
        task_id="t-mkt-01",
        action="generate_social_posts",
        parameters={"announcement_text": "AIOS v2 release!", "tone": "bold"},
        priority="CRITICAL"
    )
    res_mkt = await mkt.execute(task_mkt)
    assert res_mkt.status == "SUCCESS"
    assert "campaign_roi" in res_mkt.output_data
