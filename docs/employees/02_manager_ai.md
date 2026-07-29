# AI Employee Blueprint: Manager AI (Employee #02)

## Overview
- **Employee ID**: `emp-02-manager`
- **Name**: Manager AI
- **Tier**: Tier 1 - Operations & Sprint Velocity
- **Status**: Production Ready (Phase 3)

---

## Purpose
The **Manager AI** tracks operational sprint task velocity, resolves cross-employee bottlenecks, and ensures high-quality delivery across sub-tier AI employees.

---

## Responsibilities
1. **Sprint Task Tracking**: Monitor execution velocity of operational tasks across the AI employee cluster.
2. **Bottleneck Resolution**: Identify inter-agent dependency blocks and re-assign tasks.
3. **Escalation Management**: Summarize sprint risks and escalate critical items to CEO AI.

---

## Inputs & Outputs
- **Input**: `TaskInput` containing sprint ID and active task dependencies.
- **Output**: `ExecutionResult` containing `sprint_status`, `completed_tasks`, `bottlenecks`, and `sprint_velocity` KPI.
