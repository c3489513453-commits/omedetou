from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tools.tts.prepare_trial import adapt_title_text, prepare_trial


SAMPLES = [
    {"id": "grammar_kai", "kind": "title", "text": "～甲斐がある"},
    {
        "id": "example_kai",
        "kind": "example",
        "text": "3時間待ったかいがあって、雨がやみ、美しい景色を見ることができた。",
    },
]


def write_config(path: Path, *, redistributable: bool = True) -> Path:
    payload = {
        "evaluation_id": "ja-naturalness-2026-10-07",
        "samples": SAMPLES,
        "candidates": [
            {
                "id": "candidate-a",
                "engine": {"name": "Example Engine", "version": "1.2.3", "license": "LGPL-3.0"},
                "voice": {
                    "name": "Example Voice",
                    "version": "2026.10",
                    "source_url": "https://example.invalid/voice",
                    "license": "Example Voice License",
                    "commercial_use": True,
                    "educational_public_app": True,
                    "generated_audio_redistribution": redistributable,
                    "attribution": "Example Voice",
                    "license_snapshot": "licenses/example-voice-2026-10-07.txt",
                },
                "preset": {"speed": 0.95, "pitch": 0.0, "style": "neutral"},
            }
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_adapt_title_text_turns_structure_symbols_into_pauses_without_mutating_source() -> None:
    source = "～（よ）うが／～（よ）うと＋甲斐"

    adapted = adapt_title_text(source)

    assert adapted == "ようが、ようと、甲斐"
    assert source == "～（よ）うが／～（よ）うと＋甲斐"


def test_prepare_trial_writes_fixed_inputs_provenance_and_hand_checked_hashes(tmp_path: Path) -> None:
    config_path = write_config(tmp_path / "trial.json")
    output_dir = tmp_path / "ignored-trials" / "trial-01"

    manifest_path = prepare_trial(config_path, output_dir)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "1.0"
    assert manifest["evaluation_id"] == "ja-naturalness-2026-10-07"
    assert manifest["samples"] == [
        {
            "id": "grammar_kai",
            "kind": "title",
            "source_text": "～甲斐がある",
            "synthesis_text": "甲斐がある",
            "text_sha256": hashlib.sha256("甲斐がある".encode()).hexdigest(),
        },
        {
            "id": "example_kai",
            "kind": "example",
            "source_text": "3時間待ったかいがあって、雨がやみ、美しい景色を見ることができた。",
            "synthesis_text": "3時間待ったかいがあって、雨がやみ、美しい景色を見ることができた。",
            "text_sha256": hashlib.sha256(
                "3時間待ったかいがあって、雨がやみ、美しい景色を見ることができた。".encode()
            ).hexdigest(),
        },
    ]
    candidate = manifest["candidates"][0]
    assert candidate["eligibility"] == "eligible"
    assert candidate["engine"]["name"] == "Example Engine"
    assert candidate["voice"]["name"] == "Example Voice"
    assert candidate["voice"]["license_snapshot"] == "licenses/example-voice-2026-10-07.txt"
    expected_config = json.dumps(candidate["preset"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert candidate["config_sha256"] == hashlib.sha256(expected_config.encode()).hexdigest()


def test_prepare_trial_marks_candidate_pending_when_redistribution_is_not_explicit(tmp_path: Path) -> None:
    config_path = write_config(tmp_path / "trial.json", redistributable=False)

    manifest_path = prepare_trial(config_path, tmp_path / "ignored-trials")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["candidates"][0]["eligibility"] == "license_pending"


def test_prepare_trial_rejects_output_inside_repository_tracked_paths(tmp_path: Path) -> None:
    config_path = write_config(tmp_path / "trial.json")
    repository = tmp_path / "repo"
    (repository / ".git").mkdir(parents=True)
    tracked_output = repository / "output" / "tts"

    with pytest.raises(ValueError, match="Git-ignored trial directory"):
        prepare_trial(config_path, tracked_output, repository_root=repository)


def test_prepare_trial_rejects_empty_synthesis_text(tmp_path: Path) -> None:
    config_path = write_config(tmp_path / "trial.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["samples"] = [{"id": "symbols-only", "kind": "title", "text": "～＋／"}]
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    with pytest.raises(ValueError, match="empty synthesis text"):
        prepare_trial(config_path, tmp_path / "ignored-trials")
