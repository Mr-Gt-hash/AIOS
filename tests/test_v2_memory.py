import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.memory.service import MemoryService
from shared.schemas import MemoryEntry, MemoryQuery
from shared.utils import utc_now_iso


def test_memory_crud_and_search_flow():
    test_db = "memory_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    service = MemoryService(db_path=test_db)
    
    # Create memory
    entry = MemoryEntry(
        memory_id="mem-01",
        owner_id="seo_ai",
        memory_type="project",
        content="SEO strategy checklist: keyword research, meta tags, and internal linking.",
        embedding=[0.1, 0.2, 0.3],
        metadata={"project_name": "AIOS Launch"},
        created_at=utc_now_iso()
    )
    res = service.create_memory(entry)
    assert res.memory_id == "mem-01"
    
    # Retrieve
    retrieved = service.get_memory("mem-01")
    assert retrieved is not None
    assert retrieved.content == entry.content
    assert retrieved.metadata["project_name"] == "AIOS Launch"
    
    # Update
    updated = service.update_memory("mem-01", "Updated content description", {"version": 2})
    assert updated is not None
    assert updated.content == "Updated content description"
    assert updated.metadata["version"] == 2
    assert updated.metadata["project_name"] == "AIOS Launch"
    
    # Search
    query = MemoryQuery(
        owner_id="seo_ai",
        query_text="Updated content",
        top_k=5
    )
    search_results = service.search_memories(query)
    assert len(search_results) == 1
    assert search_results[0].memory_id == "mem-01"
    
    # Search no match
    query_no_match = MemoryQuery(
        owner_id="seo_ai",
        query_text="nonexistent keyword search",
        top_k=5
    )
    assert len(service.search_memories(query_no_match)) == 0
    
    # Delete
    assert service.delete_memory("mem-01") is True
    assert service.get_memory("mem-01") is None
    
    if os.path.exists(test_db):
        os.remove(test_db)


def test_memory_cleanup():
    test_db = "memory_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    service = MemoryService(db_path=test_db)
    
    # Create persistent project memory
    service.create_memory(MemoryEntry(
        memory_id="mem-p",
        owner_id="ceo_ai",
        memory_type="project",
        content="Important strategic plan",
        created_at=utc_now_iso()
    ))
    
    # Create transient session memory
    service.create_memory(MemoryEntry(
        memory_id="mem-t",
        owner_id="ceo_ai",
        memory_type="session",
        content="Temporary user session key logs",
        created_at=utc_now_iso()
    ))
    
    # Run cleanup
    cleaned = service.cleanup_old_memories()
    assert cleaned == 1
    
    assert service.get_memory("mem-p") is not None
    assert service.get_memory("mem-t") is None
    
    if os.path.exists(test_db):
        os.remove(test_db)
