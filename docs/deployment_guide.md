# AIOS Phase 5 Documentation: Free Cloud & AWS Free Tier Deployment Guide

## Overview
AIOS is engineered to run seamlessly on **AWS Free Tier** and zero-cost cloud hosting providers (Vercel, Render.com, Supabase Free Tier) with **strict cost control guardrails** enforcing a $0.00 / month cost threshold.

---

## 1. AWS Cost Control Policy ($0.00 Budget Cap)

To guarantee zero unexpected AWS bills:
1. Copy the budget policy template from `deployment/aws_budget_cost_control.json`.
2. Apply the policy via AWS CLI:
   ```bash
   aws budgets create-budget \
       --account-id YOUR_AWS_ACCOUNT_ID \
       --budget file://deployment/aws_budget_cost_control.json
   ```
3. This creates a hard alert at **$0.01** actual spend and sends instant email alarms to pause instances before billing occurs.

---

## 2. AWS Free Tier Container Setup

- **Compute**: AWS ECS Fargate using the Free Tier Task Definition (`deployment/aws_ecs_free_tier_task.json`) allocated at **0.25 vCPU** and **512 MB RAM**.
- **EC2 Alternative**: AWS EC2 `t2.micro` or `t3.micro` instance (750 hours/month 100% Free).

### Launching on AWS ECS Fargate
```bash
aws ecs register-task-definition --cli-input-json file://deployment/aws_ecs_free_tier_task.json
```

---

## 3. Recommended 100% Free Cloud Hosting Stack

If you prefer zero AWS credit card usage, deploy on this free-forever cloud stack:

| Component | Free Cloud Provider | Free Tier Specification |
|---|---|---|
| **Frontend UI** | **Vercel** | Unlimited Next.js edge deployments |
| **Backend Core API** | **Render.com** | Free web service instance |
| **Database & Vector Memory** | **Supabase** | 500MB PostgreSQL + `pgvector` memory engine |
| **n8n Orchestration** | **Local Docker / AWS Free Tier** | 100% self-hosted |

---

## 4. Local Deployment with Docker Compose

Run the complete AIOS ecosystem locally using Docker Compose:
```bash
docker-compose -f deployment/docker-compose.yml up -d
```
Access points:
- **FastAPI Core**: `http://localhost:8000/docs`
- **n8n Workflow Engine**: `http://localhost:5678`
- **Next.js Dashboard**: `http://localhost:3000`
