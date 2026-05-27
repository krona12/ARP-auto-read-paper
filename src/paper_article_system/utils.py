from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


def now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def ensure_dir(path: str | Path) -> Path:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def safe_slug(value: str, max_len: int = 90) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", ascii_text).strip("-").lower()
    if not slug:
        slug = re.sub(r"\s+", "-", value.strip())[:max_len] or "paper"
    return slug[:max_len].strip("-") or "paper"


def write_json(path: str | Path, data: Any) -> Path:
    target = Path(path)
    ensure_dir(target.parent)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def write_text(path: str | Path, value: str) -> Path:
    target = Path(path)
    ensure_dir(target.parent)
    target.write_text(value, encoding="utf-8")
    return target


def trim_text_middle(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    keep = max_chars // 2
    return (
        text[:keep]
        + "\n\n[... middle of paper text omitted for context budget ...]\n\n"
        + text[-keep:]
    )


def unique_by(items: Iterable[Any], key_fn) -> list[Any]:
    seen: set[str] = set()
    unique: list[Any] = []
    for item in items:
        key = (key_fn(item) or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def extract_json_object(text: str) -> dict[str, Any] | None:
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidates = [fenced.group(1)] if fenced else []
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        candidates.append(text[start : end + 1])
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    return None


def make_relative_path(target: str | Path, base_file: str | Path) -> str:
    try:
        rel = Path(target).resolve().relative_to(Path(base_file).resolve().parent)
    except ValueError:
        rel = Path(target).resolve()
    return rel.as_posix()
