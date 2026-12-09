from pathlib import Path

from studio.github_presenter import (
    github_slug,
    host_poses,
    local_role_text,
    trending_slug,
    usable_voiceover,
)


def test_github_selection_uses_trending_heading_and_explicit_repository_url():
    assert github_slug("Erkläre https://github.com/astral-sh/uv.") == "astral-sh/uv"
    assert github_slug("Erkläre https://github.com.example.org/astral-sh/uv") is None
    html = '<article><a href="/login">Sign in</a><h2><a href="/astral-sh/uv">uv</a></h2></article>'
    assert trending_slug(html) == "astral-sh/uv"


def test_daily_trending_skips_previously_published_repositories():
    html = (
        '<article><h2><a href="/astral-sh/uv">uv</a></h2></article>'
        '<article><h2><a href="/astral-sh/ruff">Ruff</a></h2></article>'
    )
    assert trending_slug(html, {"ASTRAL-SH/UV"}) == "astral-sh/ruff"


def test_local_role_outputs_stay_tied_to_the_chosen_repository():
    repo = {
        "slug": "astral-sh/uv",
        "url": "https://github.com/astral-sh/uv",
        "description": "Python package manager",
        "language": "Rust",
        "selection": "daily-trending",
    }
    assert repo["url"] in local_role_text("researcher", repo, [])
    assert local_role_text("writer", repo, []).startswith("Voiceover: Heute")
    assert local_role_text("cinematographer", repo, []).count(" | ") >= 8
    assert "fehlt" in local_role_text("qa", repo, [])


def test_github_voiceover_rejects_graphics_directions_and_excess_length():
    sentence = "Heute sehen wir uns ein Projekt für Python an. "
    assert usable_voiceover(sentence * 4)
    assert not usable_voiceover(sentence * 12)
    assert not usable_voiceover(sentence * 4 + "Grafik: Fenster öffnen.")


def test_host_has_fixed_identity_and_distinct_mouth_poses():
    path = Path(__file__).resolve().parents[2] / "characters" / "Sascha"
    frames = host_poses(path)
    assert frames[0].size == (480, 360)
    assert frames[0].tobytes() != frames[-1].tobytes()
    assert (
        frames[0].crop((0, 0, 480, 140)).tobytes()
        == frames[-1].crop((0, 0, 480, 140)).tobytes()
    )
