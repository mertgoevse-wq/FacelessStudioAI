from __future__ import annotations

from pathlib import Path

from PIL import Image
from studio import github_presenter, github_top5

REPOS = [
    {
        "slug": "magnitudedev/magnitude",
        "url": "https://github.com/magnitudedev/magnitude",
        "description": "Open source inference engine that spreads models across GPU, RAM and SSD.",
        "language": "Rust",
        "stars": 15541,
    },
    {
        "slug": "BitterSecurity/Decepticon",
        "url": "https://github.com/BitterSecurity/Decepticon",
        "description": "Autonomous Hacking Agent for Red Team",
        "language": "Python",
        "stars": 10317,
    },
    {
        "slug": "unslothai/unsloth",
        "url": "https://github.com/unslothai/unsloth",
        "description": "Local UI to run and train LLMs and diffusion models.",
        "language": "Python",
        "stars": 83053,
    },
    {
        "slug": "hindsightai/hindsight",
        "url": "https://github.com/hindsightai/hindsight",
        "description": "Hindsight: Agent Memory That Learns",
        "language": "Python",
        "stars": 68916,
    },
    {
        "slug": "ruvnet/ruflo",
        "url": "https://github.com/ruvnet/ruflo",
        "description": "The original agent harness for multi-agent swarms.",
        "language": "TypeScript",
        "stars": 83962,
    },
]


def test_trending_slugs_collects_five_and_skips_seen_repositories():
    html = "".join(
        f'<article><h2><a href="/{repo["slug"]}">{repo["slug"]}</a></h2></article>'
        for repo in REPOS
    )
    slugs = github_top5.github_presenter.trending_slugs(html, 5)
    assert slugs == [repo["slug"] for repo in REPOS]
    assert github_top5.github_presenter.trending_slugs(
        html, 5, {"magnitudedev/magnitude"},
    )[0] == "BitterSecurity/Decepticon"


def test_english_script_names_every_repository_and_stays_in_short_form_range():
    script = github_top5.top5_script(REPOS)
    for repo in REPOS:
        assert repo["slug"].split("/")[-1].lower() in script.lower()
    assert 100 <= len(script.split()) <= 190
    assert "README example" in script
    assert "star count" in script
    assert "stars" not in script.lower()
    assert github_presenter.HOST_EN_VOICE == "piper:en_GB-alan-medium"


def test_shot_plan_has_a_hook_five_repositories_and_an_outro():
    shots = github_top5.shot_specs(REPOS)
    assert len(shots) == 7
    assert shots[0]["title"] == "TOP 5 GITHUB REPOS"
    assert shots[-1]["title"] == "MUST-HAVE"
    assert [shot["recipe"] for shot in shots][1:6] == ["angle", "move", "reshoot", "angle", "move"]
    assert all("no text" in shot["prompt"] for shot in shots)
    assert shots[1]["source"] == REPOS[0]["url"]


def test_label_still_keeps_the_vertical_canvas_and_draws_a_readable_card(tmp_path):
    source = tmp_path / "source.png"
    Image.new("RGB", (576, 1024), (20, 32, 44)).save(source)
    output = tmp_path / "labelled.png"
    github_top5.label_still(
        source, output,
        title="MAGNITUDE",
        subtitle="AI models across GPU, RAM and SSD · Rust",
        source="github.com/magnitudedev/magnitude",
        index=2, total=7, width=720, height=1280,
    )
    assert output.is_file()
    with Image.open(output) as image:
        assert image.size == (720, 1280)
    assert output.read_bytes() != source.read_bytes()


def test_wav_length_is_measured_not_guessed(tmp_path):
    import wave

    target = Path(tmp_path) / "voice.wav"
    with wave.open(str(target), "wb") as recording:
        recording.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        recording.writeframes(b"\x00\x00" * 16_000)
    assert github_top5._wav_seconds(target) == 2.0
