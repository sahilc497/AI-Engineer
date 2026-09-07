import logging
from pathlib import Path
from typing import Dict, Any
from app.rag.parser import DocumentParser
from app.rag.chunker import TextChunker
from app.rag.vector_store import VectorStore

logger = logging.getLogger("app.rag.ingest")

class IngestionPipeline:
    """
    Coordinates document parsing, chunking, embedding, and vector persistence.
    """

    def __init__(self):
        self.parser = DocumentParser()
        self.chunker = TextChunker()
        self.vector_store = VectorStore()

    async def ingest_file(
        self,
        file_bytes: bytes,
        filename: str,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        ext = Path(filename).suffix.lower().lstrip(".")
        text = self.parser.parse_bytes(file_bytes, filename)

        if not text.strip():
            logger.warning(f"No extractable text found in file {filename}")
            return {"filename": filename, "status": "empty", "chunks": 0}

        chunks = self.chunker.chunk_text(text)
        num_chunks = await self.vector_store.add_documents(
            filename=filename,
            file_type=ext,
            chunks=chunks,
            metadata=metadata
        )

        return {
            "filename": filename,
            "status": "success",
            "chunks": num_chunks,
            "text_length": len(text)
        }
