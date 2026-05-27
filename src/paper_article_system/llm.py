from __future__ import annotations

import subprocess
import tempfile
import os
import shutil
from pathlib import Path
from typing import Sequence


class LLMClient:
    def generate(self, prompt: str, images: Sequence[str | Path] | None = None) -> str:
        raise NotImplementedError


class DryRunClient(LLMClient):
    def generate(self, prompt: str, images: Sequence[str | Path] | None = None) -> str:
        return (
            "DRY_RUN_RESPONSE\n\n"
            "本次使用 dry_run provider，没有调用 Codex。下面是提示词开头，"
            "用于检查流水线是否正常：\n\n"
            + prompt[:3000]
        )


class CodexCliClient(LLMClient):
    def __init__(self, settings: dict):
        self.command = settings.get("codex_command") or "codex"
        self.command_args = _resolve_codex_command(self.command)
        self.model = settings.get("model") or ""
        self.profile = settings.get("profile") or ""
        self.timeout = int(settings.get("timeout_sec") or 1800)
        self.oss = bool(settings.get("oss"))
        self.local_provider = settings.get("local_provider") or ""

    def generate(self, prompt: str, images: Sequence[str | Path] | None = None) -> str:
        with tempfile.TemporaryDirectory(prefix="paper_codex_") as tmp:
            out_path = Path(tmp) / "last_message.md"
            args = [
                *self.command_args,
                "exec",
                "-",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "--output-last-message",
                str(out_path),
                "--color",
                "never",
            ]
            if self.model:
                args.extend(["--model", self.model])
            if self.profile:
                args.extend(["--profile", self.profile])
            if self.oss:
                args.append("--oss")
            if self.local_provider:
                args.extend(["--local-provider", self.local_provider])
            for image in images or []:
                args.extend(["--image", str(Path(image).resolve())])

            result = subprocess.run(
                args,
                input=prompt,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=self.timeout,
                check=False,
                env=_utf8_env(),
            )
            if out_path.exists():
                return out_path.read_text(encoding="utf-8", errors="ignore").strip()
            if result.returncode != 0:
                raise RuntimeError(
                    "Codex CLI failed with exit code "
                    f"{result.returncode}:\n{result.stderr.strip()}"
                )
            return result.stdout.strip()


def build_llm_client(config: dict) -> LLMClient:
    settings = config.get("reader", {})
    provider = settings.get("provider", "codex_cli")
    if provider == "dry_run":
        return DryRunClient()
    if provider == "codex_cli":
        return CodexCliClient(settings)
    raise ValueError(f"Unknown reader.provider: {provider}")


def _resolve_codex_command(command: str) -> list[str]:
    if os.name != "nt":
        return [command]

    raw = Path(command)
    candidates: list[str] = []
    if raw.suffix:
        candidates.append(str(raw))
    else:
        for suffix in [".cmd", ".exe", ".bat", ".ps1", ""]:
            found = shutil.which(command + suffix)
            if found:
                candidates.append(found)

    for candidate in candidates:
        suffix = Path(candidate).suffix.lower()
        if suffix in {".cmd", ".exe", ".bat"}:
            return [candidate]
    for candidate in candidates:
        if Path(candidate).suffix.lower() == ".ps1":
            return [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                candidate,
            ]
    return [command]


def _utf8_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env
