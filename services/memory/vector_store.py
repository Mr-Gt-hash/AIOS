"""
AIOS ChromaDB/SQLite Vector Store Memory Controller
Provides vector-like search and long-term memory operations using SQLite.
"""
import sqlite3
import json
from typing import Dict, Any, List
from shared.utils import get_logger

logger = get_logger("aios.memory.vector")

class VectorStore:
    def __init__(self, db_path: str = "data/memory.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vector_memories (
                doc_id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                metadata TEXT,
                tokens_list TEXT
            )
        """)
        conn.commit()
        conn.close()

    def _tokenize(self, text: str) -> List[str]:
        # Simple normalization tokenizer
        return [w.strip() for w in re.split(r"\W+", text.lower()) if w.strip()]

    def upsert_document(self, doc_id: str, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Save a document memory block and compile structural index parameters."""
        import re
        tokens = list(set([w.strip() for w in re.split(r"\W+", content.lower()) if w.strip()]))
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO vector_memories (doc_id, content, metadata, tokens_list)
            VALUES (?, ?, ?, ?)
        """, (doc_id, content, json.dumps(metadata or {}), json.dumps(tokens)))
        conn.commit()
        conn.close()
        logger.info(f"VectorStore: Upserted document '{doc_id}' into long-term memory.")
        return {"status": "SUCCESS", "doc_id": doc_id}

    def query_similarity(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Calculate Jaccard coefficient text similarities across memory collections."""
        import re
        q_tokens = set([w.strip() for w in re.split(r"\W+", query.lower()) if w.strip()])
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT doc_id, content, metadata, tokens_list FROM vector_memories")
        rows = cursor.fetchall()
        conn.close()

        results = []
        for doc_id, content, metadata_str, tokens_str in rows:
            doc_tokens = set(json.loads(tokens_str))
            intersection = q_tokens.intersection(doc_tokens)
            union = q_tokens.union(doc_tokens)
            score = len(intersection) / len(union) if union else 0.0
            
            results.append({
                "doc_id": doc_id,
                "content": content,
                "metadata": json.loads(metadata_str),
                "score": round(score, 3)
            })

        # Sort descending by Jaccard similarity score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

# Singleton instance
vector_store = VectorStore()
