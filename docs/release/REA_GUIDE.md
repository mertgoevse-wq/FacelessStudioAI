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
artifacts/rea/<video_id>/VIDEO.md          (native Ansicht)
artifacts/rea/<video_id>/videomd/          (nach Export: valides VIDEO.md-v1-Paket)
artifacts/rea/<video_id>/keyframes/shot_XX.jpg
artifacts/rea/<video_id>/contact_sheet.jpg
artifacts/rea/analysis.json   (Index)
```

## UI

`/rea/` zeigt Video, Shot-Timeline (Klick springt zum Shot), Keyframes,
gemessene KPIs, Interpretation und die vollständige VIDEO.md.

## Upstream und VIDEO.md

Die Buttons im Panel nutzen echte Endpunkte:

- `POST /api/rea/<id>/video-md/export` erzeugt aus `analysis.json` ein
  VIDEO.md-v1-Paket und validiert es sofort mit `videomd==1.2.0`.
- `GET /api/rea/<id>/video-md/validation` liest das Ergebnis mit demselben
  Upstream-Reader.
- `GET /api/upstream/status` zeigt Pin, Commit, Lizenz und Capsule-Discovery.

`rea-video` und `capsule-cinema` liegen als gepinnte Submodule vor
(`git submodule update --init`). Die Analyse bleibt die native Messpipeline.

### Capsule-Stand

- Der reproduzierbare Windows-Fehler im Upstream-Consistency-Lint
  (`recipe not listed in read_order: recipes\audio.md`) wird durch einen
  **Studio-Shim** nur in-memory normalisiert; der Upstream-Code bleibt
  unverändert.
- `art_motion` validiert mit dem Shim **0 Fehler**.
- Die lokale Capsule `artifacts/capsules/studio_render_receipt.capsule`
  wurde mit dem gepinnten Creator erzeugt und mit **0 Fehlern/0 Warnungen**
  validiert.
- **Keine Provider-/Modell-Generierung** wurde ausgeführt. Eine echte
  providergestützte Capsule-Produktion bleibt offen.
- Von den 18 mitgelieferten Upstream-Capsules sind 12 sauber, 5 nur
  Warnungen und 1 (`x_lai_animal_fable`) hat einen echten
  Capability-Fehler. Es wurde kein Upstream-Paket verändert.

## Grenzen

- Weiche Überblendungen werden nicht immer als Schnitt erkannt.
- Es gibt keine semantische Szenenklassifikation, keine Objekt-, Gesichts-,
  Kamera- oder Speech-Analyse und keine automatische Rekonstruktions-
  generierung. Der Blueprint ist eine strukturelle Anleitung.
