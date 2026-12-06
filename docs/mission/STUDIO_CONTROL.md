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

## Lokale MCP-Verbindung für Claude Code und Codex

Studio starten und die Projekt-ID aus `GET /api/studio/projects` übernehmen.
Im Quellverzeichnis die gewünschte Verbindung registrieren. Die Beispiel-ID
in `$project` durch die eigene Projekt-ID ersetzen.

```powershell
$python = (Resolve-Path .venv/Scripts/python.exe).Path
$bridge = (Resolve-Path scripts/studio_control_mcp.py).Path
$project = "proj_0123456789ab"

claude mcp add --transport stdio faceless-studio -- $python $bridge --project-id $project
codex mcp add faceless-studio -- $python $bridge --project-id $project
```

Jeder Bridge-Prozess ist auf ein Projekt und einen Loopback-Port festgelegt.
Er liest den letzten Studio-Port aus der `launcher.log` des Datenverzeichnisses.
Für einen separat gestarteten Server die Argumente um
`--base http://127.0.0.1:<port>` ergänzen. Nach einem Studio-Neustart auch
die MCP-Verbindung neu starten. Bei gesetztem `--base` den Port aktualisieren.

Der MCP-Katalog übernimmt die Studio-Schemata. MCP verwendet Namen wie
`studio_get_state` für `studio.get_state`. Aufrufe liefern das typisierte
Ergebnis mit dem Studio-Beleg. Die Beobachtung verwendet `studio_observe`
mit dem jeweiligen Cursor.

Für `studio_place_storyboard` mit `style: motion` wartet die Bridge bis zu
300 Sekunden. Bei Codex unter `[mcp_servers.faceless-studio]` in der
`config.toml` dafür `tool_timeout_sec = 330` setzen. Bei einer kürzeren
benutzerdefinierten Claude-Frist den `timeout`-Wert des Servers in Millisekunden
entsprechend erhöhen. [Claude Code MCP](https://code.claude.com/docs/en/mcp#time-limits-on-mcp-tool-calls) ·
[Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli#other-configuration-options)

Der Codex-Verbindungstest im KI-Konten-Bereich prüft unabhängig davon den
Start einer temporären, schreibgeschützten App-Server-Sitzung.
[Codex-App-Server-Dokumentation](https://learn.chatgpt.com/docs/app-server)

[Live-Nachweis für Tools und Cursor](studio-control-evidence.json) ·
[Codex-Sitzung](cinema-director-codex-session.png)
