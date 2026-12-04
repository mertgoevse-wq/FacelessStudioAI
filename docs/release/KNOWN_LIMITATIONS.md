# Bekannte Einschränkungen (Stand 04.12.2026)

Diese Liste ist bewusst vollständig und unbequem. Nichts hier ist erledigt,
was hier als offen steht.

## Medien / Cinema

- **Keine KI-Videogenerierung.** Beide Filme sind deterministische
  FFmpeg-Motion-Graphics. Es wurde kein Text-to-Video-, Image-to-Video- oder
  Referenzvideo-Modell ausgeführt.
- **Kein 4K-Export.** Beide Produktionen liegen in 1080×1920 vor.
- **Kein Remotion/Blender/Motion-Canvas-Film.** Die Templates sind
  FFmpeg-Karten; ein echtes 3D- oder React-Remotion-Projekt wurde nicht
  produziert.
- **Keine Character-Continuity-Produktion** mit wiederkehrendem Charakter.
- **Keine Musikproduktion**; nur synthetisiertes Ambient-Bett und SAPI-
  Narration.
- **Der Studio-Timeline-Render ist stumm und zeigt Karten**, keine echten
  Medien. Übergänge sind Marker, `gain_db` ist ohne Audio wirkungslos.
- **Assets sind Beschriftungen**, keine importierten Videodateien.
- **Google AI Pro / Flow** wurde nicht integriert; es gibt keinen
  verifizierten API- oder Assisted-Workflow dafür in diesem Build.

## REA / Capsule

- `rea-video` (`601e82b…`), `capsule-cinema` (`5cae00e…`) und
  `videomd==1.2.0` sind gepinnte Apache-2.0-Abhängigkeiten mit Adaptern in
  `scripts/integrations/`. Details: `docs/mission/UPSTREAM_INTEGRATION_REPORT.md`.
- Die native Pipeline bleibt eine messbasierte Analyse (Shots, Keyframes,
  Farb-/Bewegungsstatistik, Loudness) plus Blueprint. Die Upstream-Adapter
  validieren und lesen Pakete; sie ersetzen diese Messungen nicht.
- **Keine semantische Szenen-, Objekt-, Gesichts-, Kamera- oder
  Speech-Analyse.**
- **Keine automatische Rekonstruktion** aus einem Blueprint; der Blueprint ist
  eine Anleitung, kein Generator.
- VIDEO.md-Export erzeugt ein mit `videomd` validiertes v1-Paket. Der
  Capsule-Upstream-Validator meldet auf Windows einen reproduzierbaren
  Pfadfehler; eine echte Capsule-Generierung mit Providern wurde nicht
  ausgeführt.

## Agenten / Computer Use

- Es gibt **keine OS-level Maus-/Tastaturautomation** und keine sichtbaren
  Multi-Agent-Cursor. Die Agenten-Flotte zeigt logische Agenten und ihre
  echten Server-Events; sie simuliert keine Klicks.
- Der „Autonome Produktions“-Button heißt jetzt korrekt „Timeline rendern“ und
  startet einen echten FFmpeg-Job, keine Agentenpipeline.
- Human Takeover, Agent Follow Mode, Observe All und Multi-Panel-Gleichlauf
  sind nicht implementiert.

## Provider

- NVIDIA NIM: Katalog erreichbar, Chat antwortet **403 Authorization failed**.
  Das behauptete Limit von 840 RPM ist **nicht verifiziert**.
- Kilo, OpenRouter, Nara: **402 Credits**; UnoRouter: **403 Consent**;
  Mistral: **429 Rate Limit**. Nur Groq, LLM7 und LiteRouter antworteten im
  Test erfolgreich.
- Keine automatische Modellrotation bei 402/429; der Fehler wird angezeigt.
- Keine Kostenmessung über Provider-Abrechnung; nur Request-Zählung.

## Lokale Modelle

- Ollama ist installiert, aber **ohne Modelle**. LM Studio enthält nur ein
  TTS-Modell (`phonon-40m`). Es gab daher **keine lokalen LLM-Benchmarks**
  und keinen Hybrid-Router mit realen lokalen Modellen.

## Lernen

- **Kein Fine-Tuning von Modellgewichten.** Der Champion ist eine
  Strategie-Konfiguration, kein trainiertes Modell.
- Skill-/Memory-Retrieval ist als Konzept dokumentiert, aber nicht als
  produktiver Retriever implementiert.
- Die Gym-Aufgaben sind bewusst klein und deterministisch; sie messen
  Werkzeugnutzung, nicht cinematografische Qualität.

## Release

- Der Build ist **reproduzierbar ausführbar**, nicht byte-identisch. Ein
  `git archive` ohne `.git` benötigt `FACELESS_SOURCE_COMMIT` für die
  Quellcommit-Angabe im Manifest.
- Für die volle Suite müssen die Submodule initialisiert sein; im frischen
  Archiv laufen **172 Tests, 5 werden ehrlich übersprungen**.
- Die Portable-EXE bündelt die Upstream-Quellen nicht; dort sind
  `rea_available=false` und `capsule_available=false`. `videomd` bleibt für
  native Exporte verfügbar.
- Builds sind **unsigniert**; SmartScreen kann warnen.
- Benötigt **Microsoft Edge** (App-Fenster) und **FFmpeg/FFprobe im PATH**.
  FFmpeg ist aus Lizenzgründen (GPLv3-Build) nicht gebündelt.
- Die zwei Demo-Produktionen sind in einem Clean-Release-Paket nicht
  enthalten. Die API meldet `available=false`/`url=null`; die UI deaktiviert
  den Eintrag, statt eine tote URL zu öffnen. Private Builds können die Medien
  mit `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` explizit stagen.
- Kein automatischer Updater, keine portable Datenmitnahme, kein
  Multi-User-Betrieb.
- Der Setup-SFX wurde nicht interaktiv installiert/deinstalliert (würde die
  Benutzerinstallation verändern).
- Der Setup-SFX ist ein selbst geschriebener Self-Extractor, kein
  MSI/Inno-Setup; er installiert pro Benutzer ohne Elevation.
- Kein App-Icon, keine Code-Signatur, keine Micro-Animationen.
