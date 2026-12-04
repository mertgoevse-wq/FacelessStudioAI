# Next Checkpoint

## So fortsetzen

1. `git log --oneline -5` und `git status` prüfen (Working Tree).
2. `PYTHONPATH=scripts .venv/Scripts/python.exe -m pytest tests -q` —
   Erwartung: 165 grün. Netzwerk-Captures sind per `pytest.ini` opt-in:
   `pytest -o addopts="" -m network tests/test_capture_github.py` (dauert
   mehrere Minuten und kann ohne Abschluss bleiben).
3. Studio starten:
   `PYTHONPATH=scripts .venv/Scripts/python.exe -m providers.entry`
   → `http://127.0.0.1:8080/studio/`.
4. Release-Artefakte: `dist/` + `dist/BUILD_MANIFEST.json` prüfen.
5. Offene Aufgaben in `OPEN_TASKS.md` abarbeiten, beginnend mit
   Upstream-REA-Lizenzprüfung und Computer-Use.

## Bekannter Zustand der Datenbanken

- `data/studio_state.db` enthält Testprojekte aus dieser Session
  (u. a. „HTTP Smoke“ mit 2 Clips und einem Render).
- `data/studio.db` enthält die 9 importierten Provider (DPAPI-geschützt).
- `training/models/champion.json` = v1 `verified`.

## Letzte bekannte Fehler

Keine offenen Renderfehler. Der Timeline-Render ist stumm und dient der
Strukturprüfung, nicht der Endausgabe.
