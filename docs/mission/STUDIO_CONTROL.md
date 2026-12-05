# Studio Control Protocol v1

Der Studio-Launcher stellt die Schnittstelle auf seinem aktuellen
`127.0.0.1`-Port bereit. Das Launcher-Log enthält die Adresse. Werkzeuge
akzeptieren eine vorhandene Projekt-ID aus `GET /api/studio/projects`.

| Methode und Pfad | Verhalten |
|---|---|
| `GET /api/studio/control/tools` | Namen, Rechte, Voraussetzungen, Frist und JSON-Schemata |
| `POST /api/studio/projects/{id}/control/call` | Typisierter Lesezugriff mit Ausführungsbeleg |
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

Für den Stream kann der Client mit `since_id` oder dem Browser-Header
`Last-Event-ID` fortsetzen. Ohne Cursor liefert der Stream bis zu 100
jüngere Ereignisse und wartet dann auf weitere. Ein Abbruch der
Verbindung beendet die Subscription.

Der Codex-Verbindungstest im KI-Konten-Bereich öffnet unabhängig davon
eine temporäre, schreibgeschützte App-Server-Sitzung und prüft das
Start-Ereignis. Authentifizierte Codex-Turns und die Nutzung der
Studio-Werkzeuge durch das Modell sind als nächste Schritte offen.
[Codex-App-Server-Dokumentation](https://learn.chatgpt.com/docs/app-server)

[Live-Nachweis für Tools und Cursor](studio-control-evidence.json) ·
[Codex-Sitzung](cinema-director-codex-session.png)
