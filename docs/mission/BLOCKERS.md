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

- `rea-video`, `capsule-cinema`, `videomd`: nicht geklont/geprüft; Lizenz-
  und Modellabhängigkeiten offen. Keine Integration behauptet.

## Werkzeuge

- Kein Inno Setup/MSI; Setup ist ein 7-Zip-SFX-Self-Extractor.
- Kein Code-Signing-Zertifikat → unsignierte Builds.
- Screenshot-Tools erfassen keine nativen Edge-App-Fenster.

## Nicht blockiert

Alle lokalen Funktionen (Studio, Timeline, Effekte, Templates, REA, Gym,
Renders, Doku) laufen ohne diese Blocker weiter.
