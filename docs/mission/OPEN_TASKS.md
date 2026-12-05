# Offene Aufgaben

## In dieser Session abgeschlossen

1. Windows-Build aus frischem `git archive`,
   neuem
   CPython-3.14.7-venv und manifestierten Dependencies gebaut.
2. Portable/ZIP/Setup mit SHA256 3× OK; SBOM, `licenses/` und
   Drittlizenzen in ZIP/Setup eingebettet.
3. Portable-Smoke: Health, 21 Effekte, 6 Templates, Champion v1, drei echte
   Assets, 12-Frame-Dissolve, −6 dB Gain, Render 3,6 s / 72.112 B,
   RGB 126/0/128, AAC, Poster, Port geschlossen.
4. **193 Tests** mit Upstream-Inhalten grün; **188 passed, 5 skipped** im
   Archiv ohne Upstream-Inhalte (Skips nicht als bestanden gezählt);
   Ruff und `node --check` sauber.
5. Installer: Lizenzen + SBOM werden kopiert; 16/16 Checks im isolierten
   Pfad-Zyklus, direkter `--silent`-Install/Uninstall ohne Elevation.
6. Echte Medien-/Audio-Timeline: ffprobe, Clip-Referenzen, Audio-Delay,
   Gain, Dissolve, Overlays, Still, Poster und gemeinsamer
   Preview-/Export-Renderpfad.
7. Capsule: Windows-Pfad-Shim für `art_motion`; lokale
   `studio_render_receipt.capsule` erzeugt und 0/0 validiert.
8. Studio-Frontend: Media Bin, Program Monitor, Timeline mit echter
   Audio-Wellenform, Inspector, Receipt; Runtime-Zahlen und ARIA korrigiert.
9. Zwei Audits; bestätigte Befunde behoben.

## Offen (priorisiert)

1. **Echter separater Windows-Benutzeraccount**: Installation, Start,
   Deinstallation und Registry-/Startmenü-Reste dort prüfen. Der aktuelle
   Test isoliert Pfade im eigenen Profil, nicht das OS-Konto.
2. **Interaktive Setup-Dialoge**: Doppelklick, UAC-/SmartScreen-Dialog,
   Abbruch, Reparatur und Deinstallation mit echten Dialogen.
3. **Capsule-Provider-Lauf**: autorisierte Modell-/Provider-Generierung;
   bis dahin bleibt nur die lokale Paketgenerierung belegt.
4. **Timeline v2**: Keyframes, Undo/Redo, Wellenform-Trim im Detail,
   Audio-Ducking, Farbkorrektur, mehrere Dissolve-Typen.
5. **Frontend-Struktur**: `app.js` und `style.css` in Module/Panels
   aufteilen; ein getyptes API-/View-Model statt Ad-hoc-Antworten.
6. **Restliche Interaktionsprüfung**: Dissolve, Undo/Redo und Recovery bei
   1280×720, 1366×768 und 1920×1080. Layout, Clip-Drag, Trim, Split, Reload
   und synthetischer Media-Drop sind am 05.12.2026 verifiziert.
7. **Provider-Härtung**: 402/403/429 unterscheiden, Rotation, Kostenmessung,
   keine unkontrollierten Retries.
8. **Computer Use**: echte Browser-/OS-Aktionen mit Ownership, Pause,
   Emergency Stop und Human Takeover.
9. **4K/Character Continuity/Musik**: erst nach echtem Renderpfad und
   lizenzgeprüften Assets behaupten.
10. **Release-Härtung**: Code-Signierung, MSI/Inno-Entscheidung,
    FFmpeg-Bündelung nur mit GPL-Compliance.

## Bewusst nicht geplant

- Automatische Selbstmodifikation des Produktionscodes.
- Automatische Deployments oder Push.
- Kostenpflichtige Fallbacks ohne Freigabe.
