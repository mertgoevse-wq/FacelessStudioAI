# Effects Studio

## Inhalt

21 Effekte in `scripts/effects/library.py`, jeder mit echter FFmpeg-
Filterkette, Parametern und lokal gerendertem Vorher/Nachher-Video:

Cinematic (Grain, Bloom, Halation, Chromatic Aberration, Vignette, Letterbox,
Teal/Orange, Film-Emulation u. a.), Kamera (Push In, Pull Out, Pan, Orbit,
Handheld, Shake, Rack Focus), Übergänge (Dissolve, Fade, Whip Pan, Zoom,
Film Burn) sowie Motion Graphics (Lower Third, Kinetic Title).

„Kamera“-Effekte sind **2D-Simulationen** (Zoom/Pan über `zoompan` bzw.
Perspektivtransformationen), keine echten 3D-Kamerafahrten.

## Rendern

```bash
PYTHONPATH=scripts .venv/Scripts/python.exe -m effects.renderer
```

Erzeugt `artifacts/effects/previews/*.mp4|png`, `effects.json` und die
Quell-Platte `source_plate.mp4`.

## Galerie

`/effects/` — Kategorien, Hover-Preview, Vorher/Nachher-Umschalter,
Dialog mit Filterkette und Parametern.

## Bekannte Korrektur

Der initiale Bloom/Halation-Blend arbeitete in YUV und erzeugte einen
violettlichen Wash. Die Kette nutzt jetzt `format=gbrp` vor dem
Screen-Blend und `format=yuv420p` danach; die Vorschauen wurden neu gerendert
und visuell geprüft.
