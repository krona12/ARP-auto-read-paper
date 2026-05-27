from __future__ import annotations

import shutil
from pathlib import Path

from .config import load_config
from .figure_quality import audit_figure_candidates
from .llm import build_llm_client
from .image_hosting import publish_article_images
from .models import PaperRecord, ProcessResult
from .paper_text import extract_section_pack
from .pdf_utils import download_pdf, extract_figures, extract_pdf_text
from .prompts import build_analysis_prompt, build_article_prompt, resolve_article_length
from .renderer import render_article
from .sources import ArxivSource, CVFSource, ManualSource, OpenReviewSource
from .style_profiles import load_style_profile
from .utils import ensure_dir, now_stamp, read_text, safe_slug, trim_text_middle, unique_by, write_json, write_text


def collect_papers(config: dict, limit: int | None = None) -> list[PaperRecord]:
    max_papers = int(limit or config.get("scope", {}).get("max_papers") or 3)
    sources_cfg = config.get("sources", {})
    papers: list[PaperRecord] = []

    if sources_cfg.get("manual", {}).get("enabled"):
        papers.extend(ManualSource(config).fetch(max_papers))
    if sources_cfg.get("arxiv", {}).get("enabled"):
        papers.extend(ArxivSource(config).fetch(max_papers))
    if sources_cfg.get("openreview", {}).get("enabled"):
        papers.extend(OpenReviewSource(config).fetch(max_papers))
    if sources_cfg.get("cvf", {}).get("enabled"):
        papers.extend(CVFSource(config).fetch(max_papers))

    unique = unique_by(papers, lambda item: item.pdf_url or item.title)
    return unique[:max_papers]


def process_paper(config: dict, paper: PaperRecord) -> ProcessResult:
    workspace = ensure_dir(config["workspace"]["root"])
    slug = safe_slug(paper.title)
    paper_dir = ensure_dir(workspace / "papers" / slug)
    prompts_dir = ensure_dir(paper_dir / "prompts")
    figures_dir = ensure_dir(paper_dir / "figures")
    article_dir = ensure_dir(workspace / "articles")

    metadata_path = write_json(paper_dir / "metadata.json", paper.to_dict())
    pdf_path = paper_dir / "paper.pdf"
    if not paper.pdf_url:
        raise ValueError(f"No pdf_url for paper: {paper.title}")
    download_pdf(paper.pdf_url, pdf_path)

    text_path = extract_pdf_text(
        pdf_path,
        paper_dir / "paper.txt",
        max_pages=int(config.get("pdf", {}).get("max_pages") or 80),
    )
    figures = extract_figures(
        pdf_path,
        figures_dir,
        max_figures=int(config.get("pdf", {}).get("max_figures") or 6),
        crop_height_ratio=float(config.get("pdf", {}).get("figure_crop_height_ratio") or 0.55),
    )
    figure_quality_cfg = config.get("pdf", {}).get("figure_quality", {})
    if figure_quality_cfg.get("enabled", True):
        audit_figure_candidates(
            figures,
            out_path=figures_dir / "figure_qc_report.json",
            contact_sheet_path=figures_dir / "figure_qc_contact_sheet.png",
        )

    raw_text = read_text(text_path)
    max_chars = int(config.get("reader", {}).get("max_text_chars") or 110000)
    section_pack = extract_section_pack(trim_text_middle(raw_text, max_chars))
    reader = build_llm_client(config)
    style_reference = load_style_profile(config)

    analysis_prompt = build_analysis_prompt(paper, section_pack, figures, style_reference)
    write_text(prompts_dir / "01_analysis_prompt.md", analysis_prompt)
    analysis_response = reader.generate(analysis_prompt)
    write_text(prompts_dir / "01_analysis_response.md", analysis_response)

    max_article_figures = int(config.get("article", {}).get("max_figures") or 5)
    length_profile = resolve_article_length(config.get("article", {}), max_article_figures)
    article_prompt = build_article_prompt(
        paper,
        analysis_response,
        figures,
        max_article_figures,
        style_reference,
        length_profile=length_profile,
    )
    write_text(prompts_dir / "02_article_prompt.md", article_prompt)
    images = []
    if config.get("reader", {}).get("attach_figures_to_codex"):
        images = [item.path for item in figures[:max_article_figures]]
    article_response = reader.generate(article_prompt, images=images)
    write_text(prompts_dir / "02_article_response.md", article_response)

    article_path = article_dir / f"{slug}.md"
    article_md = render_article(
        paper=paper,
        article_body=article_response,
        figures=figures[:max_article_figures],
        output_path=article_path,
        title_prefix=config.get("article", {}).get("title_prefix") or "论文解读",
        assets_dir_suffix=config.get("article", {}).get("assets_dir_suffix") or ".assets",
    )
    write_text(article_path, article_md)
    publish_article_images(article_path, config)

    result = ProcessResult(
        paper=paper,
        paper_dir=str(paper_dir.resolve()),
        pdf_path=str(pdf_path.resolve()),
        text_path=str(Path(text_path).resolve()),
        figures=figures,
        article_path=str(article_path.resolve()),
        metadata_path=str(Path(metadata_path).resolve()),
    )
    write_json(paper_dir / "process_result.json", result.to_dict())
    return result


def run_from_config(config_path: str | Path, limit: int | None = None) -> list[ProcessResult]:
    config = load_config(config_path)
    run_dir = ensure_dir(Path(config["workspace"]["root"]) / "runs" / now_stamp())
    papers = collect_papers(config, limit=limit)
    write_json(run_dir / "papers.json", [paper.to_dict() for paper in papers])
    results: list[ProcessResult] = []
    for paper in papers:
        result = process_paper(config, paper)
        shutil.copyfile(result.article_path, run_dir / Path(result.article_path).name)
        results.append(result)
    write_json(run_dir / "results.json", [item.to_dict() for item in results])
    return results


def make_manual_paper(title: str, pdf: str, source: str = "manual") -> PaperRecord:
    pdf_path = Path(pdf)
    return PaperRecord(
        id=f"manual:{safe_slug(title or pdf_path.stem)}",
        title=title or pdf_path.stem,
        pdf_url=str(pdf_path.resolve()) if pdf_path.exists() else pdf,
        html_url="",
        source=source,
        venue=source,
    )
