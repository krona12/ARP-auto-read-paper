# Quality Gates

## Figure QC

Run:

```powershell
python run.py figure-qc "workspace/articles/<article-slug>.md"
```

Pass criteria:

- No missing files.
- No blank or tiny images.
- No obvious page-header or unrelated text contamination.
- No clipped figures or tables.
- Captions are shorter and smaller than body text.
- Local `.assets/` directory contains every final image.

## Fact QC

Check:

- Title, authors, venue, year, PDF URL, and code URL.
- Motivation and contribution statements.
- Method modules in execution order.
- Equations and variable names.
- Datasets, splits, metrics, baselines.
- Main numbers and ablation numbers.
- Limitations and future-work claims.

Unsupported claims should be removed or marked as uncertain.

## Style QC

Scan for:

- AI-tone phrases listed in `prompts/styles/anti_ai_humanized.md`.
- Repeated "不是 X，而是 Y" style contrast.
- Overuse of red emphasis.
- Light gray body text.
- Captions using body-size text.
- Long paragraphs that become hard to read on mobile.
- In-app explanations of styling, shortcuts, or article mechanics.

## Hosted Image QC

If image hosting is enabled:

- Verify every final image URL is HTTP 200.
- Confirm rewritten URLs use placeholder/public config in the repository.
- Keep `workspace/.image_hosting_cache.json` out of Git.

