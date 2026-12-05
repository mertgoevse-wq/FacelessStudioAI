# Blocker

## Extern / Provider

- **NVIDIA NIM 403** trotz importiertem Key. 840 RPM bleibt unverifiziert.
- **OpenRouter / Nara: 402 Credits**, **UnoRouter: 403 Consent**,
  **Mistral: 429**. Ohne Kontingent/Consent keine Chat-Tests.
- **Kilo Free ist kein Blocker:** anonyme Studio-API liefert PONG, SSE und JSON;
  bezahlte Kilo-Modelle sind lokal gesperrt. Der frühere 402-Befund bezog sich
  auf bezahlte Modelle (offiziell „Insufficient balance“), nicht auf
  `kilo-auto/free`.
- **Google AI Pro / Flow**: keine verifizierte API-Schnittstelle; keine
  Umgehung von Login/CAPTCHA/Kontingenten.
- **Capsule-Provider-Generierung**: Der lokale Creator läuft, aber es gibt
  keinen autorisierten Modell-/Provider-Lauf. Nur Paketgenerierung ist belegt.

## Lokale Modelle

- Ollama ohne Modelle, LM Studio nur TTS. Lokale LLM-Benchmarks unmöglich,
  solange keine Gewichte installiert sind (keine unnötigen Downloads).

## Hardware

- Intel Iris Xe, 16 GB: kein praktikables LoRA/QLoRA-Training; 4K-Render
  zeitlich nicht verifiziert.

## Upstream

- `rea-video` (`601e82b…`), `capsule-cinema` (`5cae00e…`) und
  `videomd==1.2.0` sind gepinnt und Apache-2.0-geprüft; Adapter und
  VIDEO.md-Validierung vorhanden.
- Der Capsule-Upstream-Validator scheitert auf Windows reproduzierbar an
  `recipe not listed in read_order: recipes\audio.md`. Ein Studio-Shim
  normalisiert nur in-memory die Pfadtrenner; Upstream bleibt unverändert.
  `art_motion` validiert damit 0 Fehler, `studio_render_receipt.capsule`
  0 Fehler/0 Warnungen.
- Von 18 Upstream-Capsules: 12 sauber, 5 nur Warnungen, 1 echter Fehler
  (`x_lai_animal_fable`). Keine Upstream-Mutation.
- In diesem Arbeitsbaum sind die Verzeichnisse eigenständige Klone auf den
  Pins; `git submodule status` zeigt `-`. Ein frischer Clone muss
  `git submodule update --init rea-video capsule-cinema` ausführen.

## Installation / Signierung

- Setup ist ein **PyInstaller-Bootstrap** mit per-user Installation, kein
  MSI/Inno und kein 7-Zip-SFX. Der isolierte Skript-Zyklus besteht 16/16
  Checks; direkter `--silent`-Lauf ohne Elevation installiert und
  deinstalliert.
- **Nicht getestet**: ein separater Windows-Benutzeraccount und die
  interaktive Doppelklick-Installation mit echten Dialogen. Der Test läuft
  im aktuellen Profil mit umgeleiteten Install-/Startmenü-/HKCU-Pfaden.
- Kein Code-Signing-Zertifikat → unsignierte Builds. Windows SmartScreen
  kann warnen.

## Werkzeuge

- Screenshot-Tools erfassen keine nativen Edge-App-Fenster; die
  Studio-Prüfung nutzt den lokalen Browser-Tab und Playwright.
- FFmpeg/FFprobe sind nicht gebündelt und müssen im `PATH` liegen.

## Nicht blockiert

Alle lokalen Funktionen (Studio-Timeline, Effekte, Templates, REA, Gym,
Renders, Doku) laufen ohne diese Blocker weiter. Die Timeline rendert
importierte Medien inklusive Audio, Gain und Dissolve ohne Provider.
