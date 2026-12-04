# Test Report — 2.7.0

Datum: 04.12.2026
Umgebung: Windows 11 Pro, Python 3.14.7, FFmpeg 9.0.2, Edge (WebView2).

## Automatisierte Tests

| Suite | Ergebnis |
|---|---|
| `pytest tests --ignore=tests/test_capture_github.py` | **161 passed**, 44,94 s |
| `tests/test_capture_github.py` | getrennter Langlauf (siehe unten) |
| `ruff check scripts tests` | **All checks passed** |
| Gym `verified` | 12/12 |
| Gym `direct` | 10/12 |
| Champion-Zyklus | Challenger angenommen (v1) |

Die Capture-Suite rendert GitHub-Captures und läuft mehrere Minuten; sie
wurde separat gestartet. Ergebnis wird hier nur eingetragen, wenn der Lauf
abgeschlossen ist — kein Vorab-Ergebnis.

## Reale Funktionsprüfungen

- **Studio-UI**: Projekt angelegt, 2 Clips per UI eingefügt, Übergang gesetzt,
  Inspector gespeichert (Rename + Move), Überlappungsvalidierung ausgelöst
  und wieder korrigiert, Timeline gerendert (8,0 s, 2 Clips), Video im
  Browser abgespielt (`readyState 4`).
- **Studio-API**: identische Operationen zusätzlich per HTTP geprüft.
- **Paketierte EXE**: aus `%TEMP%\fs_release_test` gestartet; Health OK,
  Studio-HTML, Templates (6), Effects (21), REA (1 Index-Eintrag),
  Produktions-MP4 (2.505.396 Bytes), Projekt + Clip + 3,0-s-Render erzeugt
  und herunterladbar; Fenster geschlossen, Port danach geschlossen,
  Launcher-Log „Studio-Fenster geschlossen“.
- **Installer**: SFX-Archiv per 7-Zip gelistet — enthält
  `FacelessStudioAI.exe` (64.931.637 Bytes), `install.cmd`, `config.txt`
  und Release-Dokumente. Der interaktive Setup-Dialog wurde **nicht**
  ausgeführt (keine synthetische Eingabe in native Dialoge); damit ist die
  Installation selbst nicht end-to-end getestet.

## Einschränkungen des Testumfangs

- Keine echten Provider-Chat-Tests für die 402/403/429-Provider.
- Keine lokalen LLM-Benchmarks (keine Modelle installiert).
- Keine 4K-, Remotion-, Blender- oder KI-Videotests, weil nicht implementiert.
- Die native Edge-App-Fensteroberfläche wurde nicht per Screenshot erfasst;
  geprüft wurden Server, HTTP-Endpunkte, DOM im Browser und Prozesszustand.

## Nachtrag 20:15 lokal (19:15 UTC) — finaler Rebuild

- `py_compile scripts/build_windows.py`, Ruff und Regressionstests: OK.
- Paketierte EXE aus `%TEMP%s_release_test2` mit frischem `FACELESS_DATA_DIR`:
  Health, 2 Produktionen mit URL, 2 Clips, Dissolve, Render 8,0 s, Markerframe
  geprüft, Port nach Schließen zu.
- `tests/test_capture_github.py` (7 Tests, echte Playwright-GitHub-Captures):
  Der Lauf bleibt nach mehreren Minuten ohne Abschluss; er wird **nicht** als
  bestanden gezählt. Die Suite ist nicht Teil der 161er-Baseline.
