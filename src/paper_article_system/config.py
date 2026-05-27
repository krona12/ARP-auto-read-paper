from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG: dict[str, Any] = {
    "workspace": {
        "root": "workspace",
    },
    "scope": {
        "max_papers": 3,
        "date_from": "",
        "keywords_any": [],
        "keywords_all": [],
        "categories": ["cs.CV", "cs.AI", "cs.RO", "cs.LG"],
    },
    "sources": {
        "arxiv": {
            "enabled": True,
            "query": "",
            "sort_by": "submittedDate",
            "sort_order": "descending",
        },
        "openreview": {
            "enabled": False,
            "venue_ids": [],
        },
        "cvf": {
            "enabled": False,
            "proceedings": [],
        },
    },
    "pdf": {
        "max_pages": 80,
        "max_figures": 6,
        "figure_crop_height_ratio": 0.55,
        "figure_quality": {
            "enabled": True,
        },
    },
    "reader": {
        "provider": "codex_cli",
        "codex_command": "codex",
        "model": "",
        "profile": "",
        "timeout_sec": 1800,
        "max_text_chars": 110000,
        "attach_figures_to_codex": False,
        "oss": False,
        "local_provider": "",
    },
    "article": {
        "language": "zh-CN",
        "title_prefix": "论文解读",
        "max_figures": 5,
        "style": "wechat_research",
        "assets_dir_suffix": ".assets",
        "length_profile": "standard",
        "target_cn_chars": "",
        "min_cn_chars": "",
        "max_cn_chars": "",
    },
    "image_hosting": {
        "enabled": False,
        "provider": "picgo",
        "picgo_command": "npx",
        "picgo_args": ["picgo"],
        "config_path": "%APPDATA%\\picgo\\data.json",
        "timeout_sec": 300,
        "stage_with_unique_names": True,
        "staging_dir": "hosted-images",
        "cache_path": ".image_hosting_cache.json",
        "url_rewrite": {
            "enabled": False,
            "from_prefix": "",
            "to_prefix": "",
        },
    },
}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path).resolve()
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    config = deep_merge(DEFAULT_CONFIG, payload)
    config["_config_path"] = str(config_path)
    config["_config_dir"] = str(config_path.parent)
    root = Path(config["workspace"]["root"])
    if not root.is_absolute():
        root = config_path.parent / root
    config["workspace"]["root"] = str(root.resolve())
    return config
