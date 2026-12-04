"""Tests für die REA-Analyse (reine Funktionen, ohne FFmpeg)."""

from __future__ import annotations

from rea.analyze import Analysis, Shot, build_shots, build_video_md, infer_method


def test_build_shots_creates_contiguous_segments():
    shots = build_shots([2.0, 5.0], duration=8.0)

    assert [(s.start_s, s.end_s) for s in shots] == [(0.0, 2.0), (2.0, 5.0), (5.0, 8.0)]
    assert [s.duration_s for s in shots] == [2.0, 3.0, 3.0]


def test_build_shots_ignores_noise_and_duplicates():
    shots = build_shots([2.0, 2.05, 2.1, 0.0], duration=6.0)

    assert len(shots) == 2
    assert shots[0].start_s == 0.0


def test_build_shots_clamps_beyond_duration():
    shots = build_shots([99.0], duration=4.0)

    assert len(shots) == 1
    assert shots[0].end_s == 4.0


def test_infer_method_flags_vertical_low_motion_graphics():
    result = infer_method(
        {"width": 1080, "height": 1920},
        {"motion_energy": 0.4, "saturation_mean": 40, "cut_rate_per_min": 2},
    )

    assert result["label"] == "programmatic_motion_graphics"
    assert result["confidence"] == "medium"
    assert any("vertikales" in reason for reason in result["reasons"])


def _analysis() -> Analysis:
    return Analysis(
        video_id="demo",
        source="artifacts/demo.mp4",
        analyzed_at="2026-12-04T00:00:00Z",
        meta={"duration_s": 4.0, "width": 1080, "height": 1920, "fps": 24.0},
        style_dna={
            "shot_count": 2,
            "cut_rate_per_min": 30.0,
            "avg_shot_s": 2.0,
            "motion_energy": 1.2,
            "loudness_lufs": -16.0,
        },
        shots=[Shot(1, 0.0, 2.0, "keyframes/shot_01.jpg"), Shot(2, 2.0, 4.0)],
        interpretation={"label": "programmatic_motion_graphics", "confidence": "medium", "reasons": ["test"]},
        uncertainties=["heuristik"],
    )


def test_video_md_contains_all_required_sections():
    markdown = build_video_md(_analysis())

    for heading in ("## Meta", "## Style DNA", "## Shots", "## Uncertainties", "## Reconstruction Blueprint"):
        assert heading in markdown
    assert "1. 0.00-2.00s" in markdown
    assert "- loudness_lufs: -16.0" in markdown


def test_video_md_does_not_claim_providers_or_costs():
    markdown = build_video_md(_analysis()).lower()

    assert "provider:" not in markdown
    assert "kosten:" not in markdown


def test_update_index_merges_existing_analyses(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace

    import rea.analyze as analyze_module

    monkeypatch.setattr(analyze_module, "ARTIFACT_DIR", tmp_path)
    first = SimpleNamespace(video_id="one", to_dict=lambda: {"video_id": "one"})
    second = SimpleNamespace(video_id="two", to_dict=lambda: {"video_id": "two"})

    analyze_module.update_index([first])
    path = analyze_module.update_index([second])

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["count"] == 2
    assert {item["video_id"] for item in payload["analyses"]} == {"one", "two"}
