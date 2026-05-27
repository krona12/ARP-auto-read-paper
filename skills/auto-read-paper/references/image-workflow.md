# Image Workflow

## Extraction

The system searches PDF text blocks for `Figure`, `Fig.`, or `Table` captions, then crops the region above the caption. If captions cannot be found, it falls back to large embedded images.

Every extraction pass should write:

- `figures.json`
- `figure_qc_report.json`
- `figure_qc_report.png`

## Local Assets

Every final article must keep local copies of used figures:

```text
workspace/articles/<article-slug>.assets/
```

Hosted URLs in Markdown are allowed, but local assets are still the source of record for repair and re-upload.

## Re-Cropping

Use `figure-recrop` when a figure contains page headers, unrelated paragraphs, merged captions, or clipped content:

```powershell
python run.py figure-recrop `
  "workspace/papers/<paper-slug>/paper.pdf" `
  "figure_04_p7.png" `
  --figures-json "workspace/papers/<paper-slug>/figures/figures.json" `
  --replace `
  --sync-article-assets "workspace/articles/<article-slug>.md"
```

If automatic re-crop is still poor, manually crop from a rendered page preview and update `figures.json` or article assets.

## PicGo Upload

Public configs should use placeholders:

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

Never commit real bucket names, private custom domains, tokens, local PicGo config files, or upload caches.

