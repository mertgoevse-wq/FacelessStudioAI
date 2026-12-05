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

## 3.0-Fundament (05.12.2026)

1. **Storage-Management implementiert:** 10 Kategorien, echte Laufwerkswerte,
   konfigurierbare Pfade/Limits, Preflight mit HTTP 507 vor Render/Upload und
   411 ohne Content-Length und 409 bei einem Body größer als die deklarierte Länge;
   Cleanup nur unter `<root>/.faceless-studio/cache` oder in markierten, vorher
   leeren externen Caches; Pfadwechsel bis Neustart gesperrt; Settings-UI.
2. **QA-Harness versioniert:** `scripts/qa/studio_ui_check.py` +
   `make_fixtures.py` + README + Contract-Tests; leerer Datenordner, drei
   Viewports und Drop mit Exit 0 reproduziert.
3. **Kilo Free integriert:** anonymes `kilo-auto/free`, Alias-Normalisierung
   (`kc/...` ist kein Gateway-Modell), Free-Modellfilter, 200/h-Gate, Streaming
   und Structured Output; live 16 Free-Modelle, PONG, 8–12 SSE-Events und JSON
   über die laufende Studio-API (kein Key).
4. **NVIDIA auf 40 RPM korrigiert:** lokaler `RateGate`, Tests; Live-403
   bleibt bestehen und wird nicht als Erfolg gezählt.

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
   und synthetischer Media-Drop sind am 05.12.2026 verifiziert und über
   `scripts/qa/studio_ui_check.py` reproduzierbar.
7. **Provider-Härtung**: NVIDIA-Live-403 klären, 402/403/429 unterscheiden,
   Rotation/Kostenmessung, keine unkontrollierten Retries. Kilo Free und der
   lokale 40-RPM-Gate sind umgesetzt; Anbieterlimits bleiben live ungemessen.
   Die strikte 0-EUR-Policy (unbekannter Preis nur per Provider-Opt-in,
   bezahlte Modelle immer blockiert, automatische Fallbacks nur free/local)
   und die persistierte Fähigkeiten-Probe sind seit 05.12.2026 umgesetzt;
   offen bleiben vollständige 16/16-Modellabdeckung und echte Anbieterlimits.
   Live-Stichprobe: 6/8 Text OK, 5/8 Text+JSON OK, 1 Toolcall-only nicht
   unterstützt, 1 Text (429) und 1 JSON (Reasoning-Limit) unbestimmt.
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
