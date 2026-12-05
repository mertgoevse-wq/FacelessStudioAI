# Next Checkpoint

## UI-QA und sichere Temp-Bereinigung · 05.12.2026

Die Studio-Oberfläche wurde mit dem getrackten Harness in einem isolierten
Server (`127.0.0.1:8137`, `.tmp/qa_data`) bei **1280×720, 1366×768 und
1920×1080** geprüft. Alle drei Viewports bestanden: kein horizontaler
Overflow, Drag (Startframe verschoben und persistiert), Trim (Dauer verkürzt
und persistiert), Split (4→5 Clips), Undo/Redo, Reload-Persistenz und ein
echter MP4-Drop. Bei 1280×720 zusätzlich Render, Download, Fullscreen-Ein-
und -Austritt, Simple- und Live-Workspace. Keine Console- oder Page-Errors.
[Ergebnis](ui-qa-2026-12-05.json) · [Visueller Bericht](UI_QA_2026-12-05.md)

Sichere Build-/Temp-Reste im Repository wurden entfernt, darunter
`.tmp/cinema-director-qa` (ca. 1,1 GB), QA-Fixtures, Pytest-Basetemp,
`__pycache__`, `.ruff_cache` und temporäre Provider-Hilfsdateien. `dist/`,
`artifacts/`, `data/` und `.venv` blieben erhalten. Freier Speicher:
**18 GB → 19 GB**. Ein bereits geöffnetes AURA-QA-Fenster hält noch ein
kleines Profil/DB (~17 MB); vor dem vollständigen Löschen schließen.

Verifikation: `pytest tests -q -p no:cacheprovider` → **298 passed,
7 deselected**; Ruff clean; `node --check` für Studio- und Draft-JS clean.
Keine bestätigten UI-Fehler, daher kein UI-Codeeingriff in diesem Lauf.

**Nächster konkreter Schritt:** Die Rollenmatrix und den parallelen
Draft-Modus nach dem Neustart des regulären Servers im Browser prüfen und
die noch offene Google-Flow-Handoff-Ansicht als Assisted-Modus anbinden.

**NVIDIA-Nachtest am 05.12.2026:** Neuer DPAPI-Schlüssel gespeichert. Katalog HTTP 200. Ultra, Lightning und Bolt antworteten jeweils HTTP 200 mit PONG. Die Antworten enthielten keine Kostenangabe. Das offizielle Fünf-Stunden-Kontingent meldete anschließend 0 %, das Wochenkontingent 84 %. [Nachweis](nvidia-nemotron-retest-2026-12-05.json)

## Übergabe an Freebuff · Provider und One-Prompt-Produktion

Der letzte stabile Source-Commit ist `56da75a` auf `master`.
Die Timeline speichert Undo und Redo mit Revisionsprüfung. Die
Playwright-Suite bestand bei 1280 × 720, 1366 × 768 und 1920 × 1080.
Browser-Emulation mit DPR 1,25 und 1,5 wurde zusätzlich geprüft.
[Visuelle Nachweise](VISUAL_QA.md)

- **OmniRoute:** Authentifizierter Import von 16.971 sichtbaren
  Katalogeinträgen aus dem laufenden Laptop-Gateway. Der Studio-Adapter
  benutzt die Alias-Ansicht und einen begrenzten Wiederholungsversuch
  bei HTTP 503. Text-, Bild-, Audio- und Video-Einträge sind katalogisiert.
  Für 0 EUR ist ein verifizierbarer Schutz der tatsächlich gewählten
  Upstream-Verbindung erforderlich, bevor Studio Inferenz darüber anbietet.
  [Nachweis](omniroute-live-2026-12-05.json)
- **NVIDIA:** DPAPI-Schlüssel liest den Katalog. Ultra, Lightning, Bolt
  und Bolt-Staging lieferten bei echten Textanfragen jeweils HTTP 403.
  Bei einem neu autorisierten NVIDIA-Key zuerst diese drei Modellfamilien
  erneut testen. Das lokale 40-RPM-Gate beibehalten.
  [Nachweis](nvidia-nemotron-live-2026-12-05.json)
- **Nächster unabhängiger Arbeitsblock:** Den Draft-Worker in einen
  Ablaufgraphen umbauen. Script, visuelle Ideen und Tonkonzept können
  aus demselben Brief parallel starten. Der Director führt die Ergebnisse
  anschließend zusammen. Pro Task geplante und tatsächlich verwendete
  Provider, Modell, Start, Ende und Ergebnis persistieren. Mit mindestens
  zwei nachweislich kostenlosen oder lokalen Routen testen, sofern
  verfügbar. Eine Überlappung im Worker und eine Überlappung tatsächlicher
  Provider-Aufrufe separat messen.
- **Danach:** Einen kurzen Klärungsschritt mit Stil- und Formatvorschlägen,
  Template-Auswahl und visuellen Referenzvorschauen vor die Produktion
  setzen. Verifizierte Medienjobs aus dem Shotplan an die echte Timeline
  hängen. Bild-, Audio- und Videofähigkeiten pro Route prüfen, bevor das
  Studio sie als verfügbar meldet.
- **Google und Referenzen:** Google Flow erfordert ein verifiziertes
  Mindestalter von 18 Jahren. Charakterreferenzen, Medienimport und
  REA-Analysen sind unabhängige Entwicklungswege.
  [Google Flow Help](https://support.google.com/flow/answer/16353333?hl=en)

Letzter für die Übergabe erfasster Stand des offiziellen
Kontingents: 11 % für fünf Stunden, 86 % für die Woche.
Reset-Zeitpunkte stehen in `CURRENT_STATE.json`.
Freier Speicher auf C: rund 18,7 GB. Der Build-Stand 2.8.0
und bestehende Medienartefakte blieben erhalten. Headless-QA-Prozesse
wurden beendet. Das separat geöffnete AURA-Fenster bleibt zur Ansicht
verfügbar.

## Cinema Director · Studio-Arbeitsbereiche · 05.12.2026

Ausgangscommit `acbd672` auf `master`. Der Workspace-Schalter verbindet
Simple, Professional und Live Cinema mit derselben SQLite-Sequenz. Simple
führt durch den lokalen Medienworkflow. Live Cinema liest gespeicherte
Projektaktionen und Renderereignisse und kann die Sequenz manuell
synchronisieren. Professional behält Timeline und Inspector. Die
Moduspräferenz verwendet ein lokales Cookie, damit sie auch zwischen
Launcher-Starts mit wechselnden Ports verfügbar bleibt.

**Codex App Server:** In `AI Accounts` prüft das Studio den lokalen
Codex App Server in einem temporären Profil. Die Windows-Runtime
hat den Handshake, den Kontostatus, das Start-Ereignis einer
schreibgeschützten Lesesitzung und deren Beenden nachgewiesen.
[Verbindungstest](cinema-director-codex-session.png)

**ChatGPT-Anmeldung:** Der offizielle lokale OAuth-Flow ist im
Provider Hub angebunden. Registrierung, verifizierte Identität,
Plan-Freigabe, Reconnect, verschlüsselte Speicherung, Erneuerung,
Modellliste und Abmeldung wurden als Vertragstests mit simulierten
OpenAI-Antworten ausgeführt. Die echte Browser-Oberfläche und die
Sperre bei fehlender Kontoautorisierung sind geprüft. Eine echte
ChatGPT-Freigabe und Konto-Inferenz stehen aus.
[Kontoseite](cinema-director-chatgpt.png)

**Produktionslauf:** Der Draft-Inspector hat Script, Shotplan und
redaktionelle Prüfung in drei echten anonymen Kilo-Free-Aufrufen erzeugt
und im Projekt gespeichert. Die AURA-Schnittfassung wurde aus vier
animierten Ausschnitten mit lokalem Stereo-Score in der Studio-Timeline
zusammengesetzt, nach Tonmessung korrigiert und vollständig abgespielt.
[Produktion und Reproduktion](AURA_ONE.md)

**Studio-Control:** Die Loopback-Registry liefert Projektzustand,
Events und Ausführungsbelege. Live Cinema nutzt den selben
Server-Sent-Event-Stream. Die Cursor-Fortsetzung wurde an einem
laufenden Studio geprüft. [Protokoll](STUDIO_CONTROL.md)

**Nächster konkreter Schritt:** einen ChatGPT-Plan-Token nach
Nutzerfreigabe an einen isolierten Codex-Kindprozess übergeben und eine
kurze autorisierte Textsitzung ausführen. Die vorhandenen projektgebundenen
Lesewerkzeuge als erlaubte dynamische Codex-Tools einbinden.
[App Server](https://learn.chatgpt.com/docs/app-server)
· [Sign in with ChatGPT](https://developers.openai.com/siwc/quickstart)
· [App Server mit ChatGPT-Plan](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)

**Quotenprotokoll:** Die offizielle Codex-Host-Abfrage meldete während des
Arbeitsblocks zuletzt 48 % für 300 Minuten und 92 % für 10.080 Minuten.
Reset-Zeitpunkte stehen in `CURRENT_STATE.json`. Vor dem nächsten
Arbeitsblock neu abfragen. Die kleinste relevante Reserve bestimmt den
Arbeitsmodus. Bei höchstens 8 % verbleibender Nutzung nur noch sichern
und übergeben. Ohne verlässliche Abfrage lautet der Status `UNKNOWN`.

**Tests:** In der Sandbox `TMP` und `TEMP` auf das vorhandene
Repository-Verzeichnis `.tmp` setzen und den Basistestordner dort
anlegen. `pytest tests -q --basetemp=.tmp/cinema-director-pytest`
prüft die Studio-Suite. Die ungezielte Test-Collection erfasst zusätzlich
einen Capsule-Cinema-Upstream-Test, der `cv2` benötigt.

**Offene Gates:** vollständiger Simple-Produktionsassistent, reale
ChatGPT-Freigabe, Codex-Produktion, paralleler Multi-Provider-Betrieb,
generative Bewegtbilder,
Human Takeover, native visuelle Windows-/DPI-Prüfung und Windows-Release.
Google Flow setzt ein verifiziertes Mindestalter von 18 Jahren voraus.
Der lokale Medienimport bleibt verfügbar.
[Google Flow Help](https://support.google.com/flow/answer/16353333?hl=en)

## Historischer Release-Checkpoint · 2.8.0 „Signal“

Stand: 05.12.2026. Finaler lokaler Stand; `dist/` ist nicht getrackt und
wird aus dem jeweiligen Commit neu gebaut. Maßgebliche Artefaktwerte stehen
in `dist/BUILD_MANIFEST.json`.

## Verifizierter Zustand

- Kanonischer Einstieg: `desktop_launcher.py`; `Start-Studio.ps1` ist ein
  dünner Wrapper. Kein zweiter Server-Startpfad.
- **193 Tests** grün (`pytest tests --ignore=tests/test_capture_github.py`),
  **41** fokussierte Studio-/Timeline-/Build-/Capsule-Tests grün, Ruff grün;
  im Clean-Archiv 188 passed/5 skipped.
- Echte Medien-Timeline: Import per `ffprobe`, Video-/Audioclips, Dissolve
  mit Ripple, Gain in dB, Source-In, Still-Images, Overlay-Spur.
- FFmpeg-9-Renderer mit `-/filter_complex <datei>`, Poster, Plan-JSON,
  SHA256; Program Monitor spielt den echten Render.
- Portable-Smoke: 3,6-s-Render, 12-Frame-Dissolve, Mittenpixel
  **126/0/128**, AAC-Tonspur, Poster, −6-dB-Gain.
- Isolierter Setup-Zyklus: Setup → Installation → Registry/Shortcut →
  Uninstaller → vollständige Entfernung, alle 16 Checks grün.
- Capsule-Shim: `art_motion` 0 Fehler; 12/18 Upstream-Capsules sauber,
  5 Warnungen, 1 echter Fehler; `studio_render_receipt.capsule` erzeugt und
  mit 0 Fehlern/0 Warnungen validiert.
- SBOM: 34 Laufzeitpakete, 65 Paket-Lizenzdateien, 66 Dateien in `licenses/`
  im Clean-Archive-Build (65 Texte + README).

## Offen / nächste Schritte (priorisiert)

1. **Separates Windows-Benutzerkonto** und interaktive Setup-Dialoge prüfen;
   der isolierte Pfad-Zyklus und der direkte Silent-Lauf sind belegt.
2. **Capsule-Provider-Lauf** mit autorisiertem Budget und vorhandenen
   Providern; die lokale Paketgenerierung ist belegt.
3. **Timeline v2**: Wipe/Speed-Ramp/Keyframes, Farbkorrektur, Audio-Ducking,
   Undo/Redo; erst mit echten Pixeltests.
4. **Frontend-Struktur**: `app.js`/CSS in Panels und ein getyptes API-Modell
   aufteilen; Multi-Viewport-Regression (1280/1366/1920).
5. **Echte Produktionsmedien** optional paketieren und den
   `available`-Pfad mit gelieferten MP4s testen; aktuell 0 verfügbar.
6. **Upstream-Capsule-Befunde** an das Upstream-Projekt melden, nicht lokal
   stillschweigend ändern.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt. Submodule sind lokal initialisiert;
ein frischer Checkout braucht
`git submodule update --init rea-video capsule-cinema` für die
Upstream-Tests.
