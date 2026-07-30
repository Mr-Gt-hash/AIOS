import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.manager.orchestrator import manager_service
from shared.schemas import TaskInput


def test_manager_capability_routing():
    # Route 'generate_topics' action to correct agent
    employee_id1 = manager_service.find_agent_for_action("generate_topics")
    assert employee_id1 == "youtube_ai"
    
    # Route 'cybersecurity_research' action to correct agent
    employee_id2 = manager_service.find_agent_for_action("cybersecurity_research")
    assert employee_id2 == "research_ai"
    
    # Non-existent action fallback
    employee_id3 = manager_service.find_agent_for_action("nonexistent_action_query")
    assert employee_id3 is None


@pytest.mark.asyncio
async def test_manager_priority_execution_and_response_aggregation():
    # Create a batch of tasks of varying priorities
    task_low = TaskInput(
        task_id="t-low",
        action="generate_metadata",
        parameters={"core_topic": "Low priority test"},
        priority="LOW"
    )
    task_critical = TaskInput(
        task_id="t-crit",
        action="generate_social_posts",
        parameters={"announcement_text": "Critical priority test"},
        priority="CRITICAL"
    )
    task_high = TaskInput(
        task_id="t-high",
        action="cybersecurity_research",
        parameters={"target_scope": "High priority test"},
        priority="HIGH"
    )
    
    # Execute batch
    results = await manager_service.execute_batch_prioritized([task_low, task_critical, task_high])
    assert len(results) == 3
    
    # Verify execution logs contain these tasks
    tids = [r.task_id for r in results]
    aggregation = manager_service.aggregate_responses(tids)
    assert aggregation["tasks_completed"] == 3
    assert aggregation["tasks_failed"] == 0
    assert "seo_score" in aggregation["aggregated_output"]
    assert "campaign_roi" in aggregation["aggregated_output"]
    assert "research_accuracy" in aggregation["aggregated_output"]
