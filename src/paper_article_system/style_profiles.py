from __future__ import annotations

from pathlib import Path


STYLE_DIR = Path(__file__).resolve().parents[2] / "prompts" / "styles"


def load_style_profile(config: dict) -> str:
    article = config.get("article", {})
    profile_path = article.get("style_profile_path")
    profile = article.get("style_profile") or article.get("style") or "wechat_research"
    paths: list[Path] = []
    common = STYLE_DIR / "wechat_common_base.md"
    if common.exists():
        paths.append(common)
    if profile_path:
        path = Path(profile_path)
        if not path.is_absolute():
            path = Path(config.get("_config_dir", ".")) / path
        paths.append(path)
    else:
        path = STYLE_DIR / f"{profile}.md"
        if path.exists() and path.resolve() != common.resolve():
            paths.append(path)
    anti_ai = STYLE_DIR / "anti_ai_humanized.md"
    if anti_ai.exists():
        paths.append(anti_ai)

    seen: set[Path] = set()
    parts: list[str] = []
    for item in paths:
        resolved = item.resolve()
        if resolved in seen or not item.exists():
            continue
        seen.add(resolved)
        parts.append(item.read_text(encoding="utf-8"))
    return "\n\n".join(parts)
