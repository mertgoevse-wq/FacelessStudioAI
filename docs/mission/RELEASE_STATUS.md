# Release Status

Stand: 04.12.2026. Der finale Build entstand aus einem frischen
`git archive` von Commit `c2cc9ef` in einer neuen CPython-3.14.7-venv, in der
ausschließlich `requirements-build.txt` installiert war. Build-Zeit:
2026-12-04T21:52:28Z. `sha256sum -c` ist für alle drei Artefakte grün.

## Artefakte

| Datei | Größe | SHA256 (gekürzt) |
|---|---|---|
| `FacelessStudioAI-Portable.exe` | 38.851.249 B | `f06d3b69eb38ecd7…` |
| `FacelessStudioAI-Portable.zip` | 38.717.451 B | `b0a07880b5112e58…` |
| `FacelessStudioAI-Setup.exe` | 37.918.240 B | `aa4a90721d77ee64…` |
| `SHA256SUMS.txt` / `BUILD_MANIFEST.json` | erzeugt | vollständige Werte in `dist/` |
| `SBOM.json` / `THIRD_PARTY_LICENSES.md` | erzeugt | 34 Laufzeitpakete; auch im ZIP/Setup |
| `licenses/` | 66 Dateien | vollständige Wheel-Lizenztexte; im ZIP/Setup |

Signatur: **unsigniert**. SmartScreen kann warnen.

## Durchgeführter Release-Test

- Clean-Archive-Build ohne `.git`/Upstream-Inhalte, build-only venv:
  erfolgreich.
- Portable-Smoke mit frischem Datenordner: Health OK, 21 Effekte,
  6 Templates, Champion v1 `verified`; Projekt + 2 Clips + Dissolve (12 F)
  + Render `done` (18.583 Bytes); Port nach dem Shutdown geschlossen.
- Produktionen: 2 Manifest-Einträge, 0 mit gepacktem Medium; API liefert
  `available=false`/`url=null` statt toter 404-URLs.
- `BUILD_MANIFEST.json`: Quellcommit `c2cc9ef…`, `dirty: null`.
- Volle Suite mit Upstream-Inhalten auf den Pins: **177 passed**.
- Ohne diese Inhalte: **172 passed, 5 skipped**.
- Details: `docs/mission/CLEAN_BUILD_REPORT.md`,
  `docs/mission/TEST_EVIDENCE.md`.

## Bekannte Release-Lücken

- **Keine Provider-Credentials im Build** (bewusst): Keys müssen in der
  Installation neu eingegeben werden.
- **FFmpeg/FFprobe nicht gebündelt** (GPLv3-Build), Voraussetzung im PATH.
- **Setup nicht interaktiv installiert** (keine synthetische Eingabe in
  native Dialoge). Der Self-Extractor-Inhalt ist geprüft.
- Native Edge-App-Fenster wurden nicht per Screenshot dokumentiert.
- Die zwei Demo-Produktionen sind in diesem Paket nicht enthalten; die UI
  deaktiviert sie statt tote URLs anzuzeigen. Für einen privaten Build können
  sie mit `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` gestaged werden.
- Portable enthält die gepinnten Upstream-Quellen nicht; dort ist
  `rea_available=false`/`capsule_available=false`. Die Adapter und
  `videomd`-Validierung sind in der Entwicklungs-/Quellinstallation verfügbar.
- Capsule-Generierung bleibt durch den reproduzierbaren Windows-Pfadfehler
  des Upstream-Validators blockiert; keine Studio-PASS-Behauptung.
- Builds sind **reproduzierbar ausführbar**, nicht byte-identisch.
- `dist/` stammt aus `c2cc9ef`; der nachfolgende Commit ist docs-only.
