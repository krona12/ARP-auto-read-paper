# Prompt Engineering

## Stage 1: Structured Reading

The analysis prompt should ask for strict JSON with these fields:

- `one_sentence`: one technical sentence summarizing the paper.
- `problem`: background, core gap, why the gap matters.
- `motivation`: concrete research or deployment motivation.
- `novelty`: what is new relative to prior work.
- `contributions`: 2-4 evidence-backed contributions.
- `method`: pipeline, modules, equations, algorithms.
- `experiments`: datasets, baselines, metrics, main results, ablations, cost.
- `limitations`: stated limitations and credible unstated risks.
- `best_figures`: figure/table paths, why to use them, where to place them.
- `uncertain_points`: anything the PDF extraction cannot support.

Rules:

- Require the model to say when evidence is missing.
- Preserve exact method names, benchmark names, metrics, and numbers.
- Ask for table-backed claims rather than generic performance summaries.
- Keep figure recommendations tied to article sections.

## Stage 2: Article Writing

The article prompt should specify:

- Language: Chinese, with necessary English terms preserved.
- Structure: hook, paper card, problem, method, experiments, limitations, conclusion.
- Figures: use `{{FIGURE:path|中文短图注}}` placeholders only.
- Length: controlled by `article.length_profile`.
- Style: load `prompts/styles/wechat_common_base.md`, the chosen style profile, and `anti_ai_humanized.md`.

## Length Profiles

Recommended defaults:

- `short`: 1500-2300 Chinese characters, 3-4 figures.
- `standard`: 2600-3600 Chinese characters, 4-6 figures.
- `long`: 4000-6000 Chinese characters, 5-8 figures.
- `deep`: 6500-9000 Chinese characters, 6-10 figures.

For WeChat research accounts, `standard` is the default target. It should feel dense enough to explain the paper, but not like a translated paper summary.

