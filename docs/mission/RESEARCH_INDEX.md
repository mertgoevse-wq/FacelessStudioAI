# Research Index

## In diesem Lauf tatsächlich geprüft

- Lokale `cc-Launcher` und `ccgateway`-Konfiguration: 9 Provider, Base-URLs,
  Protokolle; Keys nur prozessintern gelesen.
- Lokale Inferenz: Ollama installiert (keine Modelle), LM Studio mit
  `phonon-40m` (TTS), keine GGUF-Modelle gefunden.
- FFmpeg 9.0.2 full build (GPLv3), Filter `gradients`, `drawtext`, `drawbox`,
  `blend`, `signalstats`, `tblend`, `ebur128`, `xstack`.
- Eigene Upstream-Dokumentation der oben genannten Repositories wurde in
  diesem Lauf **nicht** geklont oder auditiert.

## Bewertete Optionen (nicht integriert)

| Komponente | Bewertung | Grund |
|---|---|---|
| rea-video (JuneYaooo) | Kandidat | Lizenz/API/Modellabhängigkeiten ungeprüft |
| capsule-cinema | Kandidat | dito; Remake-Funktionen nicht verifiziert |
| videomd | Kandidat | Schema-Validierung fehlt |
| Remotion | Kandidat | Node/React-Toolchain, kein Build in diesem Lauf |
| Motion Canvas | Kandidat | dito |
| Manim | Kandidat | Python + LaTeX, keine Integration |
| Blender | Kandidat | 3D-Render, nicht installiert/verifiziert |
| ComfyUI / Diffusers | Kandidat | keine Modellgewichte, keine GPU-Tauglichkeit geprüft |
| Wan / LTX / HunyuanVideo | Kandidat | Hardware- und Lizenzprüfung offen |
| Piper (piper-tts) | integriert | lokale neurale deutsche Stimme, CPU, kein Netz zur Synthese; Modelle separat |
| Kokoro / WhisperX | Kandidat | nicht installiert; Kokoro ist englischsprachig, WhisperX ungeprüft |
| Playwright / pywinauto / UI-TARS | Kandidat | kein Computer-Use-Layer gebaut |
| OpenTimelineIO / MLT | Kandidat | eigenes JSON-Timeline-Modell ausreichend |

## Entscheidung

Für diesen Lauf: keine schweren FrameWorks integrieren, sondern die
bestehende FFmpeg-/FastAPI-/SQLite-Basis real fertigstellen. Jede nicht
integrierte Komponente ist in `KNOWN_LIMITATIONS.md` aufgeführt.
