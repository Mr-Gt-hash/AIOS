"""
AIOS Manager Service Package (v2.0)
Re-exports orchestrator for clean package imports.
"""
from services.manager.orchestrator import ManagerService, SprintTracker, ApprovalManager, manager_service

__all__ = ["ManagerService", "SprintTracker", "ApprovalManager", "manager_service"]
