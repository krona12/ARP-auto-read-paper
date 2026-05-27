from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class PaperRecord:
    id: str
    title: str
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    pdf_url: str = ""
    html_url: str = ""
    source: str = ""
    venue: str = ""
    published: str = ""
    tags: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PaperRecord":
        allowed = cls.__dataclass_fields__.keys()
        payload = {key: data.get(key) for key in allowed if key in data}
        payload.setdefault("id", data.get("id") or data.get("title", "paper"))
        payload.setdefault("title", data.get("title", "Untitled Paper"))
        payload.setdefault("authors", data.get("authors") or [])
        payload.setdefault("tags", data.get("tags") or [])
        payload.setdefault("extra", data.get("extra") or {})
        return cls(**payload)


@dataclass
class FigureCandidate:
    path: str
    page: int
    caption: str = ""
    kind: str = "page_crop"
    score: float = 0.0
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def file(self) -> Path:
        return Path(self.path)


@dataclass
class ProcessResult:
    paper: PaperRecord
    paper_dir: str
    pdf_path: str
    text_path: str
    figures: list[FigureCandidate]
    article_path: str
    metadata_path: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["paper"] = self.paper.to_dict()
        data["figures"] = [item.to_dict() for item in self.figures]
        return data
