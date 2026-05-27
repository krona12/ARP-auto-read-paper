# ARP Auto Read Paper

> Automated Research Paper Reading & WeChat-Ready Article Generation

![ARP Auto Read Paper poster](https://img.kayphoto.today/photo-main/post.png)

ARP Auto Read Paper 是一个面向科研创作者的自动化论文精读系统。它可以在几十分钟内，把一篇科研论文转成带有图片、公式、framework 讲解、实验结果和局限性分析的 Markdown 精读文档。

Just copy and paste. 通过 Markdown 转微信公众号论文网页，可以实现一键发布。

无论你想打造自己的个人知识体系，还是想成为自媒体创作者、科研分享者，这个项目都试图把“读论文、截关键图、写解读、排版、上传图片、反复检查”这一整套流程做成可复用的自动化 pipeline。

## What It Produces

它的目标不是生成一段摘要，而是生成一篇可以直接进入发布流程的论文解读文章：

- **详细的论文剖析**：motivation、gap、contribution、method、experiment、limitation 都会单独展开。
- **framework 讲解**：自动识别论文主图、方法图、流程图，并把它们放到合适的解释位置。
- **精准图例示意**：保留本地 assets，同时支持 PicGo 图床上传，Markdown 里可直接使用 hosted image URL。
- **微信公众号版式**：正文、标题、图注、信息卡、强调色都通过内联 HTML 控制，适合复制到公众号排版链路。
- **质量检查闭环**：图片裁切、事实数字、AI 味、样式细节都可以单独检查并迭代。

## Framework

![ARP Auto Read Paper framework](https://img.kayphoto.today/photo-main/image-20260527152431323.png)

系统主链路很短：

1. **Paper Intake**：从手动 URL、arXiv、OpenReview、CVF 等来源拉取论文。
2. **Parse Paper**：下载 PDF，抽取正文、章节、公式线索、图片和表格。
3. **Read**：调用本地 Codex 做结构化阅读，提取论文要点和证据。
4. **Write**：根据公众号风格 prompt 生成完整 Markdown 解读文章。
5. **Publish**：把文章图片复制到本地 assets，并可通过 PicGo 上传图床。
6. **QC Gate**：对事实、图片、图床、排版和 AI 味做检查，不达标就回到对应环节修正。

## Example Output

下面是系统产出的论文精读文档示例。文章会包含论文信息卡、方法图解释、实验表格解读、公式/模块说明，以及适合公众号阅读的图注与排版。

![Paper reading example 1](https://img.kayphoto.today/photo-main/image-20260527150930836.png)

![Paper reading example 2](https://img.kayphoto.today/photo-main/image-20260527151009245.png)

![Paper reading example 3](https://img.kayphoto.today/photo-main/image-20260527151122876.png)

![image-20260527152934303](https://img.kayphoto.today/photo-main/image-20260527152934303.png)

![image-20260527152954710](https://img.kayphoto.today/photo-main/image-20260527152954710.png)

## Features

- Paper sources: manual entries, arXiv, OpenReview, and CVF Open Access.
- PDF processing: text extraction, caption-based figure/table crops, embedded-image fallback.
- Two-stage reading: structured paper analysis first, public article writing second.
- WeChat-style output: inline HTML styles for typography, image captions, info cards, and section headings.
- Local assets: every used figure is copied to `<article>.assets/`.
- Image hosting: optional PicGo upload with URL rewrite support.
- Quality gates: figure crop audit, article asset audit, length control, and anti-AI-tone style rules.

## Repository Layout

```text
.
|-- config.example.yaml              # Main config template
|-- docs/                            # Framework diagram source and SVG
|-- examples/                        # Small copy-paste config examples
|-- prompts/styles/                  # Article style and anti-AI rules
|-- scripts/run_pipeline.ps1         # Windows scheduler helper
|-- skills/auto-read-paper/          # Reusable Codex skill
|-- src/paper_article_system/        # Python package
|-- requirements.txt
`-- run.py
```

Runtime output is written to `workspace/` and is ignored by Git.

## Prerequisites

- Python 3.10+
- Local Codex CLI for `reader.provider: codex_cli`
- PicGo only if `image_hosting.enabled: true`
- A Markdown-to-WeChat publishing workflow if you want one-click copy/paste publishing

## Installation

```powershell
git clone <your-repo-url>
cd ARP-auto-read-paper
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If you install the package in editable mode, you can also use the `arp` command:

```powershell
python -m pip install -e .
arp fetch -c config.example.yaml -n 3
```

## Quick Start

Fetch paper candidates only:

```powershell
python run.py fetch -c config.example.yaml -n 3
```

Generate an article from a single local or remote PDF:

```powershell
python run.py article "C:\path\to\paper.pdf" -t "Paper Title"
```

Run the full pipeline:

```powershell
python run.py run -c config.example.yaml -n 1
```

Audit article images:

```powershell
python run.py figure-qc "workspace/articles/<article-slug>.md"
```

## Config

Start from `config.example.yaml`:

```yaml
workspace:
  root: workspace

reader:
  provider: codex_cli
  codex_command: codex

article:
  language: zh-CN
  style_profile: wechat_research_typeset_pro
  length_profile: standard
```

Useful modes:

- `reader.provider: codex_cli`: calls local `codex exec`.
- `reader.provider: dry_run`: validates fetch, PDF extraction, figure extraction, and rendering without model calls.
- `article.length_profile`: `short`, `standard`, `long`, or `deep`.

See `examples/manual-paper.example.yaml` for a single-paper config.

## Image Hosting

Image hosting is optional. When enabled, the system uploads local article assets with PicGo and rewrites image URLs in the Markdown.

Use placeholders in public configs:

```yaml
image_hosting:
  enabled: true
  provider: picgo
  config_path: "%APPDATA%\\picgo\\data.json"
  url_rewrite:
    enabled: true
    from_prefix: "https://old-bucket.example.com"
    to_prefix: "https://img.example.com"
```

Do not commit real bucket domains, private custom domains, PicGo configs, upload caches, or API keys.

## Codex Skill

The reusable skill lives at:

```text
skills/auto-read-paper/
```

To install it for Codex, copy that folder into your Codex skills directory, for example:

```powershell
Copy-Item -Recurse .\skills\auto-read-paper "$env:USERPROFILE\.codex\skills\auto-read-paper"
```

The skill contains:

- `SKILL.md`: trigger rules and core operating procedure.
- `references/workflow.md`: end-to-end workflow.
- `references/prompt-engineering.md`: analysis and article prompt design.
- `references/style-system.md`: WeChat research typography and anti-AI style constraints.
- `references/image-workflow.md`: figure extraction, local assets, and PicGo upload.
- `references/quality-gates.md`: final validation checklist.

## Quality Checklist

Before publishing an article:

- Verify title, authors, venue, year, PDF URL, and code URL.
- Check every metric and number against the paper text or tables.
- Confirm every final image exists in `<article>.assets/`.
- Run `figure-qc` and fix cropped or contaminated figures.
- Confirm hosted image URLs load if image hosting is enabled.
- Scan the article against `prompts/styles/anti_ai_humanized.md`.
- Keep runtime output, PDFs, caches, and personal configs out of Git.

## Sensitive Information Policy

This public version intentionally excludes generated workspaces, downloaded PDFs, uploaded image caches, local PicGo configs, and personal paths. Keep real secrets in local config files or environment variables only.

## License

No license has been selected yet. Add a license file before publishing if you want others to reuse or modify the project under explicit terms.
