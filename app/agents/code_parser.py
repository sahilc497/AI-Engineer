"""
Shared parser utilities for extracting multi-file Python code dictionaries
from LLM responses in either JSON format or plain-text `=== FILE: path ===` blocks.
"""

import ast
import json
import re
from typing import Dict, Optional, Tuple


def strip_markdown_fence(text: str) -> str:
    """Remove outer ```json / ``` markdown fences if present."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        parts = cleaned.split("```", 2)
        if len(parts) >= 2:
            inner = parts[1]
            if inner.lower().startswith("json"):
                inner = inner[4:]
            elif inner.lower().startswith("python"):
                inner = inner[6:]
            cleaned = inner
    return cleaned.strip()


def extract_files_dict(
    raw_text: str,
    allowed_prefixes: Tuple[str, ...] = ("src/", "tests/"),
) -> Optional[Dict[str, str]]:
    """
    Extract a `{relative_file_path: file_content}` dict from an LLM response.

    Supports:
    1. Strict or relaxed JSON object (`{"src/main.py": "..."}`).
    2. Regex recovery for partially escaped JSON strings.
    3. Plain-text `=== FILE: path ===` blocks (immune to JSON escaping issues).
    """
    if not raw_text or not raw_text.strip():
        return None

    cleaned = strip_markdown_fence(raw_text)

    # 1. JSON parse (strict then relaxed)
    for strict in (True, False):
        try:
            parsed = json.loads(cleaned, strict=strict)
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
                parsed = parsed[0]
            if isinstance(parsed, dict) and parsed:
                filtered = {
                    str(k).strip(): str(v)
                    for k, v in parsed.items()
                    if any(str(k).strip().startswith(p) for p in allowed_prefixes)
                }
                if filtered:
                    return filtered
        except Exception:
            pass

    # 2. Plain-text === FILE: path === blocks
    prefix_alt = "|".join(re.escape(p) for p in allowed_prefixes)
    block_pattern = rf"===\s*FILE:\s*((?:{prefix_alt})[^\n=]+?)\s*===\s*(?:```(?:python|py)?\s*)?(.*?)(?:\s*```)?\s*(?====\s*FILE:|===\s*END\s*FILE|\Z)"
    block_matches = re.findall(block_pattern, raw_text, re.DOTALL | re.IGNORECASE)
    if block_matches:
        result = {}
        for path, body in block_matches:
            clean_path = path.strip().replace("\\", "/")
            clean_body = body.strip()
            if clean_body:
                result[clean_path] = clean_body + "\n"
        if result:
            return result

    # 3. Regex fallback for JSON-formatted file pairs
    json_pattern = rf'"((?:{prefix_alt})[^"]+)"\s*:\s*"((?:[^"\\]|\\.)*)"'
    matches = re.findall(json_pattern, cleaned, re.DOTALL)
    if matches:
        result = {}
        for path, escaped in matches:
            try:
                content = json.loads(f'"{escaped}"')
            except Exception:
                content = escaped.encode().decode("unicode_escape", errors="replace")
            if content.strip():
                result[path.strip().replace("\\", "/")] = content
        if result:
            return result

    return None


def is_valid_python_map(files: Dict[str, str]) -> Tuple[bool, Optional[str]]:
    """Quick AST syntax sanity check across all .py files in a generated map."""
    for path, content in files.items():
        if not path.endswith(".py"):
            continue
        try:
            ast.parse(content, filename=path)
        except SyntaxError as exc:
            return False, f"{path}:{exc.lineno}: {exc.msg}"
    return True, None
