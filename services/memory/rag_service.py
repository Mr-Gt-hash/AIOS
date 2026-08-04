"""
AIOS Knowledge Base & RAG Service (v2.0)
Implements document chunking, lightweight semantic hash vectorizers, SQLite storage,
and cosine similarity retrieval.
"""
from __future__ import annotations

import os
import re
import math
import uuid
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.memory.rag")

# ── Models ────────────────────────────────────────────────────────

class KnowledgeDocument(BaseModel):
    doc_id: str
    title: str
    source_type: str  # "upload" | "web"
    source_url: Optional[str] = None
    created_at: str


class KnowledgeChunk(BaseModel):
    chunk_id: str
    doc_id: str
    chunk_index: int
    content: str
    embedding: List[float]
    created_at: str


# ── Text Vectorizer Helper ────────────────────────────────────────

def get_clean_words(text: str) -> List[str]:
    text = text.lower()
    words = re.findall(r"\w+", text)
    stopwords = {"the", "a", "an", "and", "or", "but", "if", "then", "of", "to", "in", "on", "for", "with", "is", "was", "are", "this", "that", "it"}
    return [w for w in words if w not in stopwords and len(w) > 2]

def compute_embedding(text: str, dimensions: int = 128) -> List[float]:
    """Pure-python bag-of-words hash vectorizer with L2 normalization."""
    words = get_clean_words(text)
    vector = [0.0] * dimensions
    if not words:
        # Default fallback vector
        vector[0] = 1.0
        return vector
    for w in words:
        # FNV-1a hash
        h = 2166136261
        for char in w:
            h = (h ^ ord(char)) * 16777619
        idx = (h & 0xffffffff) % dimensions
        vector[idx] += 1.0
    
    # L2 Normalization
    norm = math.sqrt(sum(v*v for v in vector))
    if norm > 0:
        vector = [v / norm for v in vector]
    return vector

def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    if len(v1) != len(v2):
        return 0.0
    return sum(a*b for a, b in zip(v1, v2))


# ── RAG Service Class ─────────────────────────────────────────────

class RAGService:
    """SQLite-backed vector indexing knowledge retriever."""

    def __init__(self, db_path: str = "memory.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Documents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_documents (
                    doc_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_url TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            # Chunks table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    embedding TEXT NOT NULL, -- JSON floats
                    created_at TEXT NOT NULL
                )
            """)
            conn.commit()
            logger.info("Knowledge base schemas initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize knowledge database: {e}")
        finally:
            conn.close()

    # ── CRUD Operations ───────────────────────────────────────────

    def index_document(self, title: str, content: str, source_type: str = "upload", source_url: Optional[str] = None) -> KnowledgeDocument:
        doc_id = f"doc-{uuid.uuid4().hex[:8]}"
        created_at = utc_now_iso()

        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # 1. Insert Document
            cursor.execute("""
                INSERT INTO knowledge_documents (doc_id, title, source_type, source_url, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (doc_id, title, source_type, source_url, created_at))

            # 2. Chunk text (500 chars limit simple overlapping splitter)
            chunks = self._chunk_text(content, chunk_size=500, overlap=100)
            for idx, chunk_text in enumerate(chunks):
                chunk_id = f"chk-{doc_id}-{idx}"
                vector = compute_embedding(chunk_text)
                
                cursor.execute("""
                    INSERT INTO knowledge_chunks (chunk_id, doc_id, chunk_index, content, embedding, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (chunk_id, doc_id, idx, chunk_text, json.dumps(vector), created_at))
            
            conn.commit()
            logger.info(f"Indexed document '{title}' into {len(chunks)} semantic vector chunks.")
            return KnowledgeDocument(doc_id=doc_id, title=title, source_type=source_type, source_url=source_url, created_at=created_at)
        except Exception as e:
            logger.error(f"Failed to index document: {e}")
            raise
        finally:
            conn.close()

    def list_documents(self) -> List[KnowledgeDocument]:
        docs = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM knowledge_documents ORDER BY created_at DESC")
            for r in cursor.fetchall():
                docs.append(KnowledgeDocument(
                    doc_id=r["doc_id"],
                    title=r["title"],
                    source_type=r["source_type"],
                    source_url=r["source_url"],
                    created_at=r["created_at"]
                ))
        except Exception as e:
            logger.error(f"Error loading docs: {e}")
        finally:
            conn.close()
        return docs

    def delete_document(self, doc_id: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM knowledge_chunks WHERE doc_id = ?", (doc_id,))
            cursor.execute("DELETE FROM knowledge_documents WHERE doc_id = ?", (doc_id,))
            conn.commit()
            logger.info(f"Document deleted: {doc_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting doc '{doc_id}': {e}")
            return False
        finally:
            conn.close()

    def semantic_search(self, query_text: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Vector semantic cosine similarity retrieval scoring."""
        query_vector = compute_embedding(query_text)
        
        matches = []
        conn = sqlite3.connect(self.db_path)
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            # Fetch all chunks + document titles
            cursor.execute("""
                SELECT c.chunk_id, c.doc_id, c.content, c.embedding, d.title
                FROM knowledge_chunks c
                JOIN knowledge_documents d ON c.doc_id = d.doc_id
            """)
            for r in cursor.fetchall():
                chunk_vector = json.loads(r["embedding"])
                score = cosine_similarity(query_vector, chunk_vector)
                if score > 0.05: # Simple cosine threshold
                    matches.append({
                        "chunk_id": r["chunk_id"],
                        "doc_id": r["doc_id"],
                        "title": r["title"],
                        "content": r["content"],
                        "score": round(score, 4)
                    })
        except Exception as e:
            logger.error(f"Error during semantic search: {e}")
        finally:
            conn.close()

        # Sort desc by cosine similarity score
        matches = sorted(matches, key=lambda m: m["score"], reverse=True)
        return matches[:top_k]

    def scrape_and_index_url(self, url: str) -> KnowledgeDocument:
        """Simulated scraping + indexing of a URL text content."""
        # Simulated extraction layout
        simulated_title = f"Scraped Resource: {url.split('//')[-1]}"
        simulated_text = (
            f"This content was dynamically fetched from {url}. "
            "AIOS features dynamic agent context pipelines, high velocity sprint completion logs, "
            "role-based security parameters, and custom workspace dispatches. "
            "It utilizes lightweight TF-IDF hash embeddings to run semantic search vector queries."
        )
        return self.index_document(title=simulated_title, content=simulated_text, source_type="web", source_url=url)

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append(text[start:end])
            start += chunk_size - overlap
        return chunks


# Singleton instance
rag_service = RAGService()
