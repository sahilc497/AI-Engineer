import io
import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("app.rag.parser")

class DocumentParser:
    """
    Parses PDF, DOCX, TXT, JSON, and source code files into raw text.
    """

    @staticmethod
    def parse_bytes(file_bytes: bytes, filename: str) -> str:
        ext = Path(filename).suffix.lower()

        try:
            if ext == ".pdf":
                return DocumentParser._parse_pdf(file_bytes)
            elif ext in [".docx", ".doc"]:
                return DocumentParser._parse_docx(file_bytes)
            elif ext == ".json":
                return DocumentParser._parse_json(file_bytes)
            else:
                # Text or source code (.txt, .md, .py, .yml, .yaml, .csv, etc.)
                return file_bytes.decode("utf-8", errors="replace")
        except Exception as e:
            logger.error(f"Failed to parse document '{filename}': {e}")
            return file_bytes.decode("utf-8", errors="replace")

    @staticmethod
    def _parse_pdf(file_bytes: bytes) -> str:
        try:
            from pypdf import PdfReader
            stream = io.BytesIO(file_bytes)
            reader = PdfReader(stream)
            text_pages = []
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_pages.append(f"--- Page {i+1} ---\n{page_text}")
            return "\n\n".join(text_pages)
        except Exception as e:
            logger.warning(f"Error extracting PDF text: {e}")
            return ""

    @staticmethod
    def _parse_docx(file_bytes: bytes) -> str:
        try:
            import docx
            stream = io.BytesIO(file_bytes)
            doc = docx.Document(stream)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(paragraphs)
        except Exception as e:
            logger.warning(f"Error extracting DOCX text: {e}")
            return ""

    @staticmethod
    def _parse_json(file_bytes: bytes) -> str:
        try:
            data = json.loads(file_bytes.decode("utf-8", errors="replace"))
            return json.dumps(data, indent=2)
        except Exception as e:
            logger.warning(f"Error parsing JSON: {e}")
            return file_bytes.decode("utf-8", errors="replace")
