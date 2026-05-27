from __future__ import annotations

import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from ..models import PaperRecord


class CVFSource:
    def __init__(self, config: dict):
        self.config = config

    def fetch(self, limit: int) -> list[PaperRecord]:
        source_cfg = self.config.get("sources", {}).get("cvf", {})
        proceedings = source_cfg.get("proceedings") or []
        papers: list[PaperRecord] = []
        for item in proceedings:
            papers.extend(self._fetch_proceeding(item, limit - len(papers)))
            if len(papers) >= limit:
                break
        return papers[:limit]

    def _fetch_proceeding(self, item: dict | str, limit: int) -> list[PaperRecord]:
        if isinstance(item, str):
            name = item
            url = f"https://openaccess.thecvf.com/{item}?day=all"
        else:
            name = item.get("name") or item.get("venue") or "CVF"
            url = item.get("url") or f"https://openaccess.thecvf.com/{name}?day=all"

        response = requests.get(url, timeout=45, headers={"User-Agent": "paper-article-system/0.1"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        papers: list[PaperRecord] = []

        for title_node in soup.select("dt.ptitle"):
            title_link = title_node.find("a")
            if not title_link:
                continue
            title = re.sub(r"\s+", " ", title_link.get_text(" ", strip=True))
            html_url = urljoin(url, title_link.get("href", ""))
            dd = title_node.find_next_sibling("dd")
            authors = []
            if dd:
                authors = [part.strip() for part in dd.get_text(" ", strip=True).split(",") if part.strip()]
            pdf_url = ""
            for sibling in title_node.find_all_next("dd"):
                link = sibling.find("a", string=re.compile("pdf", re.IGNORECASE))
                if link:
                    pdf_url = urljoin(url, link.get("href", ""))
                    break
                if sibling.find_previous_sibling("dt", class_="ptitle") is not title_node:
                    break
            papers.append(
                PaperRecord(
                    id=f"cvf:{name}:{len(papers) + 1}",
                    title=title,
                    authors=authors,
                    abstract="",
                    pdf_url=pdf_url,
                    html_url=html_url,
                    source="cvf",
                    venue=name,
                    published=_year_from_name(name),
                    tags=[name],
                    extra={"proceeding_url": url},
                )
            )
            if len(papers) >= limit:
                break
        return papers


def _year_from_name(name: str) -> str:
    match = re.search(r"(20\d{2})", name)
    return match.group(1) if match else ""
