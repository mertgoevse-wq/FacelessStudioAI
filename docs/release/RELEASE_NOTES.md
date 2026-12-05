# Release Notes — 2.8.0 „Signal“ (05.12.2026)

## Neu: echte Medien- und Audio-Timeline

- **Medienimport**: MP4/MOV/WebM, WAV/MP3/M4A, PNG/JPG werden als lokale
  Assets importiert, mit SHA256 und per `ffprobe` gemessener Dauer,
  Auflösung und Bildrate. Clips referenzieren Asset-IDs, keine Browserpfade.
- **Video- und Audiospuren**: Clips lassen sich setzen, verschieben,
  trimmen, teilen, löschen und mit Quelleinstieg (`source_in_frame`)
  versehen. Audio-Clips haben einen echten Gain in dB.
- **Visueller Dissolve**: Der Übergang blendet die letzten `T` Frames des
  Ausgangsclips mit den ersten `T` Frames des Folgeclips. Die Sequenz wird
  dabei um `T` Frames kürzer (Ripple); alle Spuren werden global
  mitverschoben. Nicht angrenzende oder doppelte Übergänge werden abgelehnt.
- **Ein Renderpfad für Vorschau und Export**: Der FFmpeg-Multitrack-Renderer
  erzeugt Video, Audio, Dissolves, Overlays und Stills. Der Program Monitor
  spielt genau diese gerenderte MP4; zusätzlich entsteht ein Poster-Frame.
- **Render Receipt**: Dauer, Übergänge, kollabierte Frames, Gains, SHA256,
  Plan-JSON und Poster werden als nachvollziehbare Evidenz angezeigt.

## Neu: professionelle Studio-Oberfläche

- Dichte NLE-Oberfläche mit Media Bin, Program Monitor, Timeline,
  Inspector und Receipt statt einer Landing-Page.
- Echte gemessene Projektmetadaten (Canvas, Rate, Revision, Dauer), keine
  erfundenen Kennzahlen.
- Timeline mit Lineal, Playhead, Clip-Auswahl, Trim-Griffen, Dissolve-Band,
  Spurverwaltung und Integrity-Hinweisen.
- Audio-Clips zeigen eine aus dem importierten Medium dekodierte Wellenform
  (Web-Audio-Peaks), keine dekorativen Fake-Balken.
- Runtime-Karte liest `available_count/count` korrekt; sichtbare Labels sind
  pluralisiert und die Inspector-Tabs haben ARIA-Verknüpfungen.
- Inspector für Quelleinstieg, Dauer, Gain, Sequence-Einstellungen und
  Übergänge; Receipt-Tab für den letzten Render.
- Ruhiges Amber-/Teal-System, systemnahe Typografie, keine externen Fonts.

## Windows-Release

- **Setup-Bootstrap** auf PyInstaller-Basis (kein 7-Zip-SFX mehr): startet
  den geprüften `install.cmd`, installiert pro Benutzer nach
  `%LOCALAPPDATA%\Programs\FacelessStudioAI`, legt eine Startmenü-Verknüpfung
  und einen echten HKCU-Uninstall-Eintrag an.
- **Echter Uninstaller**: entfernt Installationsordner, Verknüpfung,
  Registry-Eintrag und eigene Temp-Dateien; läuft aus einer Temp-Kopie, damit
  er seinen eigenen Ordner löschen kann.
- **Isolierter Zyklus**: Setup → Installation → Registry-/Shortcut-Prüfung →
  Uninstaller → vollständige Entfernung wurde mit umgeleitetem Installations-,
  Startmenü- und Test-Registry-Pfad ausgeführt (`scripts/verify_installer.py`).
- **ZIP ohne 7-Zip-Abhängigkeit**: Python `zipfile`, relative Archivpfade.
- **Zentrale Version**: `scripts/version.py` ist die einzige Quelle für
  Build, API, Manifest und VIDEO.md-Generator.
- **Medien-sicheres Staging**: Ein Checkout ohne `.git` kopiert nur Daten und
  Vorschaubilder; lokale MP4-/WAV-Platten und Caches bleiben draußen.
- **SBOM/Lizenzen**: 34 Laufzeitpakete, 65 Paket-Lizenzdateien, **66 Dateien**
  in `licenses/` im Clean-Archive-Build (65 Texte + README). Ein Quell-Build
  mit initialisierten Submodulen enthält zusätzlich die 2 Upstream-Lizenzen.
  Der Build erzeugt `SBOM.json` und `THIRD_PARTY_LICENSES.md` aus den
  installierten Distributionen; die alte statische Liste wurde durch einen
  Verweis auf diese Build-Artefakte ersetzt.

## Capsule Cinema

- **Windows-Pfadfehler behoben**: Ein lokaler Shim normalisiert nur die
  `read_order`-Pfade der Upstream-Consistency-Lint in-memory. Das gepinnte
  Upstream-Submodule bleibt unverändert; `art_motion` validiert jetzt mit
  0 Fehlern.
- **Capsule lokal generiert**: `artifacts/capsules/studio_render_receipt.capsule`
  wurde mit dem gepinnten Creator erzeugt und mit 0 Fehlern/0 Warnungen
  validiert. Das ist **keine** Provider-/Modellgenerierung.
- **Restliche Upstream-Befunde**: 12 von 18 mitgelieferten Capsules sind
  sauber, 5 haben nur Warnungen, 1 (`x_lai_animal_fable`) hat einen echten
  Capability-Fehler. Diese Pakete wurden nicht verändert.

## Behobene Fehler

- Video-Intrinsic-Breite drückte den Inspector aus dem Grid; der Monitor wird
  jetzt explizit auf die Canvas-Proportion dimensioniert.
- `[hidden]` wurde von `display:flex` überschrieben; Empty-Overlay und Poster
  haben jetzt explizite Hidden-Regeln.
- Dissolve- und Gain-Semantik lagen zuvor nur im UI; jetzt rendert FFmpeg
  beides nachweisbar.
- Audio-Clips wurden unabhängig von ihrer Timeline-Position bei 0 s gemischt;
  der Renderer verzögert sie jetzt per `adelay` auf ihren echten Startframe
  (mit eigenem Stille/Ton-Test).
- Das Setup kopierte `licenses/` und `SBOM.json` nicht in die Installation;
  der Installer übernimmt beide jetzt, und der isolierte Zyklus prüft sie.
- `-filter_complex_script` ist in FFmpeg 9 entfernt; der Renderer nutzt
  `-/filter_complex <datei>`.
- Setup-SFX wartete auf einen interaktiven 7-Zip-Dialog und führte
  `install.cmd` nie aus; ersetzt durch den PyInstaller-Bootstrap.
- Uninstaller löschte die laufende Batchdatei; jetzt detached Temp-Launcher.

## Grenzen

Siehe `KNOWN_LIMITATIONS.md`. Insbesondere: keine KI-Videogenerierung, keine
automatische REA-Rekonstruktion, kein Fine-Tuning, unsignierte Builds,
FFmpeg/FFprobe weiterhin extern im PATH.
