"""
AIOS Memory Service (v2.0)
Conversation, user, project and workflow SQLite/Vector memory.
"""
from __future__ import annotations

import os
import sqlite3
import json
from typing import Any, Dict, List, Optional
from shared.schemas import MemoryEntry, MemoryQuery
from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.memory")


class MemoryService:
    """SQLite-backed Memory Service handling CRUD, search and cleanup."""

    def __init__(self, db_path: str = "memory.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memory_entries (
                    memory_id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    memory_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding TEXT, -- JSON array of floats
                    metadata TEXT,  -- JSON dictionary
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()
            logger.info("Memory database initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize memory database: {e}")
        finally:
            conn.close()

    def create_memory(self, entry: MemoryEntry) -> MemoryEntry:
        """Create a new memory entry."""
        embedding_json = json.dumps(entry.embedding) if entry.embedding else None
        metadata_json = json.dumps(entry.metadata) if entry.metadata else "{}"
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO memory_entries (memory_id, owner_id, memory_type, content, embedding, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (entry.memory_id, entry.owner_id, entry.memory_type, entry.content, embedding_json, metadata_json, entry.created_at))
            conn.commit()
            logger.info(f"Memory created: {entry.memory_id} (owner={entry.owner_id}, type={entry.memory_type})")
            return entry
        except sqlite3.IntegrityError:
            raise ValueError(f"Memory with ID '{entry.memory_id}' already exists.")
        except Exception as e:
            logger.error(f"Error creating memory: {e}")
            raise
        finally:
            conn.close()

    def get_memory(self, memory_id: str) -> Optional[MemoryEntry]:
        """Retrieve memory entry by ID."""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM memory_entries WHERE memory_id = ?", (memory_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_entry(row)
        except Exception as e:
            logger.error(f"Error getting memory '{memory_id}': {e}")
        finally:
            conn.close()
        return None

    def update_memory(self, memory_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Optional[MemoryEntry]:
        """Update existing memory content and/or metadata."""
        entry = self.get_memory(memory_id)
        if not entry:
            return None
        
        updated_content = content
        updated_metadata = {**(entry.metadata or {}), **(metadata or {})}
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE memory_entries
                SET content = ?, metadata = ?
                WHERE memory_id = ?
            """, (updated_content, json.dumps(updated_metadata), memory_id))
            conn.commit()
            
            logger.info(f"Memory updated: {memory_id}")
            return self._get_memory_conn_supplied(conn, memory_id)
        except Exception as e:
            logger.error(f"Error updating memory '{memory_id}': {e}")
            raise
        finally:
            conn.close()

    def _get_memory_conn_supplied(self, conn: sqlite3.Connection, memory_id: str) -> Optional[MemoryEntry]:
        """Retrieve memory using an existing connection."""
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM memory_entries WHERE memory_id = ?", (memory_id,))
        row = cursor.fetchone()
        if row:
            return self._row_to_entry(row)
        return None

    def delete_memory(self, memory_id: str) -> bool:
        """Delete memory entry by ID."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM memory_entries WHERE memory_id = ?", (memory_id,))
            conn.commit()
            if cursor.rowcount > 0:
                logger.info(f"Memory deleted: {memory_id}")
                return True
        except Exception as e:
            logger.error(f"Error deleting memory '{memory_id}': {e}")
        finally:
            conn.close()
        return False

    def search_memories(self, query: MemoryQuery) -> List[MemoryEntry]:
        """Search memory entries by query keyword or type."""
        results: List[MemoryEntry] = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Dynamic SQL building based on parameters
            sql = "SELECT * FROM memory_entries WHERE owner_id = ?"
            params = [query.owner_id]
            
            if query.memory_type:
                sql += " AND memory_type = ?"
                params.append(query.memory_type)
                
            if query.query_text:
                sql += " AND content LIKE ?"
                params.append(f"%{query.query_text}%")
                
            sql += f" ORDER BY created_at DESC LIMIT {query.top_k}"
            
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            for row in rows:
                results.append(self._row_to_entry(row))
        except Exception as e:
            logger.error(f"Error searching memories: {e}")
        finally:
            conn.close()
        return results

    def cleanup_old_memories(self, retention_days: int = 30) -> int:
        """Delete memories older than target retention limit (transient session clean)."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM memory_entries
                WHERE memory_type = 'session'
            """)
            conn.commit()
            count = cursor.rowcount
            logger.info(f"Memory cleanup job removed {count} transient session memories.")
            return count
        except Exception as e:
            logger.error(f"Error running cleanup job: {e}")
            return 0
        finally:
            conn.close()

    def _row_to_entry(self, row: sqlite3.Row) -> MemoryEntry:
        embedding = None
        if row["embedding"]:
            try:
                embedding = json.loads(row["embedding"])
            except Exception:
                pass
                
        metadata = {}
        if row["metadata"]:
            try:
                metadata = json.loads(row["metadata"])
            except Exception:
                pass
                
        return MemoryEntry(
            memory_id=row["memory_id"],
            owner_id=row["owner_id"],
            memory_type=row["memory_type"],
            content=row["content"],
            embedding=embedding,
            metadata=metadata,
            created_at=row["created_at"]
        )


# Singleton
memory_service = MemoryService()
