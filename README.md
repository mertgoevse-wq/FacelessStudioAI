# Faceless Studio AI

Local Windows studio for production drafts, media import, editing, and FFmpeg export. Simple, Professional, and Live Cinema share a unified SQLite sequence. The Draft Inspector automatically generates scripts, shot plans, and editorial reviews from a briefing.

## Quick Start

```powershell
git clone https://github.com/your-username/FacelessStudioAI.git
cd FacelessStudioAI
git submodule update --init rea-video capsule-cinema
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python desktop_launcher.py
```

A fresh installation requires the dependencies specified in `requirements.txt`. FFmpeg and FFprobe must be available in your system `PATH`. AI accounts and provider API keys can be configured directly inside the Studio interface under **AI Accounts**.

## Key Features

- **Live Cinema Crew**: Open **Live Cinema → Crew → Produce video** on an empty sequence. The studio breaks down your briefing into five specialized roles, generating a complete shot plan, local illustrations, camera movements, and local speech synthesis into a polished MP4 export.
- **Local Voice Synthesis**: Automatically uses installed neural Piper voices or falls back to Windows SAPI. Audio takes are normalized to approximately −16 LUFS (highpass, de-esser, compressor).
- **ComfyUI Integration**: Connects to a local ComfyUI instance (`127.0.0.1:8188`) to generate local illustrations and camera motion previews.
- **Google Flow Integration**: Copies prompts to the Google Flow interface, allowing generated clips to be imported directly into the timeline.
- **REA Video Analysis**: Import, inspect, and analyze videos alongside reference material.

## Voice Setup (Optional)

To install local Piper voices and text-to-speech tooling:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-voice.txt
$env:PYTHONPATH = "scripts"
.\.venv\Scripts\python.exe -m studio.voice_setup --list
.\.venv\Scripts\python.exe -m studio.voice_setup de_DE-thorsten-medium
```

## Documentation

For further technical details and architectural guides, see the `docs/` folder, notably [Studio Control](docs/mission/STUDIO_CONTROL.md).

## License

See repository settings and submodules for license details.
