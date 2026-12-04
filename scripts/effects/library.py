"""Effects Library — reale FFmpeg-Effekte mit Parametern.

Jeder Effekt beschreibt eine tatsächlich ausführbare Filterkette. Die Vorschau
wird später mit exakt dieser Kette gerendert; es gibt keine dekorativen
Einträge ohne Implementierung.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

# FFmpeg-Filtergraph verlangt die Windows-Laufwerksangabe in einfachen
# Anfuehrungszeichen mit maskiertem Doppelpunkt.
FONT_BOLD = "'C\\:/Windows/Fonts/arialbd.ttf'"
FONT_REGULAR = "'C\\:/Windows/Fonts/arial.ttf'"


@dataclass(frozen=True)
class EffectParameter:
    name: str
    label: str
    default: float
    minimum: float
    maximum: float
    unit: str = ""


@dataclass(frozen=True)
class Effect:
    effect_id: str
    name: str
    category: str
    description: str
    parameters: tuple[EffectParameter, ...] = ()
    audio: bool = False
    notes: str = ""

    def defaults(self) -> dict[str, float]:
        return {p.name: p.default for p in self.parameters}

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["parameters"] = [asdict(p) for p in self.parameters]
        return data


EFFECTS: dict[str, Effect] = {
    # -- Cinematic --------------------------------------------------------
    "film_grain": Effect(
        effect_id="film_grain",
        name="Film Grain",
        category="cinematic",
        description="Analoger Filmkorn-Look über zeitlich variierendes Rauschen.",
        parameters=(EffectParameter("strength", "Stärke", 14, 0, 60),),
    ),
    "vignette": Effect(
        effect_id="vignette",
        name="Vignette",
        category="cinematic",
        description="Dunkelt die Ränder ab und lenkt den Blick zur Bildmitte.",
        parameters=(EffectParameter("angle", "Winkel", 0.55, 0.1, 2.0, "rad"),),
    ),
    "chromatic_aberration": Effect(
        effect_id="chromatic_aberration",
        name="Chromatic Aberration",
        category="cinematic",
        description="Verschiebt Rot- und Blaukanal gegenläufig (anamorphotischer Look).",
        parameters=(EffectParameter("shift", "Verschiebung", 3, 0, 20, "px"),),
    ),
    "bloom": Effect(
        effect_id="bloom",
        name="Bloom",
        category="cinematic",
        description="Additives Weichzeichnen heller Bereiche für Kinolicht.",
        parameters=(
            EffectParameter("sigma", "Radius", 18, 1, 60),
            EffectParameter("opacity", "Intensität", 0.45, 0, 1),
        ),
    ),
    "halation": Effect(
        effect_id="halation",
        name="Halation",
        category="cinematic",
        description="Rötlicher Lichthof um Spitzlichter, wie bei analogem Film.",
        parameters=(EffectParameter("opacity", "Intensität", 0.35, 0, 1),),
    ),
    "letterbox": Effect(
        effect_id="letterbox",
        name="Cinema Letterbox",
        category="cinematic",
        description="Setzt schwarze Balken für 2.39:1 innerhalb des Bildes.",
        parameters=(EffectParameter("ratio", "Balkenhöhe", 0.06, 0.02, 0.15),),
    ),
    "teal_orange": Effect(
        effect_id="teal_orange",
        name="Teal & Orange Grade",
        category="cinematic",
        description="Klassisches Blockbuster-Grading: kühle Schatten, warme Lichter.",
        parameters=(EffectParameter("strength", "Stärke", 0.35, 0, 1),),
    ),
    "contrast_saturation": Effect(
        effect_id="contrast_saturation",
        name="Contrast & Saturation",
        category="cinematic",
        description="Direkte Korrektur von Kontrast, Sättigung und Gamma.",
        parameters=(
            EffectParameter("contrast", "Kontrast", 1.15, 0.5, 2.0),
            EffectParameter("saturation", "Sättigung", 1.1, 0, 2.5),
            EffectParameter("gamma", "Gamma", 1.0, 0.5, 2.0),
        ),
    ),
    "sharpen": Effect(
        effect_id="sharpen",
        name="Detail Sharpening",
        category="cinematic",
        description="Unscharfmaskierung für mehr Mikrodetails.",
        parameters=(EffectParameter("amount", "Stärke", 1.0, 0, 3),),
    ),
    # -- Camera (2D simulation) ------------------------------------------
    "push_in": Effect(
        effect_id="push_in",
        name="Push In (2D)",
        category="camera",
        description="Simulierter Kamera-Push per Zoompan — keine echte 3D-Kamera.",
        parameters=(
            EffectParameter("speed", "Tempo", 0.0006, 0.0001, 0.004),
            EffectParameter("max_zoom", "Max. Zoom", 1.25, 1.05, 2.0),
        ),
    ),
    "pan_right": Effect(
        effect_id="pan_right",
        name="Pan Right (2D)",
        category="camera",
        description="Horizontaler Schwenk über ein leicht gezoomtes Bild.",
        parameters=(EffectParameter("zoom", "Zoom", 1.18, 1.02, 1.8),),
    ),
    "handheld": Effect(
        effect_id="handheld",
        name="Handheld Shake (2D)",
        category="camera",
        description="Deterministisches Verwackeln aus Sinusbewegungen, kein Zufallsrauschen.",
        parameters=(EffectParameter("amount", "Stärke", 8, 0, 40, "px"),),
    ),
    "motion_blur": Effect(
        effect_id="motion_blur",
        name="Temporal Motion Blur",
        category="camera",
        description="Echte temporale Verwischung über mehrere Frames.",
        parameters=(EffectParameter("frames", "Frames", 6, 2, 16),),
    ),
    # -- Transitions ------------------------------------------------------
    "fade": Effect(
        effect_id="fade",
        name="Fade In / Out",
        category="transitions",
        description="Weiches Ein- und Ausblenden am Clip-Rand.",
        parameters=(EffectParameter("duration", "Dauer", 0.6, 0.1, 2.0, "s"),),
    ),
    "whip_pan": Effect(
        effect_id="whip_pan",
        name="Whip Pan Blur",
        category="transitions",
        description="Horizontaler Bewegungsunschärfe-Sweep als Übergang.",
        parameters=(EffectParameter("size", "Blur", 24, 2, 60),),
    ),
    "film_burn": Effect(
        effect_id="film_burn",
        name="Film Burn",
        category="transitions",
        description="Warmer Lichtblitz über das gesamte Bild.",
        parameters=(EffectParameter("opacity", "Intensität", 0.55, 0, 1),),
    ),
    # -- Motion Graphics --------------------------------------------------
    "lower_third": Effect(
        effect_id="lower_third",
        name="Lower Third",
        category="motion_graphics",
        description="Animierter Bauchbinden-Titel mit Akzentlinie.",
        parameters=(EffectParameter("hold", "Haltezeit", 2.0, 0.5, 5.0, "s"),),
    ),
    "title_card": Effect(
        effect_id="title_card",
        name="Animated Title",
        category="motion_graphics",
        description="Zentrierter Titel mit Fade und Letter-Spacing-Look.",
        parameters=(EffectParameter("fade", "Einblendung", 0.5, 0.1, 2.0, "s"),),
    ),
    "progress_bar": Effect(
        effect_id="progress_bar",
        name="Progress Bar",
        category="motion_graphics",
        description="Laufender Fortschrittsbalken am unteren Bildrand.",
        parameters=(EffectParameter("height", "Höhe", 8, 2, 30, "px"),),
    ),
    "data_bars": Effect(
        effect_id="data_bars",
        name="Animated Data Bars",
        category="motion_graphics",
        description="Drei animierte Balken für Daten- und Wissenschaftsgrafik.",
        parameters=(EffectParameter("speed", "Tempo", 1.0, 0.2, 3.0),),
    ),
    # -- Audio ------------------------------------------------------------
    "loudness_normalize": Effect(
        effect_id="loudness_normalize",
        name="Loudness Normalization",
        category="audio",
        description="EBU R128 Normalisierung auf -14 LUFS mit -1 dBTP Limit.",
        audio=True,
    ),
}


def get_effect(effect_id: str) -> Effect:
    try:
        return EFFECTS[effect_id]
    except KeyError as exc:
        raise KeyError(f"Unbekannter Effekt: {effect_id}") from exc


def _p(values: dict[str, float], effect: Effect, name: str) -> float:
    param = next((item for item in effect.parameters if item.name == name), None)
    value = float(values.get(name, param.default if param else 0.0))
    if param is not None:
        value = max(param.minimum, min(param.maximum, value))
    return value


def build_filter(
    effect_id: str,
    values: dict[str, float] | None = None,
    *,
    width: int = 720,
    height: int = 1280,
    fps: int = 24,
    duration: float = 3.0,
) -> str:
    """Erzeugt die tatsächliche FFmpeg-Filterkette für einen Effekt."""
    effect = get_effect(effect_id)
    values = values or {}
    frames = max(1, round(duration * fps))

    if effect_id == "film_grain":
        strength = int(round(_p(values, effect, "strength")))  # noqa: RUF046
        return f"noise=alls={strength}:allf=t+u"
    if effect_id == "vignette":
        angle = _p(values, effect, "angle")
        return f"vignette=angle={angle:.3f}"
    if effect_id == "chromatic_aberration":
        shift = int(_p(values, effect, "shift"))
        return f"rgbashift=rh={shift}:bh=-{shift}"
    if effect_id == "bloom":
        sigma = _p(values, effect, "sigma")
        opacity = _p(values, effect, "opacity")
        return (
            "split[a][b];[b]lutyuv=y='if(gt(val,170),val,0)',"
            f"gblur=sigma={sigma:.1f},format=gbrp[soft];"
            f"[a]format=gbrp[base];[base][soft]blend=all_mode=screen:all_opacity={opacity:.2f},"
            "format=yuv420p"
        )
    if effect_id == "halation":
        opacity = _p(values, effect, "opacity")
        return (
            "split[a][b];[b]lutyuv=y='if(gt(val,190),val,0)',gblur=sigma=28,"
            "colorbalance=rs=0.55:gs=0.05:bs=-0.35,format=gbrp[halo];"
            f"[a]format=gbrp[base];[base][halo]blend=all_mode=screen:all_opacity={opacity:.2f},"
            "format=yuv420p"
        )
    if effect_id == "letterbox":
        ratio = _p(values, effect, "ratio")
        return (
            f"drawbox=x=0:y=0:w=iw:h=ih*{ratio:.3f}:color=black:t=fill,"
            f"drawbox=x=0:y=ih*(1-{ratio:.3f}):w=iw:h=ih*{ratio:.3f}:color=black:t=fill"
        )
    if effect_id == "teal_orange":
        strength = int(round(_p(values, effect, "strength")))  # noqa: RUF046
        return (
            f"colorbalance=rs={-0.25 * strength:.3f}:bs={0.35 * strength:.3f}:"
            f"rm={0.10 * strength:.3f}:bm={-0.10 * strength:.3f}:"
            f"rh={0.22 * strength:.3f}:bh={-0.18 * strength:.3f}"
        )
    if effect_id == "contrast_saturation":
        contrast = _p(values, effect, "contrast")
        saturation = _p(values, effect, "saturation")
        gamma = _p(values, effect, "gamma")
        return f"eq=contrast={contrast:.2f}:saturation={saturation:.2f}:gamma={gamma:.2f}"
    if effect_id == "sharpen":
        amount = _p(values, effect, "amount")
        return f"unsharp=5:5:{amount:.2f}:5:5:0"
    if effect_id == "push_in":
        speed = _p(values, effect, "speed")
        max_zoom = _p(values, effect, "max_zoom")
        return (
            f"zoompan=z='min(1+{speed:.4f}*on,{max_zoom:.2f})':d=1:"
            f"s={width}x{height}:fps={fps}"
        )
    if effect_id == "pan_right":
        zoom = _p(values, effect, "zoom")
        return (
            f"zoompan=z='{zoom:.2f}':x='(iw-iw/zoom)*on/{frames}':"
            f"y='(ih-ih/zoom)/2':d=1:s={width}x{height}:fps={fps}"
        )
    if effect_id == "handheld":
        amount = _p(values, effect, "amount")
        crop_w = width * 0.92
        crop_h = height * 0.92
        return (
            f"crop={crop_w:.0f}:{crop_h:.0f}:"
            f"{width * 0.04:.0f}+sin(n*0.7)*{amount:.1f}:"
            f"{height * 0.04:.0f}+cos(n*0.5)*{amount:.1f},"
            f"scale={width}:{height}"
        )
    if effect_id == "motion_blur":
        count = int(_p(values, effect, "frames"))
        return f"tmix=frames={count}"
    if effect_id == "fade":
        fade_d = _p(values, effect, "duration")
        fade_d = min(fade_d, max(0.1, duration / 2))
        return f"fade=t=in:st=0:d={fade_d:.2f},fade=t=out:st={duration - fade_d:.2f}:d={fade_d:.2f}"
    if effect_id == "whip_pan":
        size = int(_p(values, effect, "size"))
        return f"avgblur=sizeX={size}:sizeY=1,eq=contrast=1.05"
    if effect_id == "film_burn":
        opacity = _p(values, effect, "opacity")
        return (
            "split[a][b];[b]gblur=sigma=40,colorchannelmixer=rr=1.0:gg=0.45:bb=0.12,"
            f"eq=brightness=0.20,format=gbrp[burn];[a]format=gbrp[base];"
            f"[base][burn]blend=all_mode=screen:all_opacity={opacity:.2f},format=yuv420p"
        )
    if effect_id == "lower_third":
        hold = _p(values, effect, "hold")
        end = min(duration, 0.4 + hold)
        return (
            f"drawbox=x=48:y=ih-300:w=560:h=132:color=0x05080f@0.82:t=fill:"
            f"enable='between(t,0.3,{end:.2f})',"
            f"drawbox=x=48:y=ih-300:w=6:h=132:color=0x4cc9f0:t=fill:"
            f"enable='between(t,0.3,{end:.2f})',"
            f"drawtext=fontfile={FONT_BOLD}:text='LIVE CINEMA STUDIO':fontcolor=white:"
            f"fontsize=38:x=78:y=h-278:enable='between(t,0.3,{end:.2f})',"
            f"drawtext=fontfile={FONT_REGULAR}:text='Produced by Faceless Studio AI':"
            f"fontcolor=0x9fb4c7:fontsize=22:x=80:y=h-226:enable='between(t,0.3,{end:.2f})'"
        )
    if effect_id == "title_card":
        fade_d = _p(values, effect, "fade")
        return (
            f"drawtext=fontfile={FONT_BOLD}:text='FACELESS':fontcolor=white:fontsize=96:"
            f"x=(w-text_w)/2:y=h*0.40:alpha='min(1,t/{fade_d:.2f})',"
            f"drawtext=fontfile={FONT_REGULAR}:text='STUDIO AI':fontcolor=0x4cc9f0:fontsize=48:"
            f"x=(w-text_w)/2:y=h*0.48:alpha='min(1,t/{fade_d:.2f})'"
        )
    if effect_id == "progress_bar":
        bar = int(_p(values, effect, "height"))
        return (
            f"drawbox=x=0:y=ih-{bar}:w=iw*t/{duration:.2f}:h={bar}:"
            "color=0x4cc9f0@0.9:t=fill"
        )
    if effect_id == "data_bars":
        speed = _p(values, effect, "speed")
        bars = []
        for index, factor in enumerate((0.42, 0.66, 0.86)):
            x = 150 + index * 140
            height_share = factor * speed
            bars.append(
                f"drawbox=x={x}:y='ih*0.62-ih*0.34*min(1,t*{speed:.2f})':w=86:"
                f"h='ih*0.34*min(1,t*{speed:.2f})*{height_share:.2f}':"
                f"color=0x4cc9f0@{0.55 + index * 0.15:.2f}:t=fill"
            )
        return ",".join(bars)
    raise KeyError(f"Effekt hat keine Videofilterkette: {effect_id}")


def video_effects() -> list[Effect]:
    return [effect for effect in EFFECTS.values() if not effect.audio]
