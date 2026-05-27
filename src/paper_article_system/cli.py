from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import load_config
from .figure_quality import audit_target, recrop_figure
from .pipeline import collect_papers, make_manual_paper, process_paper, run_from_config
from .utils import now_stamp, write_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="paper-article",
        description="Fetch papers, read them with local Codex, extract figures, and render Markdown articles.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="Fetch candidate papers and write a manifest.")
    fetch.add_argument("-c", "--config", default="config.example.yaml")
    fetch.add_argument("-n", "--limit", type=int, default=None)

    run = sub.add_parser("run", help="Run the full fetch -> PDF -> Codex -> Markdown pipeline.")
    run.add_argument("-c", "--config", default="config.example.yaml")
    run.add_argument("-n", "--limit", type=int, default=None)

    article = sub.add_parser("article", help="Generate an article from one local or remote PDF.")
    article.add_argument("pdf", help="Local PDF path or remote PDF URL.")
    article.add_argument("-c", "--config", default="config.example.yaml")
    article.add_argument("-t", "--title", default="")
    article.add_argument("--source", default="manual")

    figure_qc = sub.add_parser("figure-qc", help="Audit extracted/article images for crop problems.")
    figure_qc.add_argument("target", help="figures.json, figures directory, article Markdown, or article assets directory.")
    figure_qc.add_argument("--out", default="", help="JSON report path. Defaults beside the target.")
    figure_qc.add_argument("--contact-sheet", default="", help="PNG contact sheet path. Defaults beside the report.")

    figure_recrop = sub.add_parser("figure-recrop", help="Recrop one figure from its PDF caption region.")
    figure_recrop.add_argument("pdf", help="Source PDF path.")
    figure_recrop.add_argument("figure", help="Figure spec, e.g. figure_04_p7.png or Fig. 4.")
    figure_recrop.add_argument("--figures-json", required=True, help="figures.json produced by extraction.")
    figure_recrop.add_argument("--out", default="", help="Output image path. Defaults to <figure>.recrop.png.")
    figure_recrop.add_argument("--replace", action="store_true", help="Replace the original extracted figure and update figures.json.")
    figure_recrop.add_argument("--sync-article-assets", default="", help="Article Markdown or assets directory to copy the recrop into.")

    args = parser.parse_args(argv)
    if args.command == "fetch":
        config = load_config(args.config)
        papers = collect_papers(config, limit=args.limit)
        out_dir = Path(config["workspace"]["root"]) / "runs" / now_stamp()
        out_path = write_json(out_dir / "papers.json", [paper.to_dict() for paper in papers])
        print(json.dumps([paper.to_dict() for paper in papers], ensure_ascii=False, indent=2))
        print(f"\nSaved: {out_path}")
        return 0

    if args.command == "run":
        results = run_from_config(args.config, limit=args.limit)
        for result in results:
            print(result.article_path)
        return 0

    if args.command == "article":
        config = load_config(args.config)
        paper = make_manual_paper(args.title, args.pdf, source=args.source)
        result = process_paper(config, paper)
        print(result.article_path)
        return 0

    if args.command == "figure-qc":
        target = Path(args.target)
        out_path = Path(args.out) if args.out else _default_qc_report_path(target)
        contact_sheet = Path(args.contact_sheet) if args.contact_sheet else out_path.with_suffix(".png")
        report = audit_target(target, out_path=out_path, contact_sheet_path=contact_sheet)
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        print(f"Report: {out_path}")
        print(f"Contact sheet: {contact_sheet}")
        return 0

    if args.command == "figure-recrop":
        output = recrop_figure(
            pdf_path=args.pdf,
            figure_spec=args.figure,
            figures_json=args.figures_json,
            output_path=args.out or None,
            replace=args.replace,
            sync_article_assets=args.sync_article_assets or None,
        )
        print(output)
        return 0

    return 1


def _default_qc_report_path(target: Path) -> Path:
    if target.is_file() and target.suffix.lower() in {".md", ".markdown"}:
        return target.with_name(target.stem + ".assets") / "figure_qc_report.json"
    if target.is_file():
        return target.with_name("figure_qc_report.json")
    return target / "figure_qc_report.json"
