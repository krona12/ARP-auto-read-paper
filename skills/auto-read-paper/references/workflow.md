# Workflow

## Output Layout

The default workspace uses this structure:

```text
workspace/
  papers/<paper-slug>/
    paper.pdf
    paper.txt
    metadata.json
    figures/
      figures.json
      figure_qc_report.json
      figure_qc_report.png
    prompts/
      01_analysis_prompt.md
      01_analysis_response.md
      02_article_prompt.md
      02_article_response.md
  articles/
    <paper-slug>.md
    <paper-slug>.assets/
      <used-figures>.png
      manifest.json
  runs/<timestamp>/
    papers.json
    results.json
```

`workspace/` is runtime output and should stay out of Git.

## Source Selection

- Use `manual` when the user provides a paper URL/PDF or asks for a specific known paper.
- Use `arxiv` for broad topic monitoring.
- Use `openreview` for ICLR/NeurIPS-style venues where accepted paper metadata is available.
- Use `cvf` for CVPR/ICCV/ECCV proceedings.
- For ICML/PMLR papers, prefer manual entries from the PMLR HTML/PDF URL unless a dedicated source adapter is added.

## Article Production

Generate two prompt artifacts for every paper:

1. `01_analysis_prompt.md`: asks the model for structured JSON grounded in the PDF text and figure captions.
2. `02_article_prompt.md`: turns the structured reading into a styled Chinese Markdown/HTML article.

Keep both prompts and responses. They are useful for debugging, prompt iteration, and audit trails.

## Iteration Loop

Use this loop after the first draft:

1. Run figure QC on the article.
2. Scan for banned AI-tone phrases.
3. Check all numeric claims against paper text or tables.
4. Re-crop bad figures and regenerate the affected section.
5. Upload images only after local assets pass QC.
6. Re-run final checks.

