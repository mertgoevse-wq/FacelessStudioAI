# Test Evidence

Alle Befehle mit `PYTHONPATH=scripts` bzw. `PYTHONPATH=.` und
`PYTHONIOENCODING=utf-8`.

## In dieser Session tatsächlich gelaufen

| Lauf | Ergebnis | Zeit |
|---|---|---|
| Baseline vor Session | 85 passed | 56,75 s |
| `tests/providers` + `tests/timeline` + `tests/studio` | 104 passed | 6,22 s |
| `tests/timeline` + `tests/studio` | 19 passed | 2,05 s |
| `tests/test_gym.py` + `tests/timeline` | 18 passed | 5,93 s |
| `tests/test_rea_shot_analysis.py` | 6 passed | 0,25 s |
| Volle Suite ohne Capture | **165 passed** | 80,12 s |
| Ruff | All checks passed | — |
| Regressionstests Audit 2 | Produktions-URL, REA-Merge, Uninstaller, Marker | 4 neu, grün |
| `sha256sum -c dist/SHA256SUMS.txt` | 3× OK | — |
| `tests/test_effects.py` (Vorgänger) | 9 passed | — |
| Gym `verified` | 12/12 Aufgaben | — |
| Gym `direct` | 10/12 Aufgaben | — |
| Champion-Zyklus | Challenger angenommen, v1 | — |

## Reale Render-/Runtime-Nachweise

- Timeline-Render über die UI: `render_12872a6acf.mp4`, 8,0 s, 2 Clips,
  im Browser `readyState 4`, abgespielt.
- Timeline-API: Projekt anlegen, 2 Clips, Übergang, Rename, Move,
  Überlappungs-Validierung, Revisionszählung.
- REA: 2 Videos analysiert (`aura_one_commercial`: 1 Shot, 0 Cuts/min,
  −20,0 LUFS; `what_if_slow_earth`: 6 Shots, 2,5 Cuts/min, −16,3 LUFS).
- What-if: 120,208 s, 14.013.147 Bytes.
- Commercial: 16,708 s, 2.505.396 Bytes, −20,0 LUFS, 0 Black Segmente.

## Ausstehend

- Capture-Suite (`tests/test_capture_github.py`): zwei Läufe blieben ohne Abschluss (Netzwerk-/Playwright-Captures); **nicht als bestanden gezählt**.
- Paketierte EXE (Build 19:48Z, `%TEMP%s_release_test4`): Health, 2 Produktionen, 2 Clips, Dissolve, 8,0-s-Render, Markerframe, Port-Cleanup — OK.
- Setup-Inhalt geprüft: TEST_REPORT enthält 165 Tests, keine veralteten Größen/Gain-Reste.
- Die paketierte EXE wurde aus einem separaten Verzeichnis gestartet und per HTTP geprüft; ein interaktiver Setup-Dialog wurde nicht bedient.
