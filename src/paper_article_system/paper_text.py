from __future__ import annotations

import re

from .utils import trim_text_middle


SECTION_ALIASES: dict[str, list[str]] = {
    "abstract": ["abstract"],
    "introduction": ["introduction", "1 introduction"],
    "related_work": ["related work", "background"],
    "method": [
        "method",
        "methodology",
        "approach",
        "proposed method",
        "model",
        "framework",
    ],
    "experiments": ["experiment", "experiments", "evaluation", "results"],
    "limitations": ["limitation", "limitations", "discussion"],
    "conclusion": ["conclusion", "conclusions"],
}


def extract_section_pack(text: str, max_chars_per_section: int = 14000) -> dict[str, str]:
    lines = text.splitlines()
    headings: list[tuple[int, str]] = []
    heading_re = re.compile(
        r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?"
        r"(abstract|introduction|related work|background|method|methodology|approach|"
        r"proposed method|model|framework|experiment|experiments|evaluation|results|"
        r"limitation|limitations|discussion|conclusion|conclusions)\s*$",
        re.IGNORECASE,
    )
    for idx, line in enumerate(lines):
        clean = re.sub(r"\s+", " ", line.strip())
        if heading_re.match(clean):
            headings.append((idx, clean.lower()))

    sections: dict[str, str] = {}
    for pos, (start_idx, heading) in enumerate(headings):
        end_idx = headings[pos + 1][0] if pos + 1 < len(headings) else len(lines)
        chunk = "\n".join(lines[start_idx:end_idx]).strip()
        canonical = _canonical_heading(heading)
        if canonical and canonical not in sections:
            sections[canonical] = trim_text_middle(chunk, max_chars_per_section)

    if len(sections) < 3:
        # PDF text often destroys headings; keep robust windows so the model still
        # sees the abstract-ish front matter, middle methods, and final experiments.
        total = len(text)
        window = min(max_chars_per_section, max(8000, total // 4))
        sections.setdefault("front_matter", text[:window])
        mid = max(0, total // 2 - window // 2)
        sections.setdefault("middle_context", text[mid : mid + window])
        sections.setdefault("ending_context", text[-window:])

    return sections


def _canonical_heading(heading: str) -> str:
    for canonical, aliases in SECTION_ALIASES.items():
        if any(alias == heading or alias in heading for alias in aliases):
            return canonical
    return ""
