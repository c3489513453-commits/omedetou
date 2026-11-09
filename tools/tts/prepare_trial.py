from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any


STRUCTURE_SYMBOLS = re.compile(r"[～〜~+＋／/]+")
OPTIONAL_READING = re.compile(r"[（(]([^）)]+)[）)]")
REPEATED_PAUSES = re.compile(r"(?:\s*、\s*)+")


def adapt_title_text(source: str) -> str:
    """Create synthesis input without changing the stored title reading."""
    text = OPTIONAL_READING.sub(r"\1", source)
    text = STRUCTURE_SYMBOLS.sub("、", text)
    text = REPEATED_PAUSES.sub("、", text)
    return text.strip(" 、")


def _canonical_hash(value: Any) -> str:
    encoded = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _text_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _validate_output_directory(output_dir: Path, repository_root: Path | None) -> None:
    if repository_root is None:
        return
    root = repository_root.resolve()
    destination = output_dir.resolve()
    if not _is_within(destination, root):
        return
    allowed_roots = (root / ".tts-trials", root / "runtime")
    if not any(_is_within(destination, allowed.resolve()) for allowed in allowed_roots):
        raise ValueError("output must be a Git-ignored trial directory")


def _candidate_eligibility(candidate: dict[str, Any]) -> str:
    voice = candidate["voice"]
    required = (
        voice.get("commercial_use") is True,
        voice.get("educational_public_app") is True,
        voice.get("generated_audio_redistribution") is True,
        bool(voice.get("license")),
        bool(voice.get("license_snapshot")),
        bool(voice.get("source_url")),
    )
    return "eligible" if all(required) else "license_pending"


def prepare_trial(
    config_path: Path,
    output_dir: Path,
    *,
    repository_root: Path | None = None,
) -> Path:
    """Validate a trial definition and write its reproducible manifest."""
    _validate_output_directory(output_dir, repository_root)
    config = json.loads(config_path.read_text(encoding="utf-8"))

    samples: list[dict[str, str]] = []
    for sample in config["samples"]:
        source_text = sample["text"]
        synthesis_text = (
            adapt_title_text(source_text)
            if sample["kind"] == "title"
            else source_text.strip()
        )
        if not synthesis_text:
            raise ValueError(f"empty synthesis text for sample {sample['id']}")
        samples.append(
            {
                "id": sample["id"],
                "kind": sample["kind"],
                "source_text": source_text,
                "synthesis_text": synthesis_text,
                "text_sha256": _text_hash(synthesis_text),
            }
        )

    candidates: list[dict[str, Any]] = []
    for configured_candidate in config["candidates"]:
        candidate = deepcopy(configured_candidate)
        candidate["eligibility"] = _candidate_eligibility(candidate)
        candidate["config_sha256"] = _canonical_hash(candidate["preset"])
        candidates.append(candidate)

    manifest = {
        "schema_version": "1.0",
        "evaluation_id": config["evaluation_id"],
        "samples": samples,
        "candidates": candidates,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest_path
