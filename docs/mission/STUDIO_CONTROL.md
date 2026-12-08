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
4. `studio.narrate_draft` übernimmt `draft_id`, die aktuelle `revision`
   und den editierbaren Sprechertext. Der Aufruf importiert die lokale
   Sprechaufnahme und meldet die neue Revision.
5. `studio.start_render` übernimmt die neue `revision`.
   `studio.render_status` liefert anschließend Status und Wiedergabe-URL.

`studio.replace_visual` tauscht mit `clip_id`, `asset_id`, aktueller
`revision` und optionalem `source_in_frame` ein Bild oder Video auf
einer Bildspur aus. Clip-ID, Timeline-Start, Dauer und Übergänge bleiben
erhalten. Zulässige Medien stammen aus der lokalen Studiomediathek.

`studio.produce_video` bündelt den Ablauf für eine leere Sequenz. Eingaben
sind `brief`, die aktuelle `revision`, optional `narration` und optional
`chatgpt_writer` als Modell-Slug eines freigegebenen ChatGPT-Kontos. Ohne
diese Wahl nutzt die Crew ihre freien oder lokalen Routen. Der Status
und die fertige MP4-Adresse kommen über `studio.production_status`.

## Lokales ComfyUI

Drei Werkzeuge sprechen ausschließlich ein lokales ComfyUI an. Die Basis-URL
kommt aus `FACELESS_COMFY_URL` oder ist `http://127.0.0.1:8188`; andere Hosts
werden abgelehnt. Studio reicht nur einen festen Graphen aus eingebauten
Knoten ein (`CheckpointLoaderSimple`, `EmptyLatentImage`, `CLIPTextEncode`,
`KSampler`, `VAEDecode`, `SaveImage`) und akzeptiert keinen vom Client
übergebenen Workflow oder API-Knoten.

| Werkzeug | Eingaben | Verhalten |
|---|---|---|
| `studio.comfy_status` | keine | Serverversion, Gerät, Checkpoints, Queue, Desktop-Installation und lokaler Modellordner; keine Generierung |
| `studio.comfy_image` | `prompt`, `checkpoint`, optional `width`, `height`, `steps` | Ein Bild erzeugen, validieren und als Quelle importieren; blockiert bis zum Ergebnis |
| `studio.comfy_storyboard` | `draft_id`, `revision`, `checkpoint`, optional `steps`, `animate` | Pro Shot des fertigen Drafts ein ComfyUI-Bild, optional als stille Kamerafahrt animiert, auf eine leere Timeline gelegt |

`studio.comfy_image` und `studio.comfy_storyboard` sind schreibende
Werkzeuge; die stdio-Bridge wartet dafür bis zu 1.200 bzw. 1.800 Sekunden.
Ein CPU-Lauf mit wenigen Schritten dauert je Bild Minuten. `steps` ist auf
60 begrenzt, die Bildkante auf 1.536 px; das Projektformat wird auf ein
latent-kompatibles, höchstens 768 px langes Rechteck skaliert.

Für eine Videoproduktion aus einem Briefing akzeptiert
`studio.produce_video` zusätzlich `image_style: "comfy"` mit
`comfy_checkpoint`, `comfy_steps` und `comfy_animate`. Vor dem Start prüft
Studio, dass der Server erreichbar ist und den Checkpoint führt; sonst
antwortet der Aufruf mit HTTP 409, ohne eine Crew zu starten.

`studio.comfy_storyboard` erzeugt alle Bilder, bevor es die Timeline ändert.
Scheitert ein Shot, entfernt Studio die bereits importierten Assets und die
Timeline bleibt unverändert. Lässt sich ein Bild nicht animieren, bleibt
der Shot als Standbild erhalten und die Antwort meldet den Grund unter
`warnings`.

`studio.narrate_draft` erzeugt aus einem fertigen Draft lokale Sprache.
Der Aufruf übernimmt `draft_id`, die aktuelle `revision` und optional
`text`, `voice` und `rate`. Ohne `text` wird der gespeicherte
Sprechertext des Drafts verwendet; die Oberfläche zeigt ihn editierbar.
Die Synthese läuft auf diesem Rechner: zuerst über eine installierte
neurale Piper-Stimme (`piper:`-ID, siehe `GET /api/studio/narration/voices`),
sonst über Windows SAPI (pyttsx3). Eine neurale Stimme liest satzweise mit
Pausen an Satzzeichen und Absätzen; FFmpeg mastert den Take auf ca. −16 LUFS (Ziel ±0,5 LU).
Ohne `voice` wählt Studio die beste installierte Stimme für die Sprache des
Skripts; die Oberfläche lässt dafür „Automatic“ ausgewählt. Die WAV-Datei geht durch den normalen Medienimport, wird per
`ffprobe` gemessen und auf einer freien Tonspur von Frame 0 bis höchstens zur
gerenderten Sequenzlänge platziert. Bildclips, Schnitte und Laufzeit
bleiben unverändert. Eine erneute Ausgabe ersetzt **alle bisherigen Takes
dieses Drafts** in einem Snapshot, auch einen per Undo wiederhergestellten
Take und beide Hälften eines geteilten Clips; ein Undo entfernt die gesamte
Platzierung. Die Antwort meldet zusätzlich `created_track`. Liegt nach einem
Undo ein älterer Take auf der Spur, meldet der Narrator-Bereich „An earlier
take is on the timeline…“, und `draft.narration.clip_id` ist `null`, solange
der neueste Take nicht auf der Timeline liegt.

`studio.model_turn` führt einen kurzen Prompt über die strikte
0-EUR-Runtime aus. `prompt` ist auf 600 Zeichen begrenzt; `role` ist
optional, `max_tokens` hat den Default **512**. Mit `provider_id` wird die Route an genau
einen verbundenen Provider gebunden, etwa `nvidia_nim` mit dem
DPAPI-Schlüssel. `role` und `provider_id` sind gegenseitig ausschließend;
eine Antwort mit `finish_reason=length` gilt als abgeschnitten und wird
abgelehnt. Der Aufruf protokolliert nur Provider und Modell als
Projektereignis, nicht den Prompt.

Die Projektereignisse halten Crew, Timeline und Programmmonitor in **allen
Arbeitsbereichen** aktuell, auch wenn ein separater lokaler Client die
Aktion auslöst. Eine externe Undo-Aktion (`editor`) lädt die offene Seite
bewusst nicht neu; die eigene Undo/Redo-Schaltfläche tut es. Die
Werkzeugliste enthält die JSON-Schemata für alle Aufrufe.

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

Der Stdio-Lauf hat `studio_narrate_draft` auf einem Projekt mit vier
Bildclips geprüft: Take A, Take B, Undo, Take C. Nach C lag genau ein
Audioclip auf der Tonspur; die vier Bildclips und 450 Frames blieben
unverändert. [MCP-Narration](narration-mcp-receipt-2026-12-06.json)

Jeder Bridge-Prozess ist auf ein Projekt und einen Loopback-Port festgelegt.
Er liest den letzten Studio-Port aus der `launcher.log` des Datenverzeichnisses.
Für einen separat gestarteten Server die Argumente um
`--base http://127.0.0.1:<port>` ergänzen. Nach einem Studio-Neustart auch
die MCP-Verbindung neu starten. Bei gesetztem `--base` den Port aktualisieren.

Der MCP-Katalog übernimmt die Studio-Schemata. MCP verwendet Namen wie
`studio_get_state` für `studio.get_state`. Aufrufe liefern das typisierte
Ergebnis mit dem Studio-Beleg. Die Beobachtung verwendet `studio_observe`
mit dem jeweiligen Cursor.

Für `studio_place_storyboard` mit `style: motion` und für
`studio_narrate_draft` wartet die Bridge bis zu 300 Sekunden; eine lange
SAPI-Aufnahme kann die frühere 60-Sekunden-Frist überschreiten. Bei Codex unter `[mcp_servers.faceless-studio]` in der
`config.toml` dafür `tool_timeout_sec = 330` setzen. Bei einer kürzeren
benutzerdefinierten Claude-Frist den `timeout`-Wert des Servers in Millisekunden
entsprechend erhöhen. [Claude Code MCP](https://code.claude.com/docs/en/mcp#time-limits-on-mcp-tool-calls) ·
[Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli#other-configuration-options)

Der Codex-Verbindungstest im KI-Konten-Bereich prüft unabhängig davon den
Start einer temporären, schreibgeschützten App-Server-Sitzung.
[Codex-App-Server-Dokumentation](https://learn.chatgpt.com/docs/app-server)

[Live-Nachweis für Tools und Cursor](studio-control-evidence.json) ·
[Codex-Sitzung](cinema-director-codex-session.png)
