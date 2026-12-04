"""Template-Registry — sechs visuell unterschiedliche, real gerenderte Vorlagen.

Die Vorlagen sind deterministische Motion-Graphics-Renderings (FFmpeg), keine
KI-Videogenerierung. Jede Vorlage besitzt ein eigenes Farbschema, Format und
eine eigene Filterkette; die Vorschau wird mit exakt dieser Kette erzeugt.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

FONT_BOLD = "'C\\:/Windows/Fonts/arialbd.ttf'"
FONT_REGULAR = "'C\\:/Windows/Fonts/arial.ttf'"
FONT_MONO = "'C\\:/Windows/Fonts/consola.ttf'"


@dataclass(frozen=True)
class TemplateSpec:
    template_id: str
    name: str
    category: str
    description: str
    aspect: str
    width: int
    height: int
    duration_s: int
    palette: tuple[str, ...]
    parameters: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["palette"] = list(self.palette)
        data["parameters"] = list(self.parameters)
        return data


TEMPLATES: dict[str, TemplateSpec] = {
    "cinematic_documentary": TemplateSpec(
        template_id="cinematic_documentary",
        name="Cinematic Documentary",
        category="documentary",
        description="Warmes, entsättigtes Filmbild mit Letterbox, langsamer Fahrt und ruhiger Bauchbinde.",
        aspect="16:9",
        width=1280,
        height=720,
        duration_s=6,
        palette=("#0a0704", "#3a2a18", "#d9c3a0", "#f4a261"),
        parameters=("title", "subtitle", "grade_strength"),
    ),
    "what_if_science": TemplateSpec(
        template_id="what_if_science",
        name="What If Science",
        category="science",
        description="Vertikaler Wissenschafts-Look mit Sternfeld, Orbit-Grafik, Messwerten und Frage-Titel.",
        aspect="9:16",
        width=720,
        height=1280,
        duration_s=6,
        palette=("#02040a", "#0a1b3a", "#2f6f9f", "#9fd3ff"),
        parameters=("question", "metric_label", "metric_value"),
    ),
    "product_commercial": TemplateSpec(
        template_id="product_commercial",
        name="Premium Product Commercial",
        category="commercial",
        description="Dunkle Bühne, Rim-Light am Produkt, Licht-Sweep und Spec-Zeile für Tech-Produkte.",
        aspect="9:16",
        width=720,
        height=1280,
        duration_s=6,
        palette=("#05080f", "#0e2a47", "#4cc9f0", "#f8fafc"),
        parameters=("product", "claim", "spec"),
    ),
    "kinetic_typography": TemplateSpec(
        template_id="kinetic_typography",
        name="Kinetic Typography",
        category="motion_graphics",
        description="Drei harte Wortwechsel mit Kontrastfarben und Akzentbalken, 16:9.",
        aspect="16:9",
        width=1280,
        height=720,
        duration_s=6,
        palette=("#0b0b0f", "#f4f4f5", "#f43f5e", "#22d3ee"),
        parameters=("word_one", "word_two", "word_three"),
    ),
    "tech_launch": TemplateSpec(
        template_id="tech_launch",
        name="Technology Launch",
        category="technology",
        description="HUD-Raster, Eckmarken, Monospace-Labels und harter Produkt-Titel für Launches.",
        aspect="16:9",
        width=1280,
        height=720,
        duration_s=6,
        palette=("#03060b", "#0b1b2b", "#22d3ee", "#e2e8f0"),
        parameters=("product", "version", "tagline"),
    ),
    "infographic_explainer": TemplateSpec(
        template_id="infographic_explainer",
        name="Animated Infographic",
        category="explainer",
        description="Vertikale Daten-Grafik mit animierten Balken, Prozentwert und Quellenzeile.",
        aspect="9:16",
        width=720,
        height=1280,
        duration_s=6,
        palette=("#070b12", "#111c2b", "#38bdf8", "#fbbf24"),
        parameters=("headline", "metric", "source"),
    ),
}


def _t(value: str | None, fallback: str) -> str:
    """Maskiert Nutzertext für den FFmpeg-Filtergraphen.

    Doppelpunkte trennen Filteroptionen und muessen escaped werden. Ein
    einzelnes Prozentzeichen wird von der drawtext-Expansion abgelehnt und
    deshalb als ``pct`` ausgeschrieben.
    """
    text = (value or "").strip() or fallback
    return (
        text.replace("'", "\u2019")
        .replace(":", "\\:")
        .replace("%", " pct")
    )


def get_template(template_id: str) -> TemplateSpec:
    try:
        return TEMPLATES[template_id]
    except KeyError as exc:
        raise KeyError(f"Unbekannte Vorlage: {template_id}") from exc


def build_filter(
    template_id: str,
    *,
    duration: float | None = None,
    title: str | None = None,
    subtitle: str | None = None,
) -> str:
    """Erzeugt die komplette Filterkette einer Vorlage (ohne Quelle)."""
    spec = get_template(template_id)
    dur = duration or spec.duration_s
    frames = int(dur * 24)

    if template_id == "cinematic_documentary":
        return (
            f"zoompan=z='1.00+0.10*on/{frames}':d=1:s={spec.width}x{spec.height}:fps=24,"
            "eq=contrast=1.10:saturation=0.78:gamma=1.02,"
            "colorbalance=rs=0.06:gs=0.02:bs=-0.06:rm=0.04:bm=-0.04:rh=0.08:bh=-0.10,"
            "vignette=angle=0.6,"
            "drawbox=x=0:y=0:w=iw:h=ih*0.055:color=black:t=fill,"
            "drawbox=x=0:y=ih*(1-0.055):w=iw:h=ih*0.055:color=black:t=fill,"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(title, 'THE SLOWING EARTH')}':"
            "fontcolor=0xf2e6d0:fontsize=54:x=(w-text_w)/2:y=h*0.44:"
            "alpha='min(1,t/0.9)',"
            f"drawtext=fontfile={FONT_REGULAR}:text='{_t(subtitle, 'A CINEMATIC INVESTIGATION')}':"
            "fontcolor=0xd9c3a0@0.75:fontsize=22:x=(w-text_w)/2:y=h*0.55:"
            "alpha='min(1,max(0,(t-0.5)/0.8))',"
            "drawbox=x=(iw-120)/2:y=ih*0.62:w=120:h=2:color=0xf4a261@0.8:t=fill:"
            "enable='gte(t,0.8)'"
        )

    if template_id == "what_if_science":
        return (
            "drawgrid=w=72:h=72:t=1:c=0x2f6f9f@0.18,"
            f"drawtext=fontfile={FONT_MONO}:text='WHAT IF':fontcolor=0x9fd3ff:fontsize=26:"
            "x=(w-text_w)/2:y=h*0.14:alpha='min(1,t/0.6)',"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(title, 'THE EARTH SLOWED DOWN?')}':"
            "fontcolor=white:fontsize=44:x=(w-text_w)/2:y=h*0.20:"
            "alpha='min(1,max(0,(t-0.3)/0.7))',"
            "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':fontcolor=0x123a5e@0.55:"
            "fontsize=380:x=(w-text_w)/2:y=(h-text_h)/2,"
            "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':fontcolor=0x2f6f9f:"
            "fontsize=260:x=(w-text_w)/2:y=(h-text_h)/2,"
            "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='●':fontcolor=0x7fc4ff:"
            "fontsize=180:x=(w-text_w)/2:y=(h-text_h)/2,"
            "drawbox=x=(iw-430)/2:y=ih*0.49:w=430:h=2:color=0x9fd3ff@0.45:t=fill,"
            "drawbox=x=60:y=ih*0.78:w=iw-120:h=1:color=0x2f6f9f@0.5:t=fill,"
            f"drawtext=fontfile={FONT_MONO}:text='{_t(subtitle, 'DAY LENGTH  +00:00:00')}':"
            "fontcolor=0x9fd3ff:fontsize=22:x=60:y=h*0.80,"
            f"drawtext=fontfile={FONT_MONO}:text='MEASURED MODEL · NOT TO SCALE':"
            "fontcolor=0x5f7f9f:fontsize=16:x=60:y=h*0.86"
        )

    if template_id == "product_commercial":
        return (
            "drawbox=x=0:y=0:w=iw:h=ih:color=0x05080f@1:t=fill,"
            "drawbox=x=(iw-300)/2:y=ih*0.26:w=300:h=560:color=0x0e2a47@0.28:t=fill,"
            "drawbox=x=(iw-220)/2:y=ih*0.30:w=220:h=400:color=0x0b1220@0.98:t=fill,"
            "drawbox=x=(iw-220)/2:y=ih*0.30:w=220:h=400:color=0x4cc9f0@0.55:t=2,"
            "drawbox=x=(iw-160)/2:y=ih*0.30+34:w=160:h=6:color=0x4cc9f0@0.75:t=fill,"
            "drawbox=x=(iw-70)/2:y=ih*0.30+350:w=70:h=3:color=0x4cc9f0@0.5:t=fill,"
            "drawbox=x='-260+t*260':y=0:w=150:h=ih:color=white@0.05:t=fill,"
            f"drawtext=fontfile={FONT_MONO}:text='NEW · 2026':fontcolor=0x4cc9f0:fontsize=20:"
            "x=(w-text_w)/2:y=h*0.24:alpha='min(1,t/0.5)',"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(title, 'AURA ONE')}':fontcolor=white:"
            "fontsize=76:x=(w-text_w)/2:y=h*0.66:alpha='min(1,max(0,(t-0.4)/0.7))',"
            f"drawtext=fontfile={FONT_REGULAR}:text='{_t(subtitle, 'Silence, engineered.')}':"
            "fontcolor=0x9fb4c7:fontsize=28:x=(w-text_w)/2:y=h*0.73:"
            "alpha='min(1,max(0,(t-0.8)/0.7))',"
            "drawbox=x=(iw-160)/2:y=ih*0.79:w='min(160,t*120)':h=2:color=0x4cc9f0:t=fill"
        )

    if template_id == "kinetic_typography":
        return (
            "drawbox=x=0:y=0:w=iw:h=ih:color=0x0b0b0f@1:t=fill,"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(title, 'MAKE')}':fontcolor=0xf4f4f5:"
            "fontsize=190:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,0,2)',"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(subtitle, 'IT')}':fontcolor=0xf43f5e:"
            "fontsize=190:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,2,4)',"
            f"drawtext=fontfile={FONT_BOLD}:text='MOVE':fontcolor=0x22d3ee:"
            "fontsize=190:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,4,6)',"
            "drawbox=x=0:y=ih*0.72:w='iw*min(1,t/2)':h=8:color=0xf43f5e:t=fill,"
            f"drawtext=fontfile={FONT_MONO}:text='FACELESS STUDIO AI':fontcolor=0x6b7280:"
            "fontsize=20:x=64:y=h-64"
        )

    if template_id == "tech_launch":
        return (
            "drawgrid=w=64:h=64:t=1:c=0x22d3ee@0.10,"
            "drawbox=x=40:y=40:w=90:h=3:color=0x22d3ee:t=fill,"
            "drawbox=x=40:y=40:w=3:h=90:color=0x22d3ee:t=fill,"
            "drawbox=x=iw-130:y=ih-43:w=90:h=3:color=0x22d3ee:t=fill,"
            "drawbox=x=iw-43:y=ih-130:w=3:h=90:color=0x22d3ee:t=fill,"
            f"drawtext=fontfile={FONT_MONO}:text='{_t(subtitle, 'RELEASE 3.0')}':"
            "fontcolor=0x22d3ee:fontsize=22:x=64:y=150:alpha='min(1,t/0.5)',"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(title, 'NOVA ENGINE')}':"
            "fontcolor=0xe2e8f0:fontsize=86:x=64:y=h*0.40:alpha='min(1,t/0.6)',"
            f"drawtext=fontfile={FONT_REGULAR}:text='Built for realtime cinematic production':"
            "fontcolor=0x94a3b8:fontsize=26:x=66:y=h*0.56:alpha='min(1,max(0,(t-0.4)/0.6))',"
            "drawbox=x=64:y=ih*0.66:w='min(420,t*260)':h=2:color=0x22d3ee:t=fill"
        )

    if template_id == "infographic_explainer":
        return (
            "drawbox=x=0:y=0:w=iw:h=ih:color=0x070b12@1:t=fill,"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(title, 'THE NUMBERS')}':fontcolor=white:"
            "fontsize=46:x=60:y=h*0.10:alpha='min(1,t/0.6)',"
            f"drawtext=fontfile={FONT_BOLD}:text='{_t(subtitle, '78 pct')}':fontcolor=0x38bdf8:"
            "fontsize=140:x=60:y=h*0.18:alpha='min(1,t/0.8)',"
            f"drawtext=fontfile={FONT_REGULAR}:text='of production time is waiting':"
            "fontcolor=0x94a3b8:fontsize=24:x=64:y=h*0.32:alpha='min(1,max(0,(t-0.5)/0.6))',"
            "drawbox=x=60:y=ih*0.45:w=iw-120:h=26:color=0x111c2b:t=fill,"
            "drawbox=x=60:y=ih*0.45:w='(iw-120)*min(1,t*0.55)*0.78':h=26:color=0x38bdf8:t=fill,"
            "drawbox=x=60:y=ih*0.53:w=iw-120:h=26:color=0x111c2b:t=fill,"
            "drawbox=x=60:y=ih*0.53:w='(iw-120)*min(1,t*0.55)*0.46':h=26:color=0xfbbf24:t=fill,"
            "drawbox=x=60:y=ih*0.61:w=iw-120:h=26:color=0x111c2b:t=fill,"
            "drawbox=x=60:y=ih*0.61:w='(iw-120)*min(1,t*0.55)*0.27':h=26:color=0x64748b:t=fill,"
            "drawbox=x=60:y=ih*0.78:w=iw-120:h=1:color=0x1e293b:t=fill,"
            f"drawtext=fontfile={FONT_MONO}:text='SOURCE · FACELESS STUDIO AI · BENCHMARK':"
            "fontcolor=0x64748b:fontsize=16:x=60:y=h*0.81"
        )

    raise KeyError(f"Vorlage hat keine Filterkette: {template_id}")
