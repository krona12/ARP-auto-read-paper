---
name: auto-read-paper
description: Use when the user wants to automatically fetch recent research papers, download PDFs, extract text and figures, read the paper with local Codex or another LLM, produce a Chinese WeChat-style Markdown interpretation article, upload images with PicGo, or run article/figure/style quality checks.
---

# Auto Read Paper

This skill turns a research paper into a publishable Chinese Markdown article with local assets, hosted images, and quality gates.

## When To Use

Use this skill for requests such as:

- 拉取最新顶会论文并自动解读。
- 从单篇 PDF 生成公众号论文解析。
- 抽取论文关键图、表格、公式并写成 Markdown。
- 用 PicGo 或图床发布文章配图，同时保留本地 assets。
- 检查论文解读文章的事实、图像裁切、排版和 AI 味。

## Core Workflow

1. **Scope the paper source.** Decide whether to use `manual`, `arxiv`, `openreview`, or `cvf`. If the user names a venue or year, verify the official paper URL/PDF before processing.
2. **Create or update config.** Start from `config.example.yaml`. Keep user secrets out of the repo. Use placeholders for image-host URL rewrites.
3. **Run extraction.** Download the PDF, extract text, extract candidate figures/tables, and generate figure QC reports.
4. **Read in two stages.** First build structured analysis: motivation, gap, contribution, method, equations, experiments, limitations, best figures. Then render the public article.
5. **Handle images.** Copy all used figures into `<article>.assets/`, then optionally upload through PicGo and rewrite Markdown/HTML image URLs.
6. **Run quality gates.** Check factual grounding, figure crop quality, hosted-image availability, WeChat styling, article length, and banned AI-tone phrases.
7. **Iterate once issues are found.** Re-crop bad figures, correct unsupported claims, and tighten style prompts before final delivery.

## Project Commands

From the repository root:

```powershell
python -m pip install -r requirements.txt

# Fetch candidates only
python run.py fetch -c config.example.yaml -n 3

# Generate one article from a local or remote PDF
python run.py article "C:\path\to\paper.pdf" -t "Paper Title"

# End-to-end fetch -> read -> article
python run.py run -c config.example.yaml -n 1

# Audit final article assets
python run.py figure-qc "workspace/articles/<article-slug>.md"
```

## References

Load these only when needed:

- `references/workflow.md`: end-to-end operating procedure and output layout.
- `references/prompt-engineering.md`: analysis/article prompt structure and length control.
- `references/style-system.md`: WeChat research article typography, tone, and anti-AI rules.
- `references/image-workflow.md`: PDF figure extraction, re-crop, local assets, PicGo upload.
- `references/quality-gates.md`: final validation checklist and common failure fixes.

## Non-Negotiables

- Do not invent paper facts, numbers, datasets, baselines, equations, or author claims.
- Do not publish generated workspaces, PDFs, image caches, API keys, custom bucket domains, or local PicGo configs.
- Do not rely on default Markdown styling for WeChat articles; important text, captions, and image blocks need explicit inline styles.
- Always keep local article assets even when hosted URLs are written back into the Markdown.
- If figure QC flags crop errors, fix the specific image instead of ignoring the report.

