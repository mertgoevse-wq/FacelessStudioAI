# Test Status — Faceless Studio AI

## Test-Übersicht
- **Python Unit & Integration Tests:** pytest-Testsuite umfasst Tests für Agenten, Runtime, Provider, State, Timeline und Quality Gates.
- **Remotion Render Tests:** Erfolgreicher Test-Render nach Remotion 4.x Spezifikation (`output/video.mp4`, 1080×1920, 30fps, 60.00s).
- **Playwright Capture Tests:** 7 TDD Tests in `tests/test_capture_github.py` — alle erfolgreich.
- **Provider Tests:** Unit-Tests für Store, Credentials (DPAPI), Router und Adapter erfolgreich bestanden (Offline).
- **Offene Tests:** Live-Inferenz-Tests mit echten API-Keys und End-to-End UI-Tests über Playwright gegen den laufenden FastAPI-Server.
