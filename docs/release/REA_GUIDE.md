# REA / Referenzanalyse

## Was implementiert ist

`scripts/rea/analyze.py` analysiert ein Referenzvideo mit echten FFmpeg-
Messungen:

- Metadaten (Dauer, Auflösung, fps, Codecs, Bitrate)
- Shot-Erkennung über Frame-Differenzen (`scene`-Score)
- Keyframes pro Shot und Kontaktbogen
- Farbmittelwerte (Y/U/V, Sättigung) über `signalstats`
- Bewegungsenergie über Frame-Differenzen (`tblend=difference`)
- Loudness über `ebur128`
- Style DNA, Unsicherheiten, VIDEO.md, Reconstruction Blueprint

Die Produktionsmethode wird **heuristisch** geschätzt und ausdrücklich als
Interpretation mit Konfidenz markiert — kein trainierter Klassifikator.

## Ausführen

```bash
PYTHONPATH=scripts .venv/Scripts/python.exe -m rea.analyze artifacts/productions/what_if_slow_earth.mp4
```

Ausgabe:

```
artifacts/rea/<video_id>/analysis.json
artifacts/rea/<video_id>/VIDEO.md
artifacts/rea/<video_id>/keyframes/shot_XX.jpg
artifacts/rea/<video_id>/contact_sheet.jpg
artifacts/rea/analysis.json   (Index)
```

## UI

`/rea/` zeigt Video, Shot-Timeline (Klick springt zum Shot), Keyframes,
gemessene KPIs, Interpretation und die vollständige VIDEO.md.

## Grenzen

- Weiche Überblendungen werden nicht immer als Schnitt erkannt.
- Es gibt keine semantische Szenenklassifikation, keine Objekt-, Gesichts-,
  Kamera- oder Speech-Analyse und keine automatische Rekonstruktions-
  generierung. Der Blueprint ist eine strukturelle Anleitung.
- Upstream `rea-video` / `capsule-cinema` wurden **nicht** als Code
  integriert; es existiert keine verifizierte Lizenz-/API-Prüfung in diesem
  Lauf. Die hier beschriebene Pipeline ist eine eigenständige Implementierung.
