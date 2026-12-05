# Bekannte Einschränkungen (Stand 05.12.2026)

Diese Liste ist bewusst vollständig und unbequem. Nichts hier ist erledigt,
was hier als offen steht.

## Medien / Cinema

- **Keine KI-Videogenerierung.** Der Studio-Render ist ein deterministischer
  FFmpeg-Multitrack-Render aus importierten Medien, kein Text-to-Video-,
  Image-to-Video- oder Referenzvideo-Modell.
- **Kein 4K-Export.** Die getesteten Sequenzen und Produktionen liegen in
  1080p bzw. 1080×1920 vor; 4K wurde nicht gerendert.
- **Nur Dissolve als Übergangstyp.** Andere Blenden, Wipes, Speed-Ramps,
  Keyframes, Farbkorrektur und Effektketten sind nicht implementiert.
- **Audio:** Gain in dB, Trim und Delay sind echt; Ducking, EQ, Kompressor,
  Loudness-Normalisierung und Wellenform-Editing fehlen.
- **Keine Character-Continuity-Produktion** mit wiederkehrendem Charakter.
- **Keine Musikproduktion**; nur synthetisierte Testsignale und vorhandene
  lokale Töne.
- **Kein Remotion/Blender/Motion-Canvas-Film.** Die Templates sind
  FFmpeg-Karten; ein echtes 3D- oder React-Remotion-Projekt wurde nicht
  produziert.
- **Google AI Pro / Flow** wurde nicht integriert; es gibt keinen
  verifizierten API- oder Assisted-Workflow dafür in diesem Build.
- Medien bleiben lokal; es gibt keinen Cloud-Sync und keine gemeinsame
  Medienbibliothek über Benutzer hinweg.

## REA / Capsule

- `rea-video` (`601e82b…`), `capsule-cinema` (`5cae00e…`) und
  `videomd==1.2.0` sind gepinnte Apache-2.0-Abhängigkeiten mit Adaptern in
  `scripts/integrations/`.
- Die native Pipeline bleibt eine messbasierte Analyse (Shots, Keyframes,
  Farb-/Bewegungsstatistik, Loudness) plus Blueprint. Die Upstream-Adapter
  validieren und lesen Pakete; sie ersetzen diese Messungen nicht.
- **Keine semantische Szenen-, Objekt-, Gesichts-, Kamera- oder
  Speech-Analyse.**
- **Keine automatische Rekonstruktion** aus einem Blueprint; der Blueprint ist
  eine Anleitung, kein Generator.
- **Capsule-Provider-Generierung wurde nicht ausgeführt.** Ausgeführt wurde
  die lokale Paketgenerierung (`studio_render_receipt.capsule`, 0 Fehler/
  0 Warnungen) und die Validierung der 18 mitgelieferten Capsules.
- Der Windows-Pfadfehler im Consistency-Lint ist durch einen Studio-Shim
  behoben; `art_motion` validiert sauber. 5 Upstream-Capsules haben nur
  Warnungen, `x_lai_animal_fable` hat einen echten Capability-Fehler. Die
  Upstream-Pakete wurden nicht verändert.

## Agenten / Computer Use

- Es gibt **keine OS-level Maus-/Tastaturautomation** und keine sichtbaren
  Multi-Agent-Cursor. Die Agenten-Flotte zeigt logische Agenten und ihre
  echten Server-Events; sie simuliert keine Klicks.
- Human Takeover, Agent Follow Mode, Observe All und Multi-Panel-Gleichlauf
  sind nicht implementiert.

## Provider

- NVIDIA NIM: Katalog erreichbar, Chat antwortet **403 Authorization failed**.
  Das behauptete Limit von 840 RPM ist **nicht verifiziert**.
- OpenRouter, Nara: **402 Credits**; UnoRouter: **403 Consent**;
  Mistral: **429 Rate Limit**. Groq, LLM7, LiteRouter und **Kilo Free**
  antworteten im Test erfolgreich; Kilo Free zusätzlich per SSE und JSON.
  Bezahlte Kilo-Modelle werden anonym lokal vor dem Request gesperrt.
- Keine automatische Modellrotation bei 402/429; der Fehler wird angezeigt.
- Keine Kostenmessung über Provider-Abrechnung; nur Request-Zählung.
- Lokale Modelle: Ollama ohne Modelle, LM Studio nur TTS; keine lokalen
  LLM-Benchmarks.

## Lernen

- **Kein Fine-Tuning von Modellgewichten.** Der Champion ist eine
  Strategie-Konfiguration, kein trainiertes Modell.
- Skill-/Memory-Retrieval ist als Konzept dokumentiert, aber nicht als
  produktiver Retriever implementiert.
- Die Gym-Aufgaben sind bewusst klein und deterministisch; sie messen
  Werkzeugnutzung, nicht cinematografische Qualität.

## Release / Installer

- Der Build ist **reproduzierbar ausführbar**, nicht byte-identisch.
- Builds sind **unsigniert**; SmartScreen kann warnen. Es gibt kein
  Code-Signing-Zertifikat.
- Der Setup-Bootstrap ist ein per-user Installer, kein MSI/Inno-Setup. Er
  benötigt keine Elevation, installiert nach
  `%LOCALAPPDATA%\Programs\FacelessStudioAI` und ist nur für den aktuellen
  Benutzer sichtbar.
- Kein automatischer Updater, keine portable Datenmitnahme, kein
  Multi-User-Betrieb.
- Benötigt **Microsoft Edge** (App-Fenster) und **FFmpeg/FFprobe im PATH**.
  FFmpeg ist aus Lizenzgründen (GPLv3-Build) nicht gebündelt.
- Die zwei Demo-Produktionen sind in einem Clean-Release-Paket nicht
  enthalten. Die API meldet `available=false`/`url=null` und
  `media_not_packaged`; die Runtime-Karte zeigt die ehrlichen Zähler
  (`0/2` im Clean-Paket, `2/2` nur mit lokalen Demo-Medien). Die
  Studio-Timeline ist davon unabhängig. Private Builds können die Medien mit
  `FACELESS_INCLUDE_PRODUCTION_MEDIA=1` explizit stagen.
- Der Setup-Zyklus wurde mit umgeleitetem Installationsordner, Startmenü
  und HKCU-Test-Key im **aktuellen** Windows-Profil ausgeführt. Ein separater
  Windows-Benutzeraccount und eine interaktive Doppelklick-Installation mit
  echten Dialogen wurden nicht getestet.
