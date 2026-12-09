# Faceless Studio AI · Projektanalyse vom 9. Dezember 2026

Der kürzeste geprüfte Produktionsweg führt über **New sequence → Crew → Produce video**. Ein Briefing startet Drehbuch, Recherche, Kamera- und Tonplanung sowie Review. Das Studio setzt die Medien auf die SQLite-Timeline, spricht das Skript lokal, rendert mit FFmpeg und kann aus dem fertigen Ton WebVTT-Untertitel erzeugen. Das Crew-Panel zeigt die beobachteten Rollenstatus, Provider, Modelle und Ergebnisse sowie das abspielbare MP4.

| Bereich | Geprüfter Stand | Ausbau |
|---|---|---|
| Windows und Studio | Der Python-Launcher öffnet das Edge-App-Fenster. Der Produktionslauf wurde separat in sichtbarem Chrome durch die reguläre Studio-Oberfläche gestartet. | Aktuellen Stand im Windows-Installer und auf einem separaten Windows-Profil prüfen. |
| Agenten | Fünf Rollen erledigen ihre Aufgaben auf einem Projekt. Die UI zeigt die echten Status und Übergaben. Die Rollen arbeiten über Studio-Dienste. | Sichtbare Bedienung konkreter Studio-Aktionen durch die Rollen, mit Aktionsziel und Rückgabe der Kontrolle. Die vorhandene API-Orchestrierung bleibt die Grundlage. |
| Text und Routing | Kilo Free und Pollinations lieferten im Live-Lauf Text. Die Provider-Auswahl wird pro Rolle festgehalten. Frühere Inferenzbelege für NVIDIA NIM und den optionalen ChatGPT-Writer liegen vor. | Betriebsgrenzen und Laufzeit pro Route im UI ausweisen. Inferenz bei erschöpften Freikontingenten mit verständlichem Fehler beenden. |
| OmniRoute | Die vorhandene Verbindung lieferte beim Live-Refresh 16.888 Katalogeinträge. Der Katalog enthält mehrere Medientypen. | Die tatsächlich verwendete Route und deren Upstream-Konten müssen den Nullkostenschutz vor dem Dispatch durchsetzen. Der konfigurierte Alias `auto/best-coding` war dafür nicht verifiziert. [OmniRoute Strict Zero Cost](https://github.com/cheaper-inference/OmniRoute/blob/main/docs/routing/STRICT_ZERO_COST.md) |
| Lokale Medien | Der Higgsfield-WebGPU-Renderer und der FFmpeg-Export laufen. Lokale Sprecherstimmen und das Whisper-Modell sind verfügbar. Die lokale Transkription kann von der gesprochenen Vorlage abweichen. | Fotorealistische Bewegung, Motivkontinuität zwischen Einstellungen und ein automatischer Tonmix mit Sprachverständlichkeit als Ziel. Das Sound-Rollenergebnis liefert derzeit einen Plan. |
| ComfyUI, Wan, LTX | Die Adapter sind vorhanden. Auf diesem Rechner antworteten weder ComfyUI noch der Wan2GP-MCP-Endpunkt. Auto bevorzugt verfügbare lokale Videomodelle vor den prozeduralen Fallbacks. | Ein verifizierter, ausreichend dimensionierter lokaler oder eigener ComfyUI-/Wan2GP-Rechner. Für Parameter, Modellgewichte und Lizenzen zunächst einen konkreten Workflow freigeben. |
| Google Flow und Gemini Omni | Frühere Artefakte belegen Flow-Läufe einer bestehenden Sitzung. Eine neue Google-Anmeldung oder Flow-Produktion war nicht Teil dieser Ausführung. Google verlangt für Flow ein verifiziertes Mindestalter von 18 Jahren. | Für die aktuelle Produktion stehen lokale Engines und Medienimport bereit. Ein Google-Login allein stellt keine Modellberechtigung her. [Google Flow Hilfe](https://support.google.com/flow/answer/16353333?hl=en) |
| GitHub-Integration | Die lokalen Higgsfield-Komponenten sind gepinnt. Drei MIT-lizenzierte Workflows aus `pyoonpyoon/open-higgsfield` sind als Originaldateien im Crew-Panel verfügbar. REA und Capsule sind als separate Git-Submodule gepinnt. | Die Open-Higgsfield-Workflows auf einer passenden ComfyUI-Instanz mit Modellen rendern. Die Dateien können bereits aus Studio geladen werden. [Upstream und Modellanforderungen](https://github.com/pyoonpyoon/open-higgsfield/tree/ccaf07ba4efc6f57ebf5bd54fd0788f869b6ecd7/workflows) |
| Release und Betriebsdaten | Der lokale Quellbetrieb und die historischen Release-Artefakte sind getrennt. Der Arbeitsstand enthielt beim Start eigene, unvollständige Änderungen an einem separaten Flow-Cockpit. | Die neue Produktionsfunktion in den nächsten geprüften Build aufnehmen. Aktueller Codex-Quotenstand für 300 und 10.080 Minuten ist `UNKNOWN`. |

## Für den weiteren Ausbau

1. Einen vollständigen Lauf mit einem lokalen Bild- oder Videomodell verifizieren. Als Test zwei Einstellungen derselben Figur oder desselben Gegenstands mit reproduzierbarer Referenz erzeugen und im fertigen Schnitt prüfen.
2. Echte Studio-Bedienhandlungen mit Ziel, Ergebnis und Kontrollübergabe sichtbar machen. Der Stage-Status und Rollenoutput bleiben das Protokoll für Arbeit im Hintergrund.
3. OmniRoute mit einer durchgesetzten Nullkosten-Route als eigenen Produktionsweg verifizieren. Für jede eingesetzte Modalität einen realen, begrenzten Job mit Herkunftsnachweis abschließen.

Das Studio braucht dafür keine zweite komplette Schnittoberfläche, keine pauschale Sammlung aller Higgsfield-Forks und keine unbemerkten Klicks außerhalb des Studio-Fensters. Ein kleiner Satz lizenzierter, ausführbarer Workflows und getesteter Modelle deckt den Produktionsablauf besser ab.

## Filmnachweis · The Blue Hour

Der Live-Lauf plante drei Einstellungen für einen Leuchtturm im Papiermodell. Kilo und Pollinations lieferten alle fünf Rollen. Die lokale WebGPU-Vorschau rendert die drei Kameraeinstellungen bei 480 × 270. Der Studio-Schnitt exportiert sie in 1280 × 720, 24 fps mit Stereo-AAC. Die 4,458 Sekunden enthalten eine englische Piper-Stimme und dezenten synthetischen Raumton.

Beim ersten automatischen Durchlauf las die Stimme auch Shot-Metadaten. Die fertige Fassung verwendet die korrigierte Sprecherzeile und wurde über die normale Studio-Oberfläche neu gerendert. Das Ausgabevideo lief im Program Monitor. Whisper transkribierte den Satz aus dem fertigen Mix korrekt. Die technische Prüfung maß −16,21 LUFS und −3,99 dBTP ohne schwarze oder eingefrorene Abschnitte. Sie meldete eine stilistische Warnung zu Gedankenstrichen im ursprünglichen Shotplan. Die visuelle Qualität entspricht einer stilisierten Miniatur und erreicht keinen Fotorealismus.

- [MP4](../../artifacts/productions/the-blue-hour.mp4) · [WebVTT](../../artifacts/productions/the-blue-hour.vtt) · [Laufdaten und Qualitätsprüfung](../../artifacts/productions/the-blue-hour.evidence.json)
- [Crew im sichtbaren Chrome-Fenster](blue-hour-crew-2026-12-09.png) · [Film im Studio Program Monitor](blue-hour-monitor-2026-12-09.png)
- [Automatischer Wiederholungslauf nach dem Parser-Fix](blue-hour-automatic-2026-12-09.json) mit illustrierten Einstellungen und vollständigem Export. In diesem Lauf transkribierte Whisper das letzte Wort als „lift“ statt „lit“.
