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

Für einen ersten Film **Live Cinema → Crew → Produce video** auf einer
leeren Sequenz öffnen. Studio teilt das Briefing auf fünf Rollen auf und
setzt Shotplan, lokale Illustrationen, Kamerabewegung und auf Wunsch
Windows-SAPI-Sprache zu einem MP4 zusammen. Die ChatGPT-Option nutzt für
die Writer-Rolle einmalig das Kontingent des verknüpften Plans.
Mit **Treat input as narration script** verwendet die automatische Produktion
den eingegebenen Text als lokalen Sprechertext; die Crew plant Bild und Ton dazu.
Regieanweisungen und Zeitmarken können bei der Sprachaufbereitung entfallen.
Passt der Sprechertext nicht in die Bilddauer, stoppt der Export und die Timeline
bleibt zur Korrektur erhalten.

**Google Flow shots** kopiert Prompts aus dem Shotplan und öffnet die
Google-Flow-Oberfläche. Dort Modell, Format und Guthaben prüfen, den
fertigen Clip herunterladen und über **Import generated clip** als Quelle
für die Timeline übernehmen. [Google Flow](https://flow.google.com/)

Unter **Live Cinema → Crew** kannst du mit einem Briefing oder einer
Prompt-Vorlage starten. Die Oberfläche zeigt laufende Rollen und ihre
gespeicherten Ergebnisse. **Build storyboard** legt aus dem Shotplan
editierbare Karten in eine leere Timeline. **Render** exportiert ein MP4.
Im Clip-Inspector tauscht **Replace picture** die Karte gegen ein importiertes
Bild oder Video aus und behält die Schnittlänge.
Über **REA** lässt sich der Export neben einer Referenz abspielen.

Mit **Offline illustrations** und **Offline motion preview** erzeugt Studio
aus einem Shotplan lokal stilisierte Bilder oder kurze stumme Clips. Die
Clips kommen als einzelne Medien in die Timeline und lassen sich wie
importierte Quellen austauschen.

**Lokales ComfyUI-Bild:** Ein separat gestartetes ComfyUI auf `127.0.0.1:8188`
mit einem kompatiblen Stable-Diffusion-Checkpoint kann im Crew-Bereich über
**Find models** und **Generate image from brief** ein 512×512-Bild erzeugen.
Studio importiert das Bild in die Mediathek; es kann zur Timeline hinzugefügt
werden. Dieser Pfad erzeugt noch kein KI-Video und ist nicht Teil des
automatischen Crew-Exports. Auf schwacher Hardware kann er lange dauern.

Für die lokale Videoanalyse mit rea-video zusätzlich
`.\.venv\Scripts\python.exe -m pip install -r requirements-rea.txt` ausführen.
Unter **REA** im Studio lässt sich ein Video importieren, untersuchen und als
geprüftes VIDEO.md-Paket exportieren. Aus der Schnittfolge und eigenen
Änderungswünschen lässt sich ein neuer Produktionsentwurf vorbereiten.
[REA-Anleitung](docs/release/REA_GUIDE.md)

## Repositorys und Projektquellen

| Projekt | Einsatz |
|---|---|
| [rea-video](https://github.com/JuneYaooo/rea-video) | Gepinnte Referenzanalyse und VIDEO.md |
| [Capsule Cinema](https://github.com/JuneYaooo/capsule-cinema) | Gepinnte Cinema-Capsules |
| [OmniRoute](https://github.com/cheaper-inference/OmniRoute) | Lokaler Gateway-Katalog |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | Optionaler lokaler Bildgenerator |
| [OpenAI Codex](https://github.com/openai/codex) | Optionaler lokaler App Server |
| [FFmpeg](https://github.com/FFmpeg/FFmpeg) | Medienprüfung, Effekte und Export |
| [Remotion](https://github.com/remotion-dev/remotion) | Bestehende TypeScript-Videokompositionen |
| [Playwright Python](https://github.com/microsoft/playwright-python) | Studio-Interaktionstests |
| [VIDEO.md-Paket](https://pypi.org/project/videomd/) | Validierung von Referenzanalysen |
| [Awesome AI Video Prompts](https://github.com/watreesir/awesome-ai-video-prompts) | Inspiration für die Film- und Produktvorlagen |

[Provider-Setup](docs/release/PROVIDER_SETUP.md) ·
[Studio Control](docs/mission/STUDIO_CONTROL.md) ·
[AURA-Produktion](docs/mission/AURA_ONE.md) ·
[Aktueller Entwicklungsstand](docs/mission/NEXT_CHECKPOINT.md)
