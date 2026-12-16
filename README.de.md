# Faceless Studio AI

Lokales Windows-Studio für Produktionsentwürfe, Medienimport, Schnitt und FFmpeg-Export. Simple, Professional und Live Cinema verwenden dieselbe SQLite-Sequenz. Der Draft-Inspector erzeugt aus einem Briefing ein Script, einen Shotplan und eine redaktionelle Prüfung.

## Schnellstart

```powershell
git clone https://github.com/your-username/FacelessStudioAI.git
cd FacelessStudioAI
git submodule update --init rea-video capsule-cinema
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python desktop_launcher.py
```

Ein frischer Checkout benötigt die Pakete aus `requirements.txt`. FFmpeg und FFprobe müssen im `PATH` liegen. KI-Verbindungen und API-Schlüssel sind im Studio über **AI Accounts** erreichbar.

## Kernfunktionen

- **Live Cinema Crew**: Über **Live Cinema → Crew → Produce video** auf einer leeren Sequenz starten. Das Studio teilt das Briefing auf fünf Rollen auf und erstellt Shotplan, lokale Illustrationen, Kamerabewegungen und eine optionale lokale Sprecherstimme als MP4-Export.
- **Lokale Sprecherstimme**: Nutzt installierte neurale Piper-Stimmen oder fällt auf Windows SAPI zurück. Takes werden automatisch auf ca. −16 LUFS normalisiert (Highpass, De-Esser, Kompressor).
- **ComfyUI-Integration**: Verbindet sich mit einem lokalen ComfyUI-Server (`127.0.0.1:8188`) für lokale Illustrationen und Kamera-Vorschauen.
- **Google Flow**: Überträgt Prompts in die Google Flow-Oberfläche; fertig generierte Clips können direkt in die Timeline importiert werden.
- **REA-Videoanalyse**: Import und Analyse von Videos direkt im Studio.

## Sprecher-Setup (Optional)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-voice.txt
$env:PYTHONPATH = "scripts"
.\.venv\Scripts\python.exe -m studio.voice_setup --list
.\.venv\Scripts\python.exe -m studio.voice_setup de_DE-thorsten-medium
```

## Dokumentation

Technische Details und Architekturübersichten finden sich im Ordner `docs/`, insbesondere [Studio Control](docs/mission/STUDIO_CONTROL.md).

## Lizenz

Siehe Repository-Einstellungen und Submodules.
