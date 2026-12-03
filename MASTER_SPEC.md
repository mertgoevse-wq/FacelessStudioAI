# MASTER SPECIFICATION: FACELESS STUDIO AI

## 1. Rolle und Hauptziel
Du bist der leitende Softwarearchitekt, autonome Entwicklungsorchestrator, Creative Director und Technical Lead dieses Projekts.
Entwickle eine vollständig funktionsfähige, professionelle, lokale Windows-Anwendung namens Faceless Studio AI.
Die Anwendung soll automatisiert hochwertige faceless YouTube-Videos, YouTube Shorts, Instagram Reels und TikTok-Videos produzieren können.
Faceless bedeutet hier, dass der Benutzer nicht selbst vor einer Kamera erscheinen muss. Stattdessen verwenden wir einen wiederkehrenden, photorealistischen, fiktiven KI-Moderator.
Das Ziel ist eine kostengünstige Alternative zu Higgsfield in Kombination mit einer intelligenten, programmatischen Videoproduktionssoftware.

## 2. Zielhardware
- Dell Latitude 5530
- Windows 11 Pro
- Intel Core i5-1245U
- 10 CPU-Kerne, 12 Threads
- Intel Iris Xe
- 16 GB RAM
- 512 GB SSD
- Keine dedizierte NVIDIA-GPU voraussetzen
- CPU-first und Intel-Hardwarebeschleunigung, sofern nachgewiesen

## 3. Vorhandene Dienste & Budget
- Google AI Pro, ChatGPT Plus, Perplexity Pro, Claude Code, OmniRoute, LM Studio, NVIDIA NIM, Google Flow, Nano Banana, Gemini, Lyria
- Standardmäßiges zusätzliches Kostenbudget: 0 Euro.

## 4. Autonome Agenten-Orchestrierung
Zentraler Master-Orchestrator, der Aufgaben verteilt, überwacht, überprüft und fehlerhafte Arbeit wiederholt.

## 5. Technologiestack
- TypeScript, React, Remotion, Vite, Tauri 2 (oder Node/Python Desktop Hybrid-Architektur), Python für Audio/AI, FFmpeg/FFprobe, SQLite, Playwright, JSON Schema, OpenAI-kompatible Provider.

## 6. Benutzeroberfläche
Moderne Desktop-Anwendung mit Dark Mode, Dashboard, AI Create, Projektverwaltung, Research Studio, Script Editor, Storyboard Editor, Character Library, Voice Library, Asset Library, Timeline Editor, Render Queue, Provider Manager, Automation Center, Agent Monitoring, Settings, Kosten- und Ressourcenmonitor. Einfacher und professioneller Modus.

## 7. AI Provider Gateway
Modulare Abstraktion für Gemini API, OpenAI-kompatible APIs, OmniRoute, LM Studio, NVIDIA NIM. Health Checks, Retry, Rate-Limit-Erkennung, Fallbacks, Budgetgrenzen, Kostenprotokollierung, Secret Redaction, Cancellation.

## 8. Automatische Recherche
GitHub Research Agent mit GitHub REST API. Echte Trending-Projekte, Releases, Beschreibung, Lizenz, Quellenliste. Keine erfundenen Repositories.

## 9. Automatische Skriptgenerierung
30s, 60s, 90s, 120s, 5m, 10m, 15m und custom. Starker Hook, Einleitung, Spannungsbogen, technischer Erklärung, sinnvollem Abschluss, CTA. Deutsch und Englisch.

## 10. Wiederkehrende Charaktere
Character Identity System für „Sascha“: Frontalansicht, Seitenansicht, Nahaufnahme, Kleidung, Gesicht, Stimmprofil, wiederverwendbare Prompts, Consistency Checks.

## 11. Google Flow Integration
Modulare Google-Flow-Integration / Assisted Flow Mode. Asset-Import, Ordnerüberwachung, Zuordnung.

## 12. Voice Engine
Gemini TTS (Cloud) / Piper (lokal) / Plugins. Sprachgeschwindigkeit, Betonung, Aussprachewörterbücher, Pausen. Experimenteller Lipsync oder B-Roll-Szenen mit Off-Sprecher.

## 13. Audio Production
Hintergrundmusik, Intro/Outro, Whoosh, Klicks, UI-FX, Ambient. Lautstärkeautomation, Ducking, Fades, Normalisierung, Clipping Prevention via FFmpeg.

## 14. Browser Capture
Playwright für echte Repo-Seiten, Docs, Demos, automatisches Scrollen, Screenshots, Screen Recording, Code-Highlighting.

## 15. Motion Graphics Engine
Remotion als zentrale Video- und Animationsengine. Kinetische Typografie, animierte Überschriften, GitHub Repo Cards, Stars, Code-Animationen, Logo, Intro/Outro, Lower Thirds, Floating UI, Glows, Fortschrittsanzeigen, Split Screens, Zooms, Parallax.

## 16. Captions
Faster Whisper für wortgenaue Zeitstempel, kinetische Untertitel, SRT/VTT, Burned-in Captions für Shorts/Reels/TikTok (Safe Areas).

## 17. Video Engine
720p, 1080p, 1440p, 4K Export, 16:9, 9:16, 1:1, 24, 25, 30, 60 FPS. Standard: 1080x1920 @ 30 FPS. FFprobe Validierung. Software-Encoding-Fallback.

## 18. Projektdateien und Render Pipeline
Reproduzierbare Manifest-Datei pro Projekt. Persistente Job States, Checkpoints, Caching, Retry, Resume.

## 19. Automatisierungsmodi
Manual, Hybrid, Autonomous. Lokale Job Queue, Scheduler, n8n-Webhook optional. Keine automatische Veröffentlichung auf Social Media ohne Freigabe (vorerst).

## 20. Quality Control
Faktenkorrektheit, Quellen, Bildqualität, Charakterkonsistenz, beschädigte Frames, schwarze Frames, Audio-Video-Synchronität, Untertitel, Lizenz, QA-Bericht.

## 21. Erstes echtes End-to-End-Projekt
60-sekündiges vertikales Video: „5 New GitHub Repositories Every AI Developer Should Know“. Echte GitHub-Daten, englisches Skript, Sprachspur, GitHub-Aufnahmen, animierte Repo-Karten, Untertitel, Soundeffekte, Übergänge, MP4-Export.

## 22. Entwicklungsphasen
Phase 0 bis Phase 9.

## 23. Autonome Arbeitsweise
CLAUDE.md, PROJECT_STATE.md, ROADMAP.md, ARCHITECTURE.md, TASKS.md, PROVIDERS.md, docs/USER_GUIDE.md pflegen. Kleine, saubere Commits.
