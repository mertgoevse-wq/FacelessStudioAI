# Benutzerhandbuch

## Oberfläche

- **Kopfzeile** — Projektname, Transportsteuerung, Neu, Manifest,
  Timeline rendern, Verbindungsstatus.
- **Agenten-Flotte** — logische Agenten (Director, Writer, Editor, QA) mit
  ihrem **letzten echten Event** aus der Datenbank. „Zuletzt aktiv“ bedeutet:
  in den letzten 120 Sekunden wurde eine Aktion dieses Agenten protokolliert.
  Es gibt keine simulierten Fortschrittsbalken.
- **Aktivitäts-Feed** — ausschließlich serverseitig erzeugte Ereignisse
  (Projekt, Revision, Render).
- **Vorschau** — Timeline-Render oder ausgewählte Produktion.
- **Timeline** — echte Spuren und Clips aus SQLite; Überlappungen werden
  als Strukturproblem angezeigt.
- **Inspektor** — Asset-Name, Startframe, Dauer, Gain; Änderungen erzeugen
  eine neue Revision.
- **Revisions-Tab** — Historie der Timeline-Änderungen.
- **Provider-Tab** — verbundene Provider aus dem lokalen Credential Store,
  Link zum vollständigen Provider Hub.

## Timeline-Operationen

| Aktion | Wirkung | Validierung |
|---|---|---|
| + Clip | Clip am Ende der ersten Videospur | Dauer > 0 |
| + Spur | neue Video-/Audio-Spur | Name erforderlich |
| Teilen | teilt am Mittelpunkt des Clips | Schnittpunkt im Clip |
| Überblenden | Dissolve zum nächsten Clip derselben Spur | gleiche Spur, Dauer ≤ kürzerer Clip |
| Löschen | entfernt Clip und zugehörige Übergänge | — |
| Speichern | Start/Dauer/Gain/Name | Gain −60…+12 dB, Dauer > 0 |

## Render

„Timeline rendern“ startet einen Hintergrund-Job. Der Job ist echt:
FFmpeg erzeugt ein MP4 aus dem aktuellen Timeline-Zustand, das Ergebnis wird
in der Vorschau abgespielt und als Event protokolliert. Fehler werden im
Feed und als Toast angezeigt.

## Manifest

„Manifest“ lädt den vollständigen Projektzustand (Projekt, Spuren, Clips,
Übergänge, Probleme) als JSON herunter.

## Galerien

- `/effects/` — 21 Effekte mit echten Vorher/Nachher-Renderings.
- `/templates/` — 6 Vorlagen mit gerenderten Vorschauen.
- `/rea/` — Referenzanalyse mit Keyframes, Shot-Timeline und VIDEO.md.
