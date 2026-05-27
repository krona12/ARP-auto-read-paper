from __future__ import annotations

import re
import os
import shutil
from datetime import datetime
from pathlib import Path

from .models import FigureCandidate, PaperRecord


def render_article(
    paper: PaperRecord,
    article_body: str,
    figures: list[FigureCandidate],
    output_path: str | Path,
    title_prefix: str = "论文解读",
    assets_dir_suffix: str = ".assets",
) -> str:
    output = Path(output_path)
    local_figures = _materialize_article_assets(figures, output, assets_dir_suffix)
    cleaned_body = _replace_figure_placeholders(article_body.strip(), local_figures, output)
    if not cleaned_body:
        cleaned_body = _fallback_body(paper, local_figures, output)

    title = f"{title_prefix} | {paper.title}"
    frontmatter = [
        "---",
        f"title: {title}",
        f"source: {paper.source}",
        f"venue: {paper.venue}",
        f"paper_url: {paper.html_url}",
        f"pdf_url: {paper.pdf_url}",
        f"generated_at: {datetime.now().isoformat(timespec='seconds')}",
        "---",
        "",
    ]
    if not cleaned_body.lstrip().startswith("#"):
        frontmatter.append(f"# {title}\n")
    return "\n".join(frontmatter) + cleaned_body + "\n"


def _replace_figure_placeholders(body: str, figures: list[FigureCandidate], output: Path) -> str:
    figure_by_path = {Path(item.path).as_posix(): item for item in figures}
    figure_by_name = {Path(item.path).name: item for item in figures}

    def repl(match: re.Match) -> str:
        key = match.group(1).strip()
        custom_caption = ""
        if "|" in key:
            key, custom_caption = [part.strip() for part in key.split("|", 1)]
        item = figure_by_path.get(Path(key).as_posix()) or figure_by_name.get(Path(key).name)
        if not item:
            return ""
        rel = os.path.relpath(Path(item.path).resolve(), output.resolve().parent)
        rel = rel.replace(os.sep, "/")
        caption = custom_caption or _short_caption(item)
        return (
            '\n<section style="margin: 22px 8px 28px; text-align: center;">\n'
            f'  <img src="{rel}" alt="{caption}" style="display: block; width: 100%; max-width: 100%; margin: 0 auto; border-radius: 4px;" />\n'
            f'  <p style="margin: 8px 0 0; color: #666666; font-size: 13px; line-height: 1.55; letter-spacing: 0.2px; text-align: center;">{caption}</p>\n'
            "</section>\n"
        )

    return re.sub(r"\{\{FIGURE:([^}]+)\}\}", repl, body)


def _fallback_body(paper: PaperRecord, figures: list[FigureCandidate], output: Path) -> str:
    lines = [
        f"# 论文解读 | {paper.title}",
        "",
        "> 本文由自动化流水线生成。当前没有可用的模型正文输出，因此先保留结构化骨架。",
        "",
        "## 论文信息",
        "",
        f"- 论文：{paper.title}",
        f"- 来源：{paper.venue or paper.source}",
        f"- 日期：{paper.published or '未识别'}",
        f"- 链接：{paper.html_url or paper.pdf_url}",
        "",
        "## 摘要",
        "",
        paper.abstract or "PDF/元数据中没有提取到摘要。",
        "",
    ]
    if figures:
        lines.extend(["## 候选关键图", ""])
        for item in figures:
            rel = os.path.relpath(Path(item.path).resolve(), output.resolve().parent)
            rel = rel.replace(os.sep, "/")
            caption = _short_caption(item)
            lines.extend(
                [
                    '<section style="margin: 22px 8px 28px; text-align: center;">',
                    f'  <img src="{rel}" alt="{caption}" style="display: block; width: 100%; max-width: 100%; margin: 0 auto; border-radius: 4px;" />',
                    f'  <p style="margin: 8px 0 0; color: #666666; font-size: 13px; line-height: 1.55; letter-spacing: 0.2px; text-align: center;">{caption}</p>',
                    "</section>",
                    "",
                ]
            )
    return "\n".join(lines)


def _short_caption(item: FigureCandidate) -> str:
    caption = item.caption or f"page {item.page}"
    caption = re.sub(r"^(fig(?:ure)?\.?\s*\d+\s*:?)\s*", "", caption, flags=re.IGNORECASE)
    caption = re.sub(r"\s+", " ", caption).strip()
    if len(caption) > 90:
        caption = caption[:88].rstrip() + "..."
    return caption


def _materialize_article_assets(
    figures: list[FigureCandidate],
    output: Path,
    assets_dir_suffix: str,
) -> list[FigureCandidate]:
    if not figures:
        return figures
    assets_dir = output.with_name(output.stem + assets_dir_suffix)
    assets_dir.mkdir(parents=True, exist_ok=True)
    copied: list[FigureCandidate] = []
    used_names: set[str] = set()
    for item in figures:
        source = Path(item.path)
        if not source.exists():
            copied.append(item)
            continue
        target_name = _unique_asset_name(source.name, used_names)
        target = assets_dir / target_name
        if not target.exists() or target.stat().st_size != source.stat().st_size:
            shutil.copyfile(source, target)
        used_names.add(target_name.lower())
        copied.append(
            FigureCandidate(
                path=str(target.resolve()),
                page=item.page,
                caption=item.caption,
                kind=item.kind,
                score=item.score,
                reason=item.reason,
            )
        )
    return copied


def _unique_asset_name(name: str, used_names: set[str]) -> str:
    candidate = name
    stem = Path(name).stem
    suffix = Path(name).suffix
    index = 2
    while candidate.lower() in used_names:
        candidate = f"{stem}_{index}{suffix}"
        index += 1
    return candidate
