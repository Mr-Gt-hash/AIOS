"""
AIOS Agents Roster (v2.0)
Wrapper for agents/registry.py to maintain backward-compatibility.
"""
from __future__ import annotations

from typing import Any, Dict, List
from agents.base_agent import BaseAgent
from agents.registry import get_roster_registry, get_agent_from_registry, list_registry_agents

# Keep profiles for backward compatibility
def get_roster() -> Dict[str, BaseAgent]:
    return get_roster_registry()

def get_agent(employee_id: str) -> BaseAgent:
    return get_agent_from_registry(employee_id)

def list_agents() -> List[Dict[str, Any]]:
    return list_registry_agents()
