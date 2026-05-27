from __future__ import annotations

from urllib.parse import urljoin

import requests

from ..models import PaperRecord


class OpenReviewSource:
    endpoint = "https://api2.openreview.net/notes"

    def __init__(self, config: dict):
        self.config = config

    def fetch(self, limit: int) -> list[PaperRecord]:
        source_cfg = self.config.get("sources", {}).get("openreview", {})
        venue_ids = source_cfg.get("venue_ids") or []
        papers: list[PaperRecord] = []
        per_venue = max(1, limit // max(1, len(venue_ids)))
        for venue_id in venue_ids:
            papers.extend(self._fetch_venue(venue_id, per_venue))
            if len(papers) >= limit:
                break
        return papers[:limit]

    def _fetch_venue(self, venue_id: str, limit: int) -> list[PaperRecord]:
        params = {
            "content.venueid": venue_id,
            "limit": str(limit),
            "details": "presentation,writable",
        }
        response = requests.get(self.endpoint, params=params, timeout=45)
        response.raise_for_status()
        notes = response.json().get("notes", [])
        papers: list[PaperRecord] = []
        for note in notes:
            content = note.get("content") or {}
            title = _content_value(content, "title") or "Untitled OpenReview Paper"
            abstract = _content_value(content, "abstract")
            authors = _content_value(content, "authors") or []
            if isinstance(authors, str):
                authors = [authors]
            note_id = note.get("id", "")
            pdf_value = _content_value(content, "pdf")
            pdf_url = urljoin("https://openreview.net", pdf_value) if pdf_value else f"https://openreview.net/pdf?id={note_id}"
            papers.append(
                PaperRecord(
                    id=f"openreview:{note_id}",
                    title=title,
                    authors=authors,
                    abstract=abstract,
                    pdf_url=pdf_url,
                    html_url=f"https://openreview.net/forum?id={note_id}",
                    source="openreview",
                    venue=venue_id,
                    published=str(note.get("pdate") or note.get("cdate") or ""),
                    tags=[venue_id],
                    extra={"venue_id": venue_id},
                )
            )
        return papers


def _content_value(content: dict, key: str):
    value = content.get(key)
    if isinstance(value, dict) and "value" in value:
        return value["value"]
    return value
