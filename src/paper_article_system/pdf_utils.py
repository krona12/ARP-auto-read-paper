from __future__ import annotations

import re
import shutil
from pathlib import Path
from urllib.parse import urlparse
from collections import defaultdict

import requests

from .models import FigureCandidate
from .utils import ensure_dir, write_json


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 paper-article-system/0.1"
)


def download_pdf(pdf_url: str, dest: str | Path) -> Path:
    target = Path(dest)
    ensure_dir(target.parent)
    if _looks_like_local_path(pdf_url):
        shutil.copyfile(Path(pdf_url), target)
        return target
    response = requests.get(
        pdf_url,
        headers={"User-Agent": USER_AGENT},
        stream=True,
        timeout=60,
    )
    response.raise_for_status()
    with target.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1024 * 256):
            if chunk:
                handle.write(chunk)
    return target


def extract_pdf_text(pdf_path: str | Path, out_path: str | Path, max_pages: int | None = None) -> Path:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required. Install with: pip install -r requirements.txt") from exc

    pdf = fitz.open(str(pdf_path))
    pages = min(len(pdf), max_pages or len(pdf))
    chunks: list[str] = []
    for index in range(pages):
        page = pdf[index]
        chunks.append(f"\n\n=== Page {index + 1} ===\n")
        chunks.append(page.get_text("text"))
    target = Path(out_path)
    ensure_dir(target.parent)
    target.write_text("".join(chunks), encoding="utf-8", errors="ignore")
    return target


def extract_figures(
    pdf_path: str | Path,
    out_dir: str | Path,
    max_figures: int = 6,
    crop_height_ratio: float = 0.55,
) -> list[FigureCandidate]:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required. Install with: pip install -r requirements.txt") from exc

    target_dir = ensure_dir(out_dir)
    pdf = fitz.open(str(pdf_path))
    figures: list[FigureCandidate] = []
    caption_re = re.compile(r"^\s*(fig(?:ure)?\.?|table)\s*\d+", re.IGNORECASE)

    for page_index, page in enumerate(pdf):
        blocks = page.get_text("dict").get("blocks", [])
        for block_index, block in enumerate(blocks):
            text = _block_text(block)
            if not text or not caption_re.match(text):
                continue
            text = _clean_caption_text(_merged_caption_text(blocks, block_index))
            bbox = block.get("bbox", [0, 0, page.rect.width, page.rect.height])
            clip = _caption_clip(page, bbox, crop_height_ratio)
            output = target_dir / f"figure_{len(figures) + 1:02d}_p{page_index + 1}.png"
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=clip, alpha=False)
            pix.save(str(output))
            figures.append(
                FigureCandidate(
                    path=str(output.resolve()),
                    page=page_index + 1,
                    caption=text,
                    kind="caption_crop",
                    score=_figure_score(text),
                    reason="caption matched near rendered page crop",
                )
            )
            if len(figures) >= max_figures:
                write_json(target_dir / "figures.json", [item.to_dict() for item in figures])
                return figures

    if not figures:
        figures = _extract_embedded_images(pdf, target_dir, max_figures)

    figures.sort(key=lambda item: item.score, reverse=True)
    write_json(target_dir / "figures.json", [item.to_dict() for item in figures])
    return figures[:max_figures]


def _extract_embedded_images(pdf, out_dir: Path, max_figures: int) -> list[FigureCandidate]:
    import fitz

    figures: list[FigureCandidate] = []
    for page_index, page in enumerate(pdf):
        for image_index, image in enumerate(page.get_images(full=True)):
            xref = image[0]
            pix = fitz.Pixmap(pdf, xref)
            if pix.width < 240 or pix.height < 160:
                continue
            if pix.n - pix.alpha > 3:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            output = out_dir / f"image_{len(figures) + 1:02d}_p{page_index + 1}_{image_index + 1}.png"
            pix.save(str(output))
            figures.append(
                FigureCandidate(
                    path=str(output.resolve()),
                    page=page_index + 1,
                    caption="",
                    kind="embedded_image",
                    score=float(pix.width * pix.height),
                    reason="large embedded image extracted from PDF",
                )
            )
            if len(figures) >= max_figures:
                return figures
    return figures


def _caption_clip(page, bbox: list[float], crop_height_ratio: float):
    import fitz

    page_width = float(page.rect.width)
    page_height = float(page.rect.height)
    x0, y0, x1, _ = [float(value) for value in bbox]
    mid = page_width / 2
    margin = 48.0

    # Two-column papers frequently place independent figures in each column.
    # Cropping the whole page width mixes neighboring figures, so use the
    # caption column when the caption sits clearly in one column.
    if x1 <= mid + 8:
        clip_x0, clip_x1 = margin, mid - 6
    elif x0 >= mid - 8:
        clip_x0, clip_x1 = mid + 6, page_width - margin
    else:
        clip_x0, clip_x1 = margin, page_width - margin

    crop_top = max(0, y0 - page_height * crop_height_ratio)
    crop_bottom = min(page_height, max(y0, crop_top + 80))
    return fitz.Rect(clip_x0, crop_top, clip_x1, crop_bottom)


def _block_text(block: dict) -> str:
    lines: list[str] = []
    for line in block.get("lines", []):
        spans = line.get("spans", [])
        lines.append("".join(span.get("text", "") for span in spans))
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def _merged_caption_text(blocks: list[dict], start_index: int) -> str:
    start = blocks[start_index]
    caption = _block_text(start)
    bbox = start.get("bbox", [0, 0, 0, 0])
    bottom = float(bbox[3])
    for next_block in blocks[start_index + 1 : start_index + 5]:
        if next_block.get("type") != 0:
            continue
        next_bbox = next_block.get("bbox", [0, 0, 0, 0])
        next_top = float(next_bbox[1])
        if next_top > bottom + 28:
            break
        next_text = _block_text(next_block)
        if re.match(r"^\s*(fig(?:ure)?\.?|table)\s*\d+", next_text, re.IGNORECASE):
            break
        if re.match(r"^\s*[A-Z]\.\s+[A-Z]", next_text):
            break
        caption += " " + next_text
        bottom = max(bottom, float(next_bbox[3]))
    return re.sub(r"\s+", " ", caption).strip()


def _clean_caption_text(caption: str, max_chars: int = 900) -> str:
    caption = re.sub(r"\s+", " ", caption).strip()
    for pattern in (
        r"\bTABLE\s+[IVXLC]+\b",
        r"\bREFERENCES\b",
        r"\bACKNOWLEDGMENTS\b",
        r"\bLimitation\.",
        r"\bFuture works\.",
    ):
        match = re.search(pattern, caption, flags=re.IGNORECASE)
        if match and match.start() > 60:
            caption = caption[: match.start()].rstrip()
            break
    if len(caption) <= max_chars:
        return caption
    boundary = max(
        caption.rfind(". ", 0, max_chars),
        caption.rfind("; ", 0, max_chars),
        caption.rfind("。", 0, max_chars),
    )
    if boundary > 120:
        return caption[: boundary + 1].strip()
    return caption[:max_chars].rstrip() + "..."


def _figure_score(caption: str) -> float:
    keywords = {
        "overview": 5,
        "framework": 5,
        "architecture": 5,
        "pipeline": 4,
        "method": 4,
        "result": 3,
        "comparison": 3,
        "ablation": 3,
        "qualitative": 2,
    }
    score = 1.0
    lower = caption.lower()
    for keyword, weight in keywords.items():
        if keyword in lower:
            score += weight
    return score


def _looks_like_local_path(value: str) -> bool:
    parsed = urlparse(value)
    return not parsed.scheme or parsed.scheme == "file"
