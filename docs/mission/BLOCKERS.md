# Blocker

## Extern / Provider

- **NVIDIA NIM 403** trotz importiertem Key. 840 RPM bleibt unverifiziert.
- **Kilo / OpenRouter / Nara: 402 Credits**, **UnoRouter: 403 Consent**,
  **Mistral: 429**. Ohne Kontingent/Consent keine Chat-Tests.
- **Google AI Pro / Flow**: keine verifizierte API-Schnittstelle; keine
  Umgehung von Login/CAPTCHA/Kontingenten.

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
  `recipe not listed in read_order: recipes\audio.md`. Deshalb keine
  generative Capsule-Produktion und kein PASS behauptet.
- In diesem Arbeitsbaum sind die Verzeichnisse eigenständige Klone auf den
  Pins; `git submodule status` zeigt `-`. Ein frischer Clone muss
  `git submodule update --init rea-video capsule-cinema` ausführen.

## Werkzeuge

- Kein Inno Setup/MSI; Setup ist ein 7-Zip-SFX-Self-Extractor.
- Kein Code-Signing-Zertifikat → unsignierte Builds.
- Screenshot-Tools erfassen keine nativen Edge-App-Fenster.

## Nicht blockiert

Alle lokalen Funktionen (Studio, Timeline, Effekte, Templates, REA, Gym,
Renders, Doku) laufen ohne diese Blocker weiter.
