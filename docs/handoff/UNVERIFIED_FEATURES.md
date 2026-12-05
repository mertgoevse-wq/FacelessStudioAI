# Unverified Features — Faceless Studio AI

> **Historisch (Stand 04.12.2026):** Keine aktuelle Statusquelle. Live
> getestet sind Groq, LLM7, LiteRouter und Kilo Free; NVIDIA/OpenRouter/Nara/
> UnoRouter/Mistral sind blockiert. Das Release wird mit PyInstaller
> (Portable/ZIP/Setup) verpackt, nicht mit Tauri 2/MSIX. Maßgeblich:
> `docs/mission/CURRENT_STATE.json`, `docs/mission/BLOCKERS.md` und
> `docs/mission/OPEN_TASKS.md`.

## UNVERIFIED / PARTIAL
1. **Live-Inferenz mit echten Cloud-API-Keys (NVIDIA NIM, Groq, Gemini):** Adapter-Quellcode und Offline-Tests sind vorhanden, aber Live-Inferenztests mit echten Produktions-Keys wurden noch nicht flächendeckend durchgeführt.
2. **Erweiterte Audio-Generierung & SFX-Mischung:** Remotion-Audio-Integration ist konzipiert, aber vollständiges automatisches FFmpeg-Ducking und Sound-FX-Layering bedürfen realer Praxistests.
3. **Character Video Integration (Google Flow / Sascha Clips):** Manifest und Videoclips sind vorbereitet, vollständiger Live-Lip-Sync und Kamera-Integration sind unvollständig.
4. **Tauri 2 Windows Packaging (.msi / Setup.exe / Portable):** Desktop-Shell Skripte sind vorhanden, aber native MSIX/Tauri Release-Builds wurden noch nicht kompiliert oder signiert.
