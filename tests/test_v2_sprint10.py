import pytest
import os
import sys
import sqlite3
import json

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.memory.rag_service import RAGService, compute_embedding, cosine_similarity
from services.manager.orchestrator import ManagerService
from shared.schemas import TaskInput


def test_rag_database_initialization():
    test_db = "auth_rag_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = RAGService(db_path=test_db)

    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert "knowledge_documents" in tables
    assert "knowledge_chunks" in tables

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)


def test_bag_of_words_hash_vectorizer():
    # 1. Similarity of same text
    t1 = "AIOS features dynamic agent context pipelines and SQLite logs."
    v1 = compute_embedding(t1)
    v2 = compute_embedding(t1)
    assert len(v1) == 128
    assert round(cosine_similarity(v1, v2), 4) == 1.0

    # 2. Similarity of similar vs completely different texts
    t_base = "SEO indexing keyword checklist"
    t_similar = "SEO optimization checklist tags"
    t_diff = "Financial accounting profit charts report"

    v_base = compute_embedding(t_base)
    v_sim = compute_embedding(t_similar)
    v_diff = compute_embedding(t_diff)

    score_sim = cosine_similarity(v_base, v_sim)
    score_diff = cosine_similarity(v_base, v_diff)

    assert score_sim > score_diff


def test_knowledge_base_indexing_and_retrieval():
    test_db = "auth_rag_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = RAGService(db_path=test_db)

    # 1. Index document
    content = (
        "AIOS launch checklist details. Make sure all 12 base agents are registered in the registry. "
        "Validate JWT authorization keys. Index the SaaS billing cycles and configure Stripe mock variables."
    )
    doc = service.index_document(title="AIOS Launch Protocol", content=content)
    assert doc.title == "AIOS Launch Protocol"

    # 2. List documents
    docs = service.list_documents()
    assert len(docs) == 1
    assert docs[0].doc_id == doc.doc_id

    # 3. Semantic Cosine Search
    matches = service.semantic_search("AIOS launch checklist base agents", top_k=2)
    assert len(matches) > 0
    assert matches[0]["title"] == "AIOS Launch Protocol"
    assert "Launch" in matches[0]["content"] or "agents" in matches[0]["content"]

    # 4. Scrape index
    scraped = service.scrape_and_index_url("https://google.com/aios-docs")
    assert scraped.source_type == "web"
    
    docs_updated = service.list_documents()
    assert len(docs_updated) == 2

    # 5. Delete document
    service.delete_document(doc.doc_id)
    assert len(service.list_documents()) == 1

    if os.path.exists(test_db):
        os.remove(test_db)


@pytest.mark.asyncio
async def test_manager_task_dispatch_rag_context_injection(monkeypatch):
    """Verifies that RAG search results are automatically injected into dispatch task parameters."""
    # Installs mock RAG database
    test_db = "auth_rag_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    # Index doc
    service = RAGService(db_path=test_db)
    service.index_document(
        title="SEO Strategy Draft",
        content="SEO checklist requires adding Alt tags, descriptive headers, and responsive CSS grids."
    )

    # Mock get_agent execute
    class MockResult:
        task_id = "task-mock-rag-id"
        status = "SUCCESS"
        tokens_used = 150
        executed_at = "2026-08-03T12:00:00Z"
        employee_id = "seo_ai"
        employee_name = "SEO AI"
        output_data = {"summary": "Optimized metadata successfully."}
        error_message = ""

        def dict(self):
            return {"status": self.status}

    class MockAgent:
        async def execute(self, task):
            # Check context RAG data was injected
            assert "context_rag_data" in task.parameters
            assert task.parameters["context_rag_data"][0]["title"] == "SEO Strategy Draft"
            return MockResult()

    def mock_get_agent(eid):
        return MockAgent()

    monkeypatch.setattr("agents.roster.get_agent", mock_get_agent)

    # Point global rag_service to test_db
    monkeypatch.setattr("services.memory.rag_service.rag_service", service)

    # Dispatch task
    manager = ManagerService()
    res = await manager.dispatch_task(
        target_employee="seo_ai",
        action="optimize_site_seo",
        parameters={"url": "https://company.com"}
    )

    assert res.status == "SUCCESS"

    if os.path.exists(test_db):
        os.remove(test_db)


@pytest.mark.asyncio
async def test_orchestrator_multi_agent_collaboration_planning(monkeypatch):
    """Verifies planning pipeline routes to multiple agents and aggregates outputs successfully."""
    # Installs mock RAG database
    test_db = "auth_rag_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = RAGService(db_path=test_db)
    monkeypatch.setattr("services.memory.rag_service.rag_service", service)

    class MockResult:
        def __init__(self, eid):
            self.task_id = "task-mock-plan-id"
            self.status = "SUCCESS"
            self.tokens_used = 80
            self.executed_at = "2026-08-03T12:00:00Z"
            self.employee_id = eid
            self.employee_name = eid.replace("_", " ").upper()
            self.output_data = {"summary": f"Finished execution for {eid}."}
            self.error_message = ""

        def dict(self):
            return {"status": self.status, "employee_id": self.employee_id, "output_data": self.output_data}

    # Mock dispatch_task of ManagerService
    async def mock_dispatch(self, target_employee, action, parameters, priority="NORMAL"):
        res = MockResult(target_employee)
        # Ensure task_id is unique per subtask so aggregate responses checks it properly
        res.task_id = f"task-mock-{target_employee}"
        self._execution_log.append({
            "task_id": res.task_id,
            "employee_id": res.employee_id,
            "employee_name": res.employee_name,
            "status": res.status,
            "output_data": res.output_data,
            "tokens_used": res.tokens_used,
            "executed_at": res.executed_at,
            "error": res.error_message
        })
        return res

    monkeypatch.setattr(ManagerService, "dispatch_task", mock_dispatch)

    manager = ManagerService()
    res = await manager.plan_and_execute_collaborative_task("Create youtube video campaign concept")
    
    assert "plan" in res
    assert len(res["plan"]) == 2
    assert res["plan"][0]["employee"] == "script_ai"
    assert res["plan"][1]["employee"] == "thumbnail_ai"
    assert len(res["results"]) == 2
    assert res["aggregation"]["tasks_completed"] == 2

    if os.path.exists(test_db):
        os.remove(test_db)
