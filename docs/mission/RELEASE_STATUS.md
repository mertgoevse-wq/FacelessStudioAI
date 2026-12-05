# Release Status — 2.8.0 „Signal“

Stand: 05.12.2026. Der finale Build entstand aus einem frischen
`git archive` von Commit **`eb5e039`** in
einer neuen CPython-3.14.7-Build-venv mit ausschließlich
`requirements-build.txt`. `sha256sum -c` ist für alle drei Artefakte grün.

## Artefakte

| Datei | Größe | SHA256 |
|---|---:|---|
| `FacelessStudioAI-Portable.exe` | 45.303.875 B | `94a08de84a80023c48b0a7e317454a88d19b36e638a3e1dfcd02a7dd73598334` |
| `FacelessStudioAI-Portable.zip` | 45.185.459 B | `086a27c3f209a765db9f7fa8de02a6cb49e21d5e270dda12d5d811120b1b39b1` |
| `FacelessStudioAI-Setup.exe` | 55.116.142 B | `a7893a370a77c4bea9050f3f9671ff85084b51f693ad0f36714dbe16b0b413b2` |
| `SHA256SUMS.txt` / `BUILD_MANIFEST.json` | erzeugt | vollständige Werte in `dist/` |
| `SBOM.json` / `THIRD_PARTY_LICENSES.md` | erzeugt | 34 Laufzeitpakete; auch im ZIP/Setup |
| `licenses/` | 66 Dateien | 65 Paket-Lizenztexte + README; im ZIP/Setup |

Signatur: **unsigniert**. SmartScreen kann warnen.

## Verifiziert

- **Clean-Archive-Build** ohne `.git`/Upstream-Inhalte, build-only venv:
  erfolgreich; Portable/ZIP/Setup-Hashes 3× OK.
- **Clean-Archive-Tests**: 188 passed, 5 skipped (45,47 s; nur fehlende
  Upstream-Submodule, nicht als bestanden gezählt).
- **Projekt-Tests mit Upstream**: 193 passed; Ruff clean.
- **Portable-Smoke** auf dem Clean-Artefakt: Health OK, 21 Effekte,
  6 Templates, Champion v1 `verified`; 3 echte Assets; 12-Frame-Dissolve;
  Audio-Gain −6 dB; Render `done` 3,6 s / 72.112 B; Mittenpixel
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
- Das Setup installiert `licenses/` und `SBOM.json` jetzt mit; der isolierte
  Zyklus prüft beide und entfernt sie beim Uninstall.
- Nur Dissolve als Übergang; keine KI-Videogenerierung, kein 4K, keine
  Character-Continuity, keine Musikproduktion, kein Computer Use.
- Builds sind **reproduzierbar ausführbar**, nicht byte-identisch.

## Arbeitsbaum

`dist/` ist absichtlich nicht getrackt. Der Quellcommit `eb5e039` enthält
Code und Release-Dokumentation; dieser Statusbericht und die
Clean-Build-Zahlen werden als nachfolgender Docs-Commit festgehalten. Es
wurde nicht gepusht.
