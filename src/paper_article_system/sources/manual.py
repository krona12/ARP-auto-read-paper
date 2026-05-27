from __future__ import annotations

from ..models import PaperRecord


class ManualSource:
    def __init__(self, config: dict):
        self.config = config

    def fetch(self, limit: int) -> list[PaperRecord]:
        source_cfg = self.config.get("sources", {}).get("manual", {})
        papers = source_cfg.get("papers") or []
        records: list[PaperRecord] = []
        for item in papers:
            if not item.get("pdf_url"):
                continue
            records.append(
                PaperRecord(
                    id=item.get("id") or f"manual:{len(records) + 1}",
                    title=item.get("title") or "Untitled Paper",
                    authors=item.get("authors") or [],
                    abstract=item.get("abstract") or "",
                    pdf_url=item["pdf_url"],
                    html_url=item.get("html_url") or item.get("project_url") or "",
                    source=item.get("source") or "manual",
                    venue=item.get("venue") or "",
                    published=str(item.get("published") or ""),
                    tags=item.get("tags") or [],
                    extra={
                        key: value
                        for key, value in item.items()
                        if key
                        not in {
                            "id",
                            "title",
                            "authors",
                            "abstract",
                            "pdf_url",
                            "html_url",
                            "source",
                            "venue",
                            "published",
                            "tags",
                        }
                    },
                )
            )
            if len(records) >= limit:
                break
        return records
