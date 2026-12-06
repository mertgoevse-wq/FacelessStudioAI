# Studio Control Protocol v1

Der Studio-Launcher stellt die Schnittstelle auf seinem aktuellen
`127.0.0.1`-Port bereit. Das Launcher-Log enthält die Adresse. Werkzeuge
akzeptieren eine vorhandene Projekt-ID aus `GET /api/studio/projects`.

| Methode und Pfad | Verhalten |
|---|---|
| `GET /api/studio/control/tools` | Namen, Rechte, Voraussetzungen, Frist und JSON-Schemata |
| `POST /api/studio/projects/{id}/control/call` | Typisierte Projektwerkzeuge mit Ausführungsbeleg |
| `GET /api/studio/projects/{id}/event-stream` | Live-Ereignisse als Server-Sent Events |

Ein Tool-Aufruf verwendet `Content-Type: application/json`.

```json
{
  "name": "studio.get_state",
  "arguments": {}
}
```

`studio.get_state` liefert Sequenz, Timeline-Revision, Spuren, Clips
und Validierungsmeldungen. `studio.observe` liefert bis zu 100
Projektereignisse ab `since_id`. `studio.verify_action` liest den
gespeicherten Event-Beleg für `event_id`, wenn er zu dieser Sequenz
gehört. Jeder Leseaufruf hat eine Antwortfrist von zehn Sekunden.

Die Produktionswerkzeuge arbeiten an derselben Sequenz wie die Oberfläche.
Ein lokaler Client kann diese Reihenfolge verwenden.

1. `studio.start_draft` mit `{"brief":"…","parallel":true}` startet die
   Crew über die konfigurierten freien oder lokalen Modelle.
2. `studio.draft_status` liefert die Draft-ID, Rollenstatus und gespeicherten
   Ergebnisse. `studio.stop_draft` setzt für eine `draft_id` einen Stopp.
3. `studio.place_storyboard` übernimmt `draft_id` und die aktuelle
   `revision` aus `studio.get_state`. Die Karten landen in einer leeren
   Timeline. Der Aufruf meldet die neue Revision.
4. `studio.start_render` übernimmt die neue `revision`.
   `studio.render_status` liefert anschließend Status und Wiedergabe-URL.

`studio.replace_visual` tauscht mit `clip_id`, `asset_id`, aktueller
`revision` und optionalem `source_in_frame` ein Bild oder Video auf
einer Bildspur aus. Clip-ID, Timeline-Start, Dauer und Übergänge bleiben
erhalten. Zulässige Medien stammen aus der lokalen Studiomediathek.

In **Live Cinema** aktualisieren die Projektereignisse Crew, Timeline und
Programmmonitor auch dann, wenn ein separater lokaler Client die Aktion
auslöst. Die Werkzeugliste enthält die JSON-Schemata für alle Aufrufe.

Für den Stream kann der Client mit `since_id` oder dem Browser-Header
`Last-Event-ID` fortsetzen. Ohne Cursor liefert der Stream bis zu 100
jüngere Ereignisse und wartet dann auf weitere. Ein Abbruch der
Verbindung beendet die Subscription.

Der Codex-Verbindungstest im KI-Konten-Bereich öffnet unabhängig davon
eine temporäre, schreibgeschützte App-Server-Sitzung und prüft das
Start-Ereignis. Ein authentifizierter Codex-Turn, der diese
Studio-Werkzeuge direkt ausführt, bleibt als nächster Schritt offen.
[Codex-App-Server-Dokumentation](https://learn.chatgpt.com/docs/app-server)

[Live-Nachweis für Tools und Cursor](studio-control-evidence.json) ·
[Codex-Sitzung](cinema-director-codex-session.png)
