# Provider Matrix

Beobachtet am 04.12.2026 mit `scripts/providers/probe.py`; Kilo-Free-Live-Test
am 05.12.2026 (anonym, ohne Key). Evidence: `artifacts/evidence/providers/probe_20261204T182040Z.json`
und `docs/mission/TEST_EVIDENCE.md`.

| Provider | Basis-URL | Protokoll | Modelle (Katalog) | Chat | Beobachteter Fehler | Limits |
|---|---|---|---|---|---|---|
| NVIDIA NIM | integrate.api.nvidia.com/v1 | openai | 31 | FAIL | 403 `Authorization failed` | lokaler Scheduler **40 RPM**; Anbieterlimit nicht live messbar |
| Groq | api.groq.com/openai/v1 | openai | 11 | OK | — | unbekannt |
| LLM7 | api.llm7.io/v1 | openai | 90 | OK | — | unbekannt |
| LiteRouter | api.literouter.com/v1 | openai | 1967 | OK | — | unbekannt |
| Kilo | ai-gateway.kilo.ai/api/v1 | openai | 468 live, 16 free | **OK anonym** | `kilo-auto/free` → PONG (aufgelöst `reflection/beam-contributor`), SSE 8–12 Events, JSON 200; `kc/...` live 401, 402 nur bei bezahlten Modellen | **200 Requests/Stunde/IP** (offiziell) |
| OpenRouter | openrouter.ai/api/v1 | openai | Katalog | FAIL | 402 Credits | unbekannt |
| UnoRouter | api.unorouter.com/v1 | openai | Katalog | FAIL | 403 Consent | unbekannt |
| Nara (Bynara) | api.bynara.ai | anthropic | Katalog | FAIL | 402 | unbekannt |
| Mistral | api.mistral.ai/v1 | openai | Katalog | FAIL | 429 Rate Limit | unbekannt |

## Regeln

- „unbekannt“ heißt: nicht gemessen, nicht dokumentiert geprüft — es wird
  kein Wert erfunden.
- Ein erfolgreicher Katalogabruf ist **kein** Beweis für Chat-Fähigkeit.
- 402/429 werden angezeigt, nicht durch kostenpflichtige Modelle umgangen.
- Der Orchestrator (`providers/orchestrator.py`) nutzt konservative
  Standardwerte: Token-Bucket, adaptive Concurrency, Circuit Breaker,
  Retry mit Retry-After, Cache/Dedup und Request-Budget.
- Kilo Free wird nur anonym/getrennt getestet; Prompts können vom
  Upstream-Anbieter protokolliert werden. Keine sensiblen Daten senden.
- 40 RPM ist ein **lokaler** Schutz für NVIDIA, keine Aussage über das
  tatsächliche Kontingent des Nutzers.

## Strikte 0-EUR-Policy (05.12.2026)

`providers/policy.py` ist die zentrale Entscheidung für alle Pfade:

- **free:** Preis-Metadaten `prompt=0`/`completion=0` oder die dokumentierte
  ID `kilo-auto/free`.
- **local:** Loopback-Endpunkt; keine externen Inferenzkosten.
- **unknown:** ohne gespeicherten Opt-in blockiert. Der Opt-in erfolgt
  bewusst pro Provider über `PUT /api/providers/{id}/cost-policy` und wird
  nie für automatische Fallbacks verwendet.
- **paid:** immer blockiert, auch mit Opt-in.

Chat, Inferenztest, Streaming, Structured Output und Fähigkeiten-Probe
verwenden dieselbe Policy. Streaming nutzt außerdem dieselben lokalen
Rate-/Budget-/Circuit-/Concurrency-Gates; nach sichtbaren Tokens wird nicht
wiederholt. Auch der Diagnose-Lauf `scripts/providers/probe.py` ruft keine
Modelle mehr direkt auf, sondern geht durch `ProviderRuntime`; unbekannte
Preise werden dort ohne Opt-in nicht gesendet, bekannte Kosten nie.

Zusätzlich prüft `ProviderRuntime` die tatsächlich gemeldete `usage.cost`
nach jeder Antwort und nach dem `done`-Ereignis eines Streams. Ein Wert über
0 wird als `observed_cost_usd` persistiert; das Modell gilt danach als
kostenpflichtig und wird vor weiteren Calls blockiert. Nullpreis-Metadaten
allein sind damit kein Freibrief gegen reale Abrechnung.

## Modell-Fähigkeiten statt Discovery-Annahme

Discovery bedeutet nur, dass ein Modell im Katalog steht. Die
Fähigkeiten-Probe (`POST /api/providers/{id}/capability-probe`) testet eine
Stichprobe getrennt auf Text und `json_object` und persistiert:
`supported`, `unsupported` oder `unverified` inklusive Evidenz. Ein erneuter
Katalogabruf überschreibt diese Ergebnisse nicht.

Live-Stichprobe 05.12.2026 (8 von 16 Kilo-Free-Modellen): 6× Text unterstützt,
5× davon auch JSON; 1× Toolcall-only ehrlich nicht unterstützt; 1× Text wegen
429 unbestimmt; 2× JSON unbestimmt (eine 429-Folge und ein
`finish_reason=length`). Details:
`docs/mission/kilo-free-capability-sample-2026-12-05.json`.

## Ausblick

Sinnvoll als Nächstes: Free-Tier-Rotation innerhalb der neun autorisierten
Provider, Modellauswahl mit Free-Varianten, differenzierte Fehlerklassen
(Consent vs. Credits vs. Auth) und eine echte RPM-Messung, sobald NVIDIA
den Key akzeptiert.
