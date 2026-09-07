import re
from typing import List
from app.config import settings

class TextChunker:
    """
    Chunks text with configurable chunk size and overlap.
    """

    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None
    ):
        self.chunk_size = chunk_size or settings.RAG_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.RAG_CHUNK_OVERLAP

    def chunk_text(self, text: str) -> List[str]:
        if not text:
            return []

        # Clean text
        text = text.replace("\r\n", "\n")
        if len(text) <= self.chunk_size:
            return [text.strip()]

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            if end >= text_length:
                chunk = text[start:].strip()
                if chunk:
                    chunks.append(chunk)
                break

            # Try to break on a newline or period near the end
            break_point = text.rfind("\n", start + self.chunk_size // 2, end)
            if break_point == -1:
                break_point = text.rfind(". ", start + self.chunk_size // 2, end)
                if break_point != -1:
                    break_point += 1  # include the period

            if break_point == -1:
                break_point = end

            chunk = text[start:break_point].strip()
            if chunk:
                chunks.append(chunk)

            # Advance by chunk_size - chunk_overlap
            start = max(start + 1, break_point - self.chunk_overlap)

        return chunks
