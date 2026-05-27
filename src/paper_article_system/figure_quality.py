from __future__ import annotations

import json
import math
import re
import shutil
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

from PIL import Image, ImageDraw, ImageFilter

from .models import FigureCandidate
from .utils import ensure_dir, write_json


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
GENERATED_QC_PREFIXES = ("figure_qc_",)
FIGURE_ID_RE = re.compile(r"(?:fig(?:ure)?\.?\s*|figure_)(\d+)", re.IGNORECASE)


@dataclass
class FigureQualityReport:
    path: str
    width: int
    height: int
    content_bbox: tuple[int, int, int, int] | None
    content_area_ratio: float
    margin_ratios: dict[str, float]
    edge_ink_ratios: dict[str, float]
    caption_length: int = 0
    issues: list[str] | None = None
    severity: str = "pass"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["issues"] = self.issues or []
        return data


def audit_figure_candidates(
    figures: Iterable[FigureCandidate],
    out_path: str | Path | None = None,
    contact_sheet_path: str | Path | None = None,
) -> dict[str, Any]:
    entries = [item.to_dict() for item in figures]
    report = audit_entries(entries)
    if out_path:
        write_json(out_path, report)
    if contact_sheet_path:
        write_contact_sheet(report, contact_sheet_path)
    return report


def audit_target(
    target: str | Path,
    out_path: str | Path | None = None,
    contact_sheet_path: str | Path | None = None,
) -> dict[str, Any]:
    entries = _load_entries_for_target(Path(target))
    report = audit_entries(entries)
    if out_path:
        write_json(out_path, report)
    if contact_sheet_path:
        write_contact_sheet(report, contact_sheet_path)
    return report


def audit_entries(entries: list[dict[str, Any]]) -> dict[str, Any]:
    items = [_audit_entry(entry).to_dict() for entry in entries]
    issue_count = sum(1 for item in items if item["severity"] != "pass")
    return {
        "summary": {
            "total": len(items),
            "pass": sum(1 for item in items if item["severity"] == "pass"),
            "review": sum(1 for item in items if item["severity"] == "review"),
            "fail": sum(1 for item in items if item["severity"] == "fail"),
            "issue_count": issue_count,
        },
        "items": items,
    }


def recrop_figure(
    pdf_path: str | Path,
    figure_spec: str,
    figures_json: str | Path,
    output_path: str | Path | None = None,
    replace: bool = False,
    sync_article_assets: str | Path | None = None,
    scale: float = 3.0,
    max_height_ratio: float = 0.72,
    padding_px: int = 34,
) -> Path:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required. Install with: pip install -r requirements.txt") from exc

    figures_path = Path(figures_json)
    entries = json.loads(figures_path.read_text(encoding="utf-8"))
    entry = _find_entry(entries, figure_spec)
    figure_no = _entry_figure_number(entry) or _parse_figure_number(figure_spec)
    if not figure_no:
        raise ValueError(f"Cannot infer figure number from: {figure_spec}")

    pdf = fitz.open(str(pdf_path))
    page_number = int(entry.get("page") or 1)
    page = pdf[page_number - 1]
    caption_block = _find_caption_block(page, figure_no)
    if not caption_block:
        raise ValueError(f"Cannot find caption for Fig. {figure_no} on page {page_number}")

    region = _candidate_region_above_caption(page, caption_block["bbox"], max_height_ratio)
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=region, alpha=False)
    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    cropped = _crop_nearest_content_band(image, padding_px=padding_px)

    original = Path(entry["path"])
    if output_path:
        target = Path(output_path)
    elif replace:
        target = original
    else:
        target = original.with_name(f"{original.stem}.recrop{original.suffix}")
    ensure_dir(target.parent)
    cropped.save(target)

    if replace:
        entry["path"] = str(target.resolve())
        entry["kind"] = "caption_recrop"
        entry["reason"] = "recropped from the content band nearest to the caption"
        figures_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")

    if sync_article_assets:
        assets_dir = _article_assets_dir(Path(sync_article_assets))
        ensure_dir(assets_dir)
        shutil.copyfile(target, assets_dir / original.name)

    return target


def write_contact_sheet(report: dict[str, Any], out_path: str | Path) -> Path:
    rows: list[Image.Image] = []
    for item in report.get("items", []):
        image_path = Path(item["path"])
        if not image_path.exists():
            continue
        image = Image.open(image_path).convert("RGB")
        thumb = image.copy()
        thumb.thumbnail((820, 380))
        canvas = Image.new("RGB", (900, 470), "white")
        canvas.paste(thumb, ((900 - thumb.width) // 2, 58))
        draw = ImageDraw.Draw(canvas)
        label = f"{image_path.name}  {item['width']}x{item['height']}  {item['severity']}"
        draw.text((18, 14), label, fill="black")
        issues = ", ".join(item.get("issues") or ["ok"])
        draw.text((18, 36), issues[:140], fill="firebrick" if item["severity"] != "pass" else "darkgreen")
        rows.append(canvas)
    if not rows:
        raise ValueError("No images found for contact sheet")
    sheet = Image.new("RGB", (900, 470 * len(rows)), "white")
    for index, row in enumerate(rows):
        sheet.paste(row, (0, 470 * index))
    target = Path(out_path)
    ensure_dir(target.parent)
    sheet.save(target)
    return target


def _audit_entry(entry: dict[str, Any]) -> FigureQualityReport:
    path = Path(entry["path"])
    issues: list[str] = []
    if not path.exists():
        return FigureQualityReport(
            path=str(path),
            width=0,
            height=0,
            content_bbox=None,
            content_area_ratio=0.0,
            margin_ratios={"left": 0, "right": 0, "top": 0, "bottom": 0},
            edge_ink_ratios={"left": 0, "right": 0, "top": 0, "bottom": 0},
            caption_length=len(str(entry.get("caption") or "")),
            issues=["missing_file"],
            severity="fail",
        )

    image = Image.open(path).convert("RGB")
    mask = _foreground_mask(image)
    bbox = mask.getbbox()
    width, height = image.size
    if not bbox:
        issues.append("blank_or_nearly_blank")
        bbox = None
        content_area_ratio = 0.0
        margins = {"left": 1.0, "right": 1.0, "top": 1.0, "bottom": 1.0}
    else:
        x0, y0, x1, y1 = bbox
        content_area_ratio = ((x1 - x0) * (y1 - y0)) / max(1, width * height)
        margins = {
            "left": x0 / width,
            "right": (width - x1) / width,
            "top": y0 / height,
            "bottom": (height - y1) / height,
        }

    edge_ratios = _edge_ink_ratios(mask)
    caption = str(entry.get("caption") or "")
    if width < 360 or height < 180:
        issues.append("too_small")
    if width / max(height, 1) > 7.5 or height / max(width, 1) > 4.5:
        issues.append("extreme_aspect_ratio")
    if bbox and content_area_ratio < 0.10:
        issues.append("excessive_whitespace")
    if bbox and (margins["top"] > 0.32 or margins["bottom"] > 0.32):
        issues.append("large_vertical_margin")
    if bbox and (margins["left"] > 0.32 or margins["right"] > 0.32):
        issues.append("large_horizontal_margin")
    if any(value > 0.025 for value in edge_ratios.values()):
        issues.append("content_touches_crop_edge")
    if len(caption) > 900:
        issues.append("caption_merge_too_long")
    if re.search(r"\b(TABLE|REFERENCES|ACKNOWLEDGMENTS|Limitation|Future works)\b", caption):
        issues.append("caption_contamination")

    severity = "pass"
    if issues:
        severity = "review"
    if {"missing_file", "blank_or_nearly_blank", "too_small"} & set(issues):
        severity = "fail"

    return FigureQualityReport(
        path=str(path.resolve()),
        width=width,
        height=height,
        content_bbox=bbox,
        content_area_ratio=round(content_area_ratio, 4),
        margin_ratios={key: round(value, 4) for key, value in margins.items()},
        edge_ink_ratios={key: round(value, 4) for key, value in edge_ratios.items()},
        caption_length=len(caption),
        issues=issues,
        severity=severity,
    )


def _load_entries_for_target(target: Path) -> list[dict[str, Any]]:
    if target.is_file() and target.suffix.lower() == ".json":
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "items" in data:
            return [{"path": item["path"], "caption": ""} for item in data["items"]]
        return list(data)
    if target.is_file() and target.suffix.lower() in {".md", ".markdown"}:
        return _entries_from_article_assets(target)
    if target.is_dir():
        return [
            {"path": str(path.resolve()), "caption": ""}
            for path in sorted(target.iterdir())
            if _is_auditable_image(path)
        ]
    raise ValueError(f"Unsupported figure QC target: {target}")


def _entries_from_article_assets(article_path: Path) -> list[dict[str, Any]]:
    assets_dir = _article_assets_dir(article_path)
    if not assets_dir.exists():
        return []
    return [{"path": str(path.resolve()), "caption": ""} for path in sorted(assets_dir.iterdir()) if _is_auditable_image(path)]


def _is_auditable_image(path: Path) -> bool:
    if path.suffix.lower() not in IMAGE_SUFFIXES:
        return False
    return not path.name.lower().startswith(GENERATED_QC_PREFIXES)


def _article_assets_dir(path: Path) -> Path:
    if path.is_dir():
        return path
    return path.with_name(path.stem + ".assets")


def _foreground_mask(image: Image.Image, threshold: int = 245) -> Image.Image:
    gray = image.convert("L")
    return gray.point(lambda pixel: 255 if pixel < threshold else 0, mode="L")


def _edge_ink_ratios(mask: Image.Image, edge_px: int = 8) -> dict[str, float]:
    width, height = mask.size
    edge_px = min(edge_px, max(1, width // 8), max(1, height // 8))
    return {
        "left": _ink_ratio(mask.crop((0, 0, edge_px, height))),
        "right": _ink_ratio(mask.crop((width - edge_px, 0, width, height))),
        "top": _ink_ratio(mask.crop((0, 0, width, edge_px))),
        "bottom": _ink_ratio(mask.crop((0, height - edge_px, width, height))),
    }


def _ink_ratio(mask: Image.Image) -> float:
    histogram = mask.histogram()
    ink = sum(histogram[1:])
    return ink / max(1, mask.width * mask.height)


def _find_entry(entries: list[dict[str, Any]], spec: str) -> dict[str, Any]:
    spec_lower = spec.lower()
    spec_number = _parse_figure_number(spec)
    for entry in entries:
        path = Path(str(entry.get("path") or ""))
        if spec_lower in {path.name.lower(), path.stem.lower(), str(entry.get("page", "")).lower()}:
            return entry
        if spec_number and _entry_figure_number(entry) == spec_number:
            return entry
    raise ValueError(f"Cannot find figure entry matching: {spec}")


def _parse_figure_number(value: str) -> int | None:
    match = FIGURE_ID_RE.search(value)
    if not match:
        return None
    return int(match.group(1))


def _entry_figure_number(entry: dict[str, Any]) -> int | None:
    caption = str(entry.get("caption") or "")
    path = Path(str(entry.get("path") or "")).name
    return _parse_figure_number(caption) or _parse_figure_number(path)


def _find_caption_block(page: Any, figure_no: int) -> dict[str, Any] | None:
    caption_re = re.compile(rf"^\s*fig(?:ure)?\.?\s*{figure_no}\b", re.IGNORECASE)
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type") != 0:
            continue
        text = _block_text(block)
        if caption_re.match(text):
            return block
    return None


def _block_text(block: dict[str, Any]) -> str:
    lines: list[str] = []
    for line in block.get("lines", []):
        spans = line.get("spans", [])
        lines.append("".join(span.get("text", "") for span in spans))
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def _candidate_region_above_caption(page: Any, bbox: Iterable[float], max_height_ratio: float) -> Any:
    import fitz

    page_width = float(page.rect.width)
    page_height = float(page.rect.height)
    x0, y0, x1, _ = [float(value) for value in bbox]
    mid = page_width / 2
    margin = 42.0

    if x1 <= mid + 8:
        clip_x0, clip_x1 = margin, mid - 6
    elif x0 >= mid - 8:
        clip_x0, clip_x1 = mid + 6, page_width - margin
    else:
        clip_x0, clip_x1 = margin, page_width - margin

    crop_top = max(0.0, y0 - page_height * max_height_ratio)
    crop_bottom = max(crop_top + 40.0, y0 - 2.0)
    return fitz.Rect(clip_x0, crop_top, clip_x1, crop_bottom)


def _crop_nearest_content_band(image: Image.Image, padding_px: int) -> Image.Image:
    mask = _foreground_mask(image).filter(ImageFilter.MaxFilter(9))
    width, height = mask.size
    _, y_projection = mask.getprojection()
    runs = _projection_runs(y_projection, max_gap=18)
    if not runs:
        bbox = mask.getbbox()
        return image.crop(_pad_bbox(bbox or (0, 0, width, height), image.size, padding_px))

    min_height = max(24, math.floor(height * 0.035))
    candidate = None
    for y0, y1 in reversed(runs):
        if y1 - y0 >= min_height:
            candidate = [y0, y1]
            break
    if candidate is None:
        y0, y1 = runs[-1]
        candidate = [y0, y1]

    # Pull in nearby bands so multi-panel figures split by white gutters remain intact.
    for y0, y1 in reversed(runs[: runs.index(tuple(candidate)) if tuple(candidate) in runs else len(runs)]):
        if candidate[0] - y1 <= 42:
            candidate[0] = y0
        else:
            break

    submask = mask.crop((0, candidate[0], width, candidate[1]))
    x_projection, _ = submask.getprojection()
    x_runs = _projection_runs(x_projection, max_gap=22)
    if x_runs:
        x0 = x_runs[0][0]
        x1 = x_runs[-1][1]
    else:
        x0, x1 = 0, width
    bbox = (x0, candidate[0], x1, candidate[1])
    return image.crop(_pad_bbox(bbox, image.size, padding_px))


def _projection_runs(projection: Iterable[int], max_gap: int) -> list[tuple[int, int]]:
    values = list(projection)
    raw: list[tuple[int, int]] = []
    start: int | None = None
    for index, value in enumerate(values):
        if value and start is None:
            start = index
        elif not value and start is not None:
            raw.append((start, index))
            start = None
    if start is not None:
        raw.append((start, len(values)))
    if not raw:
        return []
    merged = [raw[0]]
    for y0, y1 in raw[1:]:
        last_y0, last_y1 = merged[-1]
        if y0 - last_y1 <= max_gap:
            merged[-1] = (last_y0, y1)
        else:
            merged.append((y0, y1))
    return merged


def _pad_bbox(bbox: tuple[int, int, int, int], size: tuple[int, int], padding: int) -> tuple[int, int, int, int]:
    width, height = size
    x0, y0, x1, y1 = bbox
    return (
        max(0, x0 - padding),
        max(0, y0 - padding),
        min(width, x1 + padding),
        min(height, y1 + padding),
    )
