"""Render original, text-free shot visuals locally with Pillow."""

from __future__ import annotations

import hashlib
import math
import random
import re
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

_PALETTES = {
    "landscape": (
        ("#18293A", "#DC8E70", "#FFD19A", "#12383E"),
        ("#1B2B40", "#87AAAC", "#E2D9AE", "#293E3B"),
    ),
    "water": (
        ("#17283C", "#5899A3", "#C9DEB9", "#0D313C"),
        ("#232F52", "#B77981", "#F8B594", "#263B61"),
    ),
    "city": (
        ("#232139", "#A96D83", "#F8B989", "#192336"),
        ("#162534", "#547786", "#A8D9C6", "#272639"),
    ),
    "space": (
        ("#090D24", "#3B356E", "#B4A3F4", "#251E49"),
        ("#0C1824", "#2E5D67", "#A6DCC1", "#1C3C48"),
    ),
    "abstract": (
        ("#182731", "#66777C", "#EBA883", "#234650"),
        ("#261F36", "#936A76", "#F0BF9F", "#433052"),
        ("#202536", "#5C678A", "#C7CEEE", "#323E62"),
    ),
}
_TERMS = {
    "landscape": (
        r"mountains?|forests?|woods|valleys?|deserts?|landscapes?|outdoors?|hills?|"
        r"(?:berg|wald|wälder|wüste|landschaft|hügel)\w*|täler|tal"
    ),
    "water": (
        r"oceans?|lakes?|seas?|seaside|beach(?:es)?|water|coasts?|rivers?|"
        r"(?:meer|ozean|küste|wasser|strand|fluss)\w*|see|seen"
    ),
    "city": (
        r"city|cities|streets?|urban|skylines?|buildings?|skyscrapers?|"
        r"(?:stadt|städte|straße|gebäude|hochhaus|hochhäuser)\w*"
    ),
    "space": r"space|planets?|nebulae?|galaxy|galaxies|orbits?|stars?|(?:weltraum|galaxie|stern|kosmos)\w*",
}
_SCENE_PATTERNS = {name: re.compile(rf"\b(?:{terms})\b") for name, terms in _TERMS.items()}


def _mix(a, b, weight):
    return tuple(round(x + (y - x) * weight) for x, y in zip(a, b))


def _disc(draw, x, y, radius, color):
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)


def _backdrop(size, palette, focus):
    dark, ambient, light, _ = palette
    # Interpolate a small light field, then sample it smoothly at drawing resolution.
    width, height = 72, 72
    pixels = []
    for y in range(height):
        v = y / height
        for x in range(width):
            u = x / width
            glow = math.exp(-((u - focus) ** 2 * 5 + (v - .40) ** 2 * 14))
            base = _mix(dark, ambient, .10 + .52 * glow + .15 * v)
            pixels.append(_mix(base, light, .18 * glow))
    background = Image.new("RGB", (width, height))
    background.putdata(pixels)
    return background.resize(size, Image.Resampling.BICUBIC)


def _landscape(draw, size, palette, focus, rng):
    width, height = size
    dark, ambient, light, ink = palette
    unit = min(size)
    _disc(draw, width * focus, height * .32, unit * .09, light)
    for layer in range(5):
        baseline = height * (.53 + .095 * layer)
        amplitude = unit * (.24 - .021 * layer)
        points = []
        for vertex in range(19):
            x = vertex * width / 18
            y = baseline - amplitude * rng.uniform(.0, 1.0)
            points.append((x, y))
        tone = _mix(_mix(ambient, light, .16), _mix(ink, dark, .35), layer / 4)
        draw.polygon([*points, (width, height), (0, height)], fill=tone)


def _water(draw, size, palette, focus, rng):
    width, height = size
    dark, ambient, light, ink = palette
    unit = min(size)
    horizon = .53 * height
    _disc(draw, width * focus, height * .43, .11 * unit, light)
    for y in range(round(horizon), height):
        depth = (y - horizon) / (height - horizon)
        draw.line((0, y, width, y), fill=_mix(_mix(ambient, ink, .35), dark, depth * .80))
    for _ in range(180):
        depth = rng.random()
        y = horizon + depth * (height - horizon)
        x = rng.uniform(-.05, 1.05) * width
        shimmer = max(0, 1 - abs(x / width - focus) / (.10 + depth * .25))
        tone = _mix(ambient, light, shimmer)
        tone = _mix(ink, tone, rng.uniform(.32, .82))
        length = unit * rng.uniform(.008, .16) * (.25 + depth)
        draw.line((x, y, x + length, y), fill=tone, width=max(1, round(unit * depth / 340)))


def _city(draw, size, palette, focus, rng):
    width, height = size
    dark, ambient, light, ink = palette
    unit = min(size)
    _disc(draw, focus * width, height * .31, .12 * unit, _mix(light, ambient, .2))
    for layer in range(3):
        x = rng.uniform(-.08, -.01) * width
        baseline = height * (.69 + layer * .14)
        tone = _mix(ambient, _mix(ink, dark, .5), .55 + layer * .20)
        while x < width:
            building_width = rng.uniform(.06, .16) * unit
            top = baseline - rng.uniform(.10, .34) * unit
            draw.rectangle((x, top, x + building_width, baseline), fill=tone)
            if layer < 2 and rng.random() < .32:
                draw.line((x + building_width * .5, top - unit * .035, x + building_width * .5, top), fill=tone)
            step = max(4, round(unit * .024))
            for row in range(round(top) + step, round(baseline) - step, step):
                for col in range(round(x) + step, round(x + building_width) - step // 2, step):
                    if rng.random() < .35:
                        draw.rectangle((col, row, col + step * .24, row + step * .18), fill=_mix(tone, light, .42))
            x += building_width + rng.uniform(.004, .021) * unit
        draw.rectangle((0, baseline, width, height), fill=tone)


def _space(draw, size, palette, focus, rng):
    width, height = size
    dark, ambient, light, ink = palette
    unit = min(size)
    for _ in range(150):
        star = rng.uniform(.20, .84)
        _disc(draw, rng.uniform(0, width), rng.uniform(0, height), unit * star ** 2 / 325, _mix(ambient, light, star))
    cx, cy = width * focus, height * .43
    radius = unit * .24
    _disc(draw, cx, cy, radius * 1.015, _mix(ambient, light, .6))
    # Nested offset circles form an illuminated crescent on the planet rim.
    for step in range(36):
        shade = step / 35
        _disc(draw, cx + radius * .16 * shade, cy + radius * .08 * shade,
              radius * (1 - .20 * shade), _mix(ambient, dark, shade * .85))
    for scale in (.75, .91, 1.14):
        dx, dy = radius * 2 * scale, radius * .49 * scale
        draw.arc((cx - dx, cy - dy, cx + dx, cy + dy), 0, 180, fill=_mix(ink, light, .68),
                 width=max(1, round(unit * .0025)))


def _abstract(draw, size, palette, focus, rng):
    width, height = size
    dark, ambient, light, ink = palette
    unit = min(size)
    cx, cy = width * focus, height * .43
    angle = rng.uniform(-.8, .8)
    for index in range(12):
        offset = (index - 5.5) * unit * .044
        x = cx + offset * math.cos(angle)
        y = cy + offset * math.sin(angle)
        radius = unit * (.11 + (1 - abs(index - 5.5) / 8) * .15)
        _disc(draw, x, y, radius, _mix(ink, light, index / 16))
        draw.arc((x - radius, y - radius, x + radius, y + radius), 200, 320,
                 fill=_mix(ambient, light, .55), width=max(1, round(unit / 380)))
    for _ in range(24):
        x = cx + rng.uniform(-.46, .46) * unit
        y = cy + rng.uniform(-.36, .36) * unit
        _disc(draw, x, y, unit * rng.uniform(.0015, .0045), _mix(dark, light, .62))


_SCENES = {"landscape": _landscape, "water": _water, "city": _city, "space": _space, "abstract": _abstract}


def generate_shot_visual(description: str, size: tuple[int, int], seed: str | int, output_path: str | Path) -> Path:
    """Draw a deterministic RGB PNG at the requested canvas size and return its path."""
    if min(size) < 1:
        raise ValueError("Shot visual size must be positive.")
    description = " ".join(description.casefold().split())
    digest = hashlib.sha256(f"{seed}\0{description}".encode("utf-8")).digest()
    rng = random.Random(digest)
    scores = {name: len(pattern.findall(description)) for name, pattern in _SCENE_PATTERNS.items()}
    scene = max(scores, key=scores.__getitem__) if any(scores.values()) else "abstract"
    palette = tuple(ImageColor.getrgb(color) for color in rng.choice(_PALETTES[scene]))
    scale = min(2, 1280 / max(size))
    drawing_size = tuple(max(1, round(dimension * scale)) for dimension in size)
    focus = rng.uniform(.33, .67)
    image = _backdrop(drawing_size, palette, focus)
    _SCENES[scene](ImageDraw.Draw(image), drawing_size, palette, focus, rng)

    grain_size = tuple(max(1, dimension // 2) for dimension in drawing_size)
    grain = Image.frombytes("L", grain_size, rng.randbytes(math.prod(grain_size)))
    grain = grain.resize(drawing_size, Image.Resampling.BILINEAR).convert("RGB")
    image = Image.blend(image, grain, .045)
    if drawing_size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    path = Path(output_path)
    image.save(path, format="PNG")
    return path
