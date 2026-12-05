# Faceless Studio AI

Lokales Windows-Studio für Produktionsentwürfe, Medienimport, Schnitt
und FFmpeg-Export. Simple, Professional und Live Cinema verwenden
dieselbe SQLite-Sequenz. Der Draft-Inspector erzeugt aus einem Briefing
ein Script, einen Shotplan und eine redaktionelle Prüfung über
verfügbare kostenlose Textmodelle.

## Start

```powershell
git submodule update --init rea-video capsule-cinema
.\.venv\Scripts\python.exe desktop_launcher.py
```

Ein frischer Checkout benötigt die Pakete aus `requirements.txt`.
FFmpeg und FFprobe müssen im PATH liegen. Die KI-Verbindungen sind
im Studio über **AI Accounts** erreichbar.

## Repositorys und Projektquellen

| Projekt | Einsatz |
|---|---|
| [rea-video](https://github.com/JuneYaooo/rea-video) | Gepinnte Referenzanalyse und VIDEO.md |
| [Capsule Cinema](https://github.com/JuneYaooo/capsule-cinema) | Gepinnte Cinema-Capsules |
| [OmniRoute](https://github.com/cheaper-inference/OmniRoute) | Lokaler Gateway-Katalog |
| [OpenAI Codex](https://github.com/openai/codex) | Optionaler lokaler App Server |
| [FFmpeg](https://github.com/FFmpeg/FFmpeg) | Medienprüfung, Effekte und Export |
| [Remotion](https://github.com/remotion-dev/remotion) | Bestehende TypeScript-Videokompositionen |
| [Playwright Python](https://github.com/microsoft/playwright-python) | Studio-Interaktionstests |
| [VIDEO.md-Paket](https://pypi.org/project/videomd/) | Validierung von Referenzanalysen |

[Provider-Setup](docs/release/PROVIDER_SETUP.md) ·
[Studio Control](docs/mission/STUDIO_CONTROL.md) ·
[AURA-Produktion](docs/mission/AURA_ONE.md) ·
[Aktueller Entwicklungsstand](docs/mission/NEXT_CHECKPOINT.md)
