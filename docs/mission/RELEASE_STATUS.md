# Release Status — 2.8.0 „Signal“

Stand: 05.12.2026. Der finale Build entstand aus einem frischen
`git archive` von Commit **`7b0b97d6ca9314ae1d3d15d2e221a844ea8ea87a`** in
einer neuen CPython-3.14.7-Build-venv mit ausschließlich
`requirements-build.txt`. `sha256sum -c` ist für alle drei Artefakte grün.

## Artefakte

| Datei | Größe | SHA256 |
|---|---:|---|
| `FacelessStudioAI-Portable.exe` | 46.386.913 B | `e2b3fc497a0e5f442a1b5d6e12791faed56181ae4351eba5fc46d02453a55e5d` |
| `FacelessStudioAI-Portable.zip` | 46.266.556 B | `0a3cbf79a01c73f7afb1e29d9865b05715dd8eea76ddb594aa5c985111ea8e4f` |
| `FacelessStudioAI-Setup.exe` | 56.197.257 B | `316eea04b3a7cfc8664b8f819986fcb9bff850f22a671e4c5d28b07edfa7c69e` |
| `SHA256SUMS.txt` / `BUILD_MANIFEST.json` | erzeugt | vollständige Werte in `dist/` |
| `SBOM.json` / `THIRD_PARTY_LICENSES.md` | erzeugt | 34 Laufzeitpakete; auch im ZIP/Setup |
| `licenses/` | 66 Dateien | 65 Paket-Lizenztexte + README; im ZIP/Setup |

Signatur: **unsigniert**. SmartScreen kann warnen.

## Verifiziert

- **Clean-Archive-Build** ohne `.git`/Upstream-Inhalte, build-only venv:
  erfolgreich; Portable/ZIP/Setup-Hashes 3× OK.
- **Clean-Archive-Tests**: 187 passed, 5 skipped (nur fehlende
  Upstream-Submodule, nicht als bestanden gezählt).
- **Projekt-Tests mit Upstream**: 193 passed; Ruff clean.
- **Portable-Smoke** auf dem Clean-Artefakt: Health OK, 21 Effekte,
  6 Templates, Champion v1 `verified`; 3 echte Assets; 12-Frame-Dissolve;
  Audio-Gain −6 dB; Render `done` 3,6 s / 47.231 B; Mittenpixel
  **126/0/128**; **AAC**; Poster 3.283 B; Port geschlossen.
- **Produktionen**: 2 Manifest-Einträge, 0 mit gepacktem Medium;
  `available=false`/`url=null`/`missing_reason=media_not_packaged`.
- **Installer**: 16/16 Checks im isolierten Skript-Zyklus (inkl. Lizenzen
  und SBOM); zusätzlich das
  echte Clean-Setup `--silent` ohne Elevation installiert und vollständig
  deinstalliert.
- **Capsule**: Windows-Shim behebt `art_motion` (0 Fehler);
  `studio_render_receipt.capsule` mit 0 Fehlern/0 Warnungen validiert.
- Details: `CLEAN_BUILD_REPORT.md`, `TEST_EVIDENCE.md`,
  `RELEASE_NOTES.md`.

## Bekannte Release-Lücken

- **Keine Provider-Credentials im Build** (bewusst): Keys müssen in der
  Installation neu eingegeben werden.
- **FFmpeg/FFprobe nicht gebündelt** (GPLv3-Build), Voraussetzung im PATH.
- **Interaktive Doppelklick-Installation mit echten Dialogen** nicht
  ausgeführt; der Silent-Lauf nutzt dasselbe Artefakt.
- Das native Edge-App-Fenster wurde nicht per Screenshot dokumentiert.
- Die zwei Demo-Produktionen sind in diesem Paket nicht enthalten; die UI
  deaktiviert sie statt tote URLs anzuzeigen. Für einen privaten Build können
  sie mit `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` gestaged werden.
- Portable enthält die gepinnten Upstream-Quellen nicht; dort ist
  `rea_available=false`/`capsule_available=false`. Die Adapter und
  `videomd`-Validierung sind in der Quellinstallation verfügbar.
- **Capsule-Provider-Generierung** wurde nicht ausgeführt; die lokale
  Paketgenerierung und Validierung sind belegt.
- 5 Upstream-Capsules haben Warnungen; `x_lai_animal_fable` hat einen echten
  Capability-Fehler. Upstream wurde nicht mutiert.
- Nur Dissolve als Übergang; keine KI-Videogenerierung, kein 4K, keine
  Character-Continuity, keine Musikproduktion, kein Computer Use.
- Builds sind **reproduzierbar ausführbar**, nicht byte-identisch.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt. Der Quellcommit `7b0b97d` enthält
Code und Release-Dokumentation; dieser Statusbericht und die
Clean-Build-Zahlen werden als nachfolgender Docs-Commit festgehalten. Es
wurde nicht gepusht.
