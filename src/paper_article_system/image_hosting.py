from __future__ import annotations

import json
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .utils import ensure_dir, safe_slug, write_json


IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
HTML_IMAGE_RE = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"'][^>]*>", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s)]+")


def publish_article_images(markdown_path: str | Path, config: dict[str, Any]) -> dict[str, str]:
    settings = config.get("image_hosting", {})
    if not settings.get("enabled"):
        return {}
    if settings.get("provider", "picgo") != "picgo":
        raise ValueError(f"Unsupported image_hosting.provider: {settings.get('provider')}")

    article_path = Path(markdown_path)
    article = article_path.read_text(encoding="utf-8")
    cache_path = Path(settings.get("cache_path") or article_path.parent / ".image_hosting_cache.json")
    if not cache_path.is_absolute():
        cache_path = Path(config["workspace"]["root"]) / cache_path
    cache = _read_cache(cache_path)
    uploader = PicGoUploader(settings)
    cache_dirty = False

    replacements: dict[str, str] = {}
    for image_ref in _iter_image_refs(article):
        if URL_RE.fullmatch(image_ref) or image_ref.startswith("#"):
            continue
        source = _resolve_image_ref(image_ref, article_path)
        if not source.exists():
            continue
        cache_key = str(source.resolve())
        source_hash = _file_sha256(source)
        cached = cache.get(cache_key)
        url = _cached_url(cached)
        cached_hash = _cached_hash(cached)
        if not url or cached_hash != source_hash:
            staged = _stage_image(source, article_path, settings, config)
            url = uploader.upload(staged)
            cache[cache_key] = {
                "url": url,
                "sha256": source_hash,
                "size": source.stat().st_size,
            }
            cache_dirty = True
        else:
            rewritten_url = rewrite_hosted_url(url, settings)
            if rewritten_url != url:
                url = rewritten_url
                cache[cache_key] = {
                    "url": url,
                    "sha256": source_hash,
                    "size": source.stat().st_size,
                }
                cache_dirty = True
        replacements[image_ref] = url

    if replacements or cache_dirty:
        for old, new in replacements.items():
            article = article.replace(f"]({old})", f"]({new})")
            article = article.replace(f'src="{old}"', f'src="{new}"')
            article = article.replace(f"src='{old}'", f"src='{new}'")
        if replacements:
            article_path.write_text(article, encoding="utf-8")
        write_json(cache_path, cache)
        if replacements:
            _write_article_assets_manifest(article_path, replacements)
    return replacements


def _iter_image_refs(article: str) -> list[str]:
    refs = [image_ref for _, image_ref in IMAGE_RE.findall(article)]
    refs.extend(HTML_IMAGE_RE.findall(article))
    seen: set[str] = set()
    unique: list[str] = []
    for ref in refs:
        if ref not in seen:
            seen.add(ref)
            unique.append(ref)
    return unique


class PicGoUploader:
    def __init__(self, settings: dict[str, Any]):
        self.command = settings.get("picgo_command") or "npx"
        self.args = settings.get("picgo_args") or ["picgo"]
        self.config_path = _expand(settings.get("config_path") or "%APPDATA%\\picgo\\data.json")
        self.timeout = int(settings.get("timeout_sec") or 300)
        self.settings = settings

    def upload(self, image_path: str | Path) -> str:
        command = _resolve_command(self.command)
        args = [*command, *self.args, "upload", "-c", str(self.config_path), str(Path(image_path))]
        result = subprocess.run(
            args,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=self.timeout,
            check=False,
            env=_utf8_env(),
        )
        output = f"{result.stdout}\n{result.stderr}"
        if result.returncode != 0:
            raise RuntimeError(f"PicGo upload failed for {image_path}:\n{output.strip()}")
        urls = URL_RE.findall(output)
        if not urls:
            raise RuntimeError(f"PicGo upload did not return a URL for {image_path}:\n{output.strip()}")
        return rewrite_hosted_url(urls[-1], self.settings)


def rewrite_hosted_url(url: str, settings: dict[str, Any]) -> str:
    rewrite = settings.get("url_rewrite") or {}
    if not rewrite.get("enabled"):
        return url
    rules = list(rewrite.get("rules") or [])
    if rewrite.get("from_prefix") and rewrite.get("to_prefix"):
        rules.append(
            {
                "from_prefix": rewrite["from_prefix"],
                "to_prefix": rewrite["to_prefix"],
            }
        )
    for rule in rules:
        from_prefix = str(rule.get("from_prefix") or "").rstrip("/")
        to_prefix = str(rule.get("to_prefix") or "").rstrip("/")
        if from_prefix and to_prefix and url.startswith(from_prefix):
            return to_prefix + url[len(from_prefix) :]
    return url


def _resolve_image_ref(image_ref: str, article_path: Path) -> Path:
    value = image_ref.strip().replace("/", os.sep)
    path = Path(value)
    if path.is_absolute():
        return path
    return (article_path.parent / path).resolve()


def _stage_image(source: Path, article_path: Path, settings: dict[str, Any], config: dict[str, Any]) -> Path:
    if not settings.get("stage_with_unique_names", True):
        return source
    workspace = Path(config["workspace"]["root"])
    staging_dir = ensure_dir(settings.get("staging_dir") or workspace / "hosted-images")
    if not Path(staging_dir).is_absolute():
        staging_dir = ensure_dir(workspace / staging_dir)
    stem = safe_slug(article_path.stem, max_len=55)
    target = Path(staging_dir) / f"{stem}-{source.name}"
    if not target.exists() or target.stat().st_size != source.stat().st_size:
        shutil.copyfile(source, target)
    return target


def _read_cache(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {str(key): value for key, value in data.items()}


def _cached_url(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("url") or "")
    return str(value or "")


def _cached_hash(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("sha256") or "")
    return ""


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_article_assets_manifest(article_path: Path, replacements: dict[str, str]) -> None:
    assets_dir = article_path.with_name(article_path.stem + ".assets")
    if not assets_dir.exists():
        return
    entries = []
    for image_ref, hosted_url in replacements.items():
        local_path = _resolve_image_ref(image_ref, article_path)
        try:
            local_rel = local_path.resolve().relative_to(assets_dir.resolve()).as_posix()
        except ValueError:
            local_rel = local_path.name
        entries.append(
            {
                "local_file": local_rel,
                "hosted_url": hosted_url,
            }
        )
    write_json(assets_dir / "manifest.json", {"images": entries})


def _expand(value: str | Path) -> Path:
    return Path(os.path.expandvars(str(value))).expanduser()


def _resolve_command(command: str) -> list[str]:
    if os.name == "nt":
        found = shutil.which(command + ".cmd") or shutil.which(command + ".exe") or shutil.which(command)
    else:
        found = shutil.which(command)
    return [found or command]


def _utf8_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env
