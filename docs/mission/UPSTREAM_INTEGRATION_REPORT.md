# Upstream-Integration: rea-video, Capsule Cinema, VIDEO.md

Stand: 04.12.2026. Geprüft an Arbeitskopien, die auf den gepinnten Commits
liegen. `git submodule status` zeigt in diesem Klon `-` (nicht als Submodule
initialisiert); die Inhalte sind eigenständige Klone. Ein frischer Clone muss
die Submodule initialisieren. Ohne sie laufen 5 Upstream-Tests als ehrliche
Skips.

## Gepinnte Abhängigkeiten

| Komponente | Upstream | Pin | Lizenz | Prüfung |
|---|---|---|---|---|
| rea-video | https://github.com/JuneYaooo/rea-video | `601e82b76234690de3101fcf8d43d01956cea1e3` | Apache-2.0 | `LICENSE` gelesen, Commit per `git rev-parse` |
| capsule-cinema | https://github.com/JuneYaooo/capsule-cinema | `5cae00e854a6b7940a6f0a172c7e5232dc9285ae` | Apache-2.0 | `LICENSE` gelesen, Commit per `git rev-parse` |
| videomd | PyPI | `videomd==1.2.0` | Apache-2.0 | Paketmetadaten und `videomd.check()` ausgeführt |

Die Submodule sind in `.gitmodules` eingetragen. Ein frischer Checkout
benötigt:

```bash
git submodule update --init rea-video capsule-cinema
```

## Adapter

- `scripts/integrations/rea_upstream.py`: Status/Pin/Lizenz, echter
  `videomd.check()`-Aufruf, Paketlesen.
- `scripts/integrations/capsule_upstream.py`: Status/Pin/Lizenz,
  Capsule-Discovery, Aufruf des **Upstream**-Validators als Subprozess.
- `scripts/integrations/video_md.py`: Export der nativen REA-Messungen in ein
  VIDEO.md-v1-Paket; validiert das Ergebnis sofort mit `videomd`.
- `scripts/integrations/api.py`: `/api/upstream/status`,
  `/api/rea/<id>/video-md/export`, `/api/rea/<id>/video-md/validation`.

Es wurden keine Upstream-Dateien kopiert oder umbenannt. Das frühere
`scripts/integrations/capsule_pipeline.py` erzeugte nur ein eigenes
`capsule.json` und wurde entfernt.

## Tatsächlich geprüft

- Upstream-Paket `rea-video/out/dual_role`: `videomd.check()` → `[]`,
  Karte meldet 10 Shots.
- Native Analyse `aura_one_commercial`: Export → konformes v1-Paket, 1 Shot.
- Native Analyse `what_if_slow_earth`: Export über die laufende API → 6 Shots,
  `videomd` validiert mit 0 Fehlern.
- `capsule-cinema/capsules`: 18 echte Capsules gefunden.
- Capsule-Validator auf `art_motion.capsule` ohne Shim → `ok=false` mit
  `recipe not listed in read_order: recipes\audio.md` (reproduzierbarer
  Upstream-Windows-Pfadfehler im Consistency-Lint). Der Studio-Shim
  normalisiert Backslashes nur in-memory; damit validiert `art_motion` mit
  **0 Fehlern**. Der Upstream-Code bleibt unverändert.
- Lokale Capsule `artifacts/capsules/studio_render_receipt.capsule` mit dem
  gepinnten Creator erzeugt und **0 Fehler/0 Warnungen** validiert.

## Bewusste Grenzen

- Die eigentliche generative Capsule-Produktion (Bilder/Videos/Stimme) ist
  nicht ausgeführt. Sie benötigt die Upstream-Skill-Workflows und vom Nutzer
  konfigurierte Provider; es wurden keine Kosten ausgelöst.
- Die native REA-Analyse bleibt heuristisch (Shot-/Farb-/Bewegungsstatistik).
  Semantische Szenen-, Objekt-, Gesichts- und Kameraanalyse ist nicht
  implementiert und wird nicht behauptet.
- Capsule Cinema wird als gepinnte Abhängigkeit und Adapter integriert, nicht
  als vollständig automatisierte Generierungsengine.

## Nächster Schritt

Capsule-**Provider**-Workflow mit einem explizit autorisierten, kostenlosen
Testprojekt und vorhandenen Providern ausführen; Ergebnis in
`artifacts/evidence/` ablegen. Bis dahin bleibt der Status **PARTIAL**, nicht
„integriert“ im Sinne einer providergestützten Generierung. Die lokale
Paketgenerierung ist dagegen belegt.
