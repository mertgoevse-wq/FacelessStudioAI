"""Tests für die Effekt-Bibliothek (ohne FFmpeg-Ausführung)."""

from __future__ import annotations

import pytest
from effects.library import EFFECTS, build_filter, get_effect, video_effects


def test_all_effects_have_unique_ids_and_descriptions():
    assert len(EFFECTS) >= 15
    for effect_id, effect in EFFECTS.items():
        assert effect.effect_id == effect_id
        assert effect.description
        assert effect.category in {"cinematic", "camera", "transitions", "motion_graphics", "audio"}


def test_video_effects_exclude_audio():
    ids = {effect.effect_id for effect in video_effects()}

    assert "loudness_normalize" not in ids
    assert "film_grain" in ids


def test_film_grain_filter_uses_strength():
    assert build_filter("film_grain", {"strength": 22}) == "noise=alls=22:allf=t+u"


def test_parameter_is_clamped_to_declared_range():
    assert "alls=60" in build_filter("film_grain", {"strength": 9999})
    assert "alls=0" in build_filter("film_grain", {"strength": -50})


def test_letterbox_draws_two_bars():
    chain = build_filter("letterbox", {"ratio": 0.08})

    assert chain.count("drawbox") == 2
    assert "0.080" in chain


def test_push_in_zoompan_uses_frame_dimensions():
    chain = build_filter("push_in", {}, width=1080, height=1920, fps=30)

    assert "s=1080x1920" in chain
    assert "fps=30" in chain


def test_unknown_effect_raises():
    with pytest.raises(KeyError):
        get_effect("not-a-real-effect")


def test_parameters_have_bounds_and_defaults_inside_them():
    for effect in EFFECTS.values():
        for param in effect.parameters:
            assert param.minimum <= param.default <= param.maximum


def test_audio_effect_has_no_video_chain():
    with pytest.raises(KeyError):
        build_filter("loudness_normalize", {})
