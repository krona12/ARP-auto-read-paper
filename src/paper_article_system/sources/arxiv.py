from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

import requests

from ..models import PaperRecord


ATOM = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


class ArxivSource:
    endpoint = "https://export.arxiv.org/api/query"

    def __init__(self, config: dict):
        self.config = config

    def fetch(self, limit: int) -> list[PaperRecord]:
        source_cfg = self.config.get("sources", {}).get("arxiv", {})
        scope = self.config.get("scope", {})
        query = source_cfg.get("query") or self._build_query(scope)
        params = {
            "search_query": query,
            "start": "0",
            "max_results": str(limit),
            "sortBy": source_cfg.get("sort_by", "submittedDate"),
            "sortOrder": source_cfg.get("sort_order", "descending"),
        }
        response = requests.get(self.endpoint, params=params, timeout=45)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        papers: list[PaperRecord] = []
        for entry in root.findall("atom:entry", ATOM):
            arxiv_id_url = _text(entry, "atom:id")
            title = _clean(_text(entry, "atom:title"))
            abstract = _clean(_text(entry, "atom:summary"))
            authors = [_clean(author.findtext("atom:name", default="", namespaces=ATOM)) for author in entry.findall("atom:author", ATOM)]
            published = _text(entry, "atom:published")[:10]
            pdf_url = ""
            html_url = arxiv_id_url
            for link in entry.findall("atom:link", ATOM):
                if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                    pdf_url = link.attrib.get("href", "")
                elif link.attrib.get("rel") == "alternate":
                    html_url = link.attrib.get("href", html_url)
            categories = [cat.attrib.get("term", "") for cat in entry.findall("atom:category", ATOM)]
            arxiv_id = arxiv_id_url.rstrip("/").split("/")[-1]
            papers.append(
                PaperRecord(
                    id=f"arxiv:{arxiv_id}",
                    title=title,
                    authors=[item for item in authors if item],
                    abstract=abstract,
                    pdf_url=pdf_url or arxiv_id_url.replace("/abs/", "/pdf/"),
                    html_url=html_url,
                    source="arxiv",
                    venue="arXiv",
                    published=published,
                    tags=categories,
                    extra={"arxiv_id": arxiv_id, "query": query},
                )
            )
        return papers

    def _build_query(self, scope: dict) -> str:
        categories = scope.get("categories") or []
        keywords_any = scope.get("keywords_any") or []
        keywords_all = scope.get("keywords_all") or []
        date_from = scope.get("date_from") or ""

        parts: list[str] = []
        if categories:
            parts.append("(" + " OR ".join(f"cat:{item}" for item in categories) + ")")
        if keywords_any:
            parts.append("(" + " OR ".join(_all_field(item) for item in keywords_any) + ")")
        for keyword in keywords_all:
            parts.append(_all_field(keyword))
        if date_from:
            try:
                begin = datetime.fromisoformat(str(date_from)).strftime("%Y%m%d0000")
                parts.append(f"submittedDate:[{begin} TO 999912312359]")
            except ValueError:
                pass
        return " AND ".join(parts) if parts else "all:machine learning"


def _all_field(keyword: str) -> str:
    clean = keyword.strip().replace('"', "")
    if re.search(r"\s", clean):
        return f'all:"{clean}"'
    return f"all:{clean}"


def _text(entry, path: str) -> str:
    return entry.findtext(path, default="", namespaces=ATOM)


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", urllib.parse.unquote(value or "")).strip()
