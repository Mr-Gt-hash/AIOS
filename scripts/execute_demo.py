import asyncio
import json
import sys
from pathlib import Path

# Add backend directory to path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir / "backend"))
sys.path.insert(0, str(root_dir))

from app.employees.factory import employee_factory
from app.employees.schemas import TaskInput
from app.integrations.n8n_connector import n8n_connector


async def main():
    print("==================================================================")
    print("           AIOS WORKFLOW & AI EMPLOYEE EXECUTION DEMO             ")
    print("==================================================================")
    print("\n[1/4] Triggering Daily Briefing Workflow via CEO AI (Employee #01)...")

    ceo_task = TaskInput(
        task_id="demo-daily-briefing-001",
        action="Daily Operational Synthesis & Briefing",
        parameters={
            "target_date": "2026-07-29",
            "sources": ["gmail", "github", "notion", "youtube"],
        },
        context={"workflow_name": "01_daily_briefing.json", "trigger_type": "cron"},
    )

    ceo_result = await employee_factory.execute_task("ceo", ceo_task)
    print(f"\nStatus: {ceo_result.status}")
    print(f"Executed At: {ceo_result.executed_at}")
    print(f"Tokens Used: {ceo_result.tokens_used}")
    print("\n--- CEO AI Decision Payload ---")
    print(json.dumps(ceo_result.output_data, indent=2))

    print("\n--- Calculated KPIs ---")
    for kpi in ceo_result.kpis:
        print(f"  • {kpi.name}: {kpi.value}{kpi.unit} (Target: {kpi.target}{kpi.unit})")

    print("\n" + "=" * 66)
    print("\n[2/4] Delegating Sprint Optimization to Manager AI (Employee #02)...")
    mgr_task = TaskInput(
        task_id="demo-sprint-mgr-002",
        action="Sprint Velocity & Bottleneck Audit",
        parameters={"sprint": "Sprint-14", "team": "backend_engineers"},
    )
    mgr_result = await employee_factory.execute_task("manager", mgr_task)
    print(f"Status: {mgr_result.status} | Employee: {mgr_result.employee_name}")
    print(json.dumps(mgr_result.output_data, indent=2))

    print("\n" + "=" * 66)
    print("\n[3/4] Running YouTube Growth & CTR Analysis via YouTube AI (Employee #04)...")
    yt_task = TaskInput(
        task_id="demo-youtube-003",
        action="Channel Analytics & CTR Optimization",
        parameters={"channel": "AIOS Official", "timeframe": "last_7_days"},
    )
    yt_result = await employee_factory.execute_task("youtube", yt_task)
    print(f"Status: {yt_result.status} | Employee: {yt_result.employee_name}")
    print(json.dumps(yt_result.output_data, indent=2))

    print("\n" + "=" * 66)
    print("\n[4/4] Executing Lead Scoring Pipeline via Sales AI (Employee #10)...")
    sales_task = TaskInput(
        task_id="demo-sales-004",
        action="Inbound B2B Lead Scoring & Pitch Generation",
        parameters={"leads_count": 5, "target_tier": "Enterprise"},
    )
    sales_result = await employee_factory.execute_task("sales", sales_task)
    print(f"Status: {sales_result.status} | Employee: {sales_result.employee_name}")
    print(json.dumps(sales_result.output_data, indent=2))

    print("\n==================================================================")
    print("         AIOS WORKFLOW & AI EMPLOYEES EXECUTION COMPLETE          ")
    print("==================================================================")


if __name__ == "__main__":
    asyncio.run(main())
