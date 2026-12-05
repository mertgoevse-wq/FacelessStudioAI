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

## Ausblick

Sinnvoll als Nächstes: Free-Tier-Rotation innerhalb der neun autorisierten
Provider, Modellauswahl mit Free-Varianten, differenzierte Fehlerklassen
(Consent vs. Credits vs. Auth) und eine echte RPM-Messung, sobald NVIDIA
den Key akzeptiert.
