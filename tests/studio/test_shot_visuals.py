from PIL import Image, ImageChops
from studio.shot_visuals import generate_shot_visual
from studio.storyboard import storyboard_shots


def test_shot_visual_is_a_reproducible_full_canvas_png(tmp_path):
    first = tmp_path / "first.png"
    second = tmp_path / "second.png"
    size = (181, 320)

    assert generate_shot_visual("Berglandschaft bei Sonnenaufgang", size, 1, first) == first
    generate_shot_visual("Berglandschaft bei Sonnenaufgang", size, 1, second)

    assert first.read_bytes() == second.read_bytes()
    with Image.open(first) as image:
        assert image.size == size
        assert image.format == "PNG"
        assert image.mode == "RGB"
        assert image.getcolors(256) is None


def test_shot_visual_varies_with_description_and_seed(tmp_path):
    size = (320, 181)
    scene = tmp_path / "scene.png"
    other_scene = tmp_path / "other-scene.png"
    other_seed = tmp_path / "other-seed.png"
    generate_shot_visual("A mountain at sunrise", size, 1, scene)
    generate_shot_visual("City skyline at dusk", size, 1, other_scene)
    generate_shot_visual("A mountain at sunrise", size, 2, other_seed)

    with Image.open(scene) as original, Image.open(other_scene) as alternate, Image.open(other_seed) as variant:
        assert ImageChops.difference(original, alternate).getbbox() == (0, 0, *size)
        assert ImageChops.difference(original, variant).getbbox() == (0, 0, *size)


def test_storyboard_keeps_numbered_shots_with_mixed_timing_formats():
    plan = "Shot plan\n- **Shot 1:** [00:00–00:03] Coast\n* Shot 2 — [00:03–00:10] City\n3. 2,5 Sekunden – Ende"
    assert [seconds for _, seconds in storyboard_shots(plan)] == [3.0, 7.0, 2.5]


def test_seconds_ranges_use_their_span_not_the_range_end():
    plan = (
        "1. 0.0–2.0s (60f): Title card, centered framing\n"
        "2. 2.0–6.0s (120f): Wide 9:16, lantern reflections\n"
        "3. 6.0–10.0s (120f): Low-angle tracking, slow pan\n"
        "4. 10.0–14.0s (120f): Medium rooftop skyline\n"
        "5. 14.0–18.0s (120f): Wide cityscape, softened glow"
    )
    assert [seconds for _, seconds in storyboard_shots(plan)] == [2.0, 4.0, 4.0, 4.0, 4.0]


def test_seconds_ranges_accept_units_on_both_ends():
    assert storyboard_shots("1. 2.0s – 6.0s: Wide")[0][1] == 4.0


def test_label_prefixed_duration_is_not_a_range():
    assert storyboard_shots("Bild 2 — 4 Sekunden")[0][1] == 4.0
    assert storyboard_shots("Take 2 — 4 seconds")[0][1] == 4.0
