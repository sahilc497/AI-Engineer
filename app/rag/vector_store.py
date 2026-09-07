import logging
import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy import select
from app.database.connection import get_engine, AsyncSessionLocal
from app.database.models import KnowledgeDocument
from app.llm.factory import get_llm_provider
from app.config import settings

logger = logging.getLogger("app.rag.vector_store")

class VectorStore:
    """
    Manages vector storage and semantic similarity search using Supabase pgvector / numpy fallback.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    async def add_documents(
        self,
        filename: str,
        file_type: str,
        chunks: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        if not chunks:
            return 0

        # Generate embeddings
        embeddings = await self.llm.generate_embeddings(chunks)

        get_engine()
        async with AsyncSessionLocal() as session:
            for idx, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                doc = KnowledgeDocument(
                    filename=filename,
                    file_type=file_type,
                    chunk_index=idx,
                    content=chunk,
                    metadata_json=metadata or {},
                    embedding=emb
                )
                session.add(doc)
            await session.commit()

        logger.info(f"Ingested {len(chunks)} chunks for {filename} into vector store.")
        return len(chunks)

    async def search(
        self,
        query: str,
        top_k: int = None
    ) -> List[Dict[str, Any]]:
        k = top_k or settings.RAG_TOP_K
        query_embeddings = await self.llm.generate_embeddings([query])
        if not query_embeddings:
            return []
        q_emb = np.array(query_embeddings[0], dtype=np.float32)
        q_norm = np.linalg.norm(q_emb)
        if q_norm == 0:
            q_norm = 1.0

        get_engine()
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(KnowledgeDocument))
            all_docs = result.scalars().all()

        if not all_docs:
            return []

        scored_docs = []
        for doc in all_docs:
            if not doc.embedding:
                continue
            doc_emb = np.array(doc.embedding, dtype=np.float32)
            d_norm = np.linalg.norm(doc_emb)
            if d_norm == 0:
                continue
            # Cosine similarity: (A . B) / (||A|| * ||B||)
            sim = float(np.dot(q_emb, doc_emb) / (q_norm * d_norm))
            scored_docs.append({
                "id": doc.id,
                "filename": doc.filename,
                "file_type": doc.file_type,
                "chunk_index": doc.chunk_index,
                "content": doc.content,
                "similarity": sim
            })

        # Sort descending by similarity
        scored_docs.sort(key=lambda x: x["similarity"], reverse=True)
        return scored_docs[:k]

    async def list_documents(self) -> List[Dict[str, Any]]:
        get_engine()
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(KnowledgeDocument))
            all_docs = result.scalars().all()

        files_summary = {}
        for doc in all_docs:
            if doc.filename not in files_summary:
                files_summary[doc.filename] = {
                    "filename": doc.filename,
                    "file_type": doc.file_type,
                    "chunks": 0,
                    "created_at": doc.created_at.isoformat() if doc.created_at else None
                }
            files_summary[doc.filename]["chunks"] += 1

        return list(files_summary.values())
