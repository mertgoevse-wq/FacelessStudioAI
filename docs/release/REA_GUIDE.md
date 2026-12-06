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

## Referenz-Workspace im Studio

Im Quellcheckout den gepinnten [rea-video](https://github.com/JuneYaooo/rea-video)
Checkout und die optionalen Python-Abhängigkeiten installieren. FFmpeg und
FFprobe müssen im PATH liegen.

```powershell
git submodule update --init rea-video
.\.venv\Scripts\python.exe -m pip install -r requirements-rea.txt
.\.venv\Scripts\python.exe desktop_launcher.py
```

In **REA** ein Video aus der Studiomediathek auswählen oder direkt importieren
und **Offline analysieren** betätigen. Der gepinnte Upstream-Prozess erzeugt
eine anklickbare Schnittfolge, Keyframes, einen Kontaktbogen und einen Bericht.
Ein zweites Video aus der Mediathek lässt sich daneben abspielen. Die
Schnitterkennung und Audiomessung laufen lokal, die Einordnung der Machart und
der Kameramerkmale beruht auf Heuristiken. Das ZIP enthält die VIDEO.md,
Analysedaten mit relativem Quelldateinamen und die zugehörigen Medien.
Mit eigenen Änderungswünschen lässt sich das Schnittprofil in den
Draft-Inspector für einen neuen Film übernehmen.

## Upstream und VIDEO.md

Die Buttons im Panel nutzen echte Endpunkte:

- `POST /api/rea/<id>/video-md/export` erzeugt aus `analysis.json` ein
  VIDEO.md-v1-Paket und validiert es sofort mit `videomd==1.2.0`.
- `GET /api/rea/<id>/video-md/validation` liest das Ergebnis mit demselben
  Upstream-Reader.
- `GET /api/upstream/status` zeigt Pin, Commit, Lizenz und Capsule-Discovery.

`rea-video` und [capsule-cinema](https://github.com/JuneYaooo/capsule-cinema)
liegen als gepinnte Submodule vor. Die älteren Beispielanalysen unter
`/rea/` verwenden die oben beschriebene FFmpeg-Pipeline. Die Analyse von
importierten Videos nutzt den gepinnten Upstream-Prozess und läuft asynchron
über `POST /api/rea/references/{asset_id}`. Die Oberfläche fragt den Status
ab und lädt die gespeicherten Ergebnisse bei einem erneuten Besuch.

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
- VLM, OCR, Transkription und Stems sind im Offline-Profil deaktiviert.
- Die Übernahme befüllt einen Studio-Entwurf. Generierung und Export einer
  Rekonstruktion aus dem Referenzpaket sind eigenständige Schritte.
- Die Upstream-Analyse benötigt aktuell den Quellcheckout. Der gepackte
  Windows-Build enthält den Analyseprozess noch nicht.
