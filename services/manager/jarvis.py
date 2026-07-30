"""
AIOS Jarvis Command Engine (v2.0)
Parses compound natural language queries and chains task execution sequences.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List
from services.manager.orchestrator import manager_service
from shared.schemas import ExecutionResult
from shared.utils import get_logger

logger = get_logger("aios.manager.jarvis")


class JarvisCommandEngine:
    """Jarvis query executor handling chained/sequenced commands."""

    def split_chained_commands(self, query: str) -> List[str]:
        """Split a compound sentence by sequencing delimiters."""
        # Split by "and then", "then", "after that"
        delimiters = r"\s+and\s+then\s+|\s+then\s+|\s+after\s+that\s*|\s*;\s*"
        parts = re.split(delimiters, query, flags=re.IGNORECASE)
        return [p.strip() for p in parts if p.strip()]

    async def execute_chained_query(self, query: str) -> Dict[str, Any]:
        """Parse text, route intentions, execute sequentially, and aggregate results."""
        commands = self.split_chained_commands(query)
        logger.info(f"Jarvis: splitting compound query '{query}' into {len(commands)} commands: {commands}")
        
        aggregated_results: List[Dict[str, Any]] = []
        voice_scripts: List[str] = []
        success_count = 0
        
        for idx, cmd in enumerate(commands):
            logger.info(f"Jarvis: processing step {idx+1}/{len(commands)}: '{cmd}'")
            
            # Use Manager Parser to extract target employee and structured action attributes
            parsed = await manager_service.parse_and_classify_query(cmd)
            
            # Execute parsed task via orchestrator dispatch
            res: ExecutionResult = await manager_service.dispatch_task(
                target_employee=parsed["target_employee"],
                action=parsed["action"],
                parameters=parsed["parameters"],
                priority=parsed["priority"]
            )
            
            aggregated_results.append({
                "command": cmd,
                "target_employee": parsed["target_employee"],
                "action": parsed["action"],
                "status": res.status,
                "output_data": res.output_data,
                "error_message": res.error_message
            })
            
            if res.status == "SUCCESS":
                success_count += 1
                summary = res.output_data.get("executive_summary") or res.output_data.get("summary") or f"Task '{parsed['action']}' completed by {res.employee_name}."
                voice_scripts.append(summary)
            else:
                err_msg = res.error_message or "Execution failed."
                voice_scripts.append(f"Failed at step: '{cmd}' due to: {err_msg}")
                # Break chain execution on step failure
                break

        final_voice_script = " ".join(voice_scripts)
        status = "SUCCESS" if success_count == len(commands) else "FAILED"
        
        return {
            "status": status,
            "steps_executed": len(aggregated_results),
            "results": aggregated_results,
            "voice_confirmation": final_voice_script
        }


# Singleton engine instance
jarvis_engine = JarvisCommandEngine()
