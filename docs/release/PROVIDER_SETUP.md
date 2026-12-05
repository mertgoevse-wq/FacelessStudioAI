# Provider-Setup

## Bereits migrierte Provider

Die neun freigegebenen cc-Launcher wurden lokal ausgelesen und ihre Keys
ausschließlich prozessintern in den DPAPI-Credential-Store übernommen:

`nvidia_nim`, `groq`, `llm7`, `literouter`, `kilo`, `openrouter`,
`unorouter`, `nara` (Bynara), `mistral`.

Es wurden **keine Keys** in Chat, Logs, Reports, Git oder Artefakte
geschrieben. Der Import-Report enthält nur Status und Modellzahlen.

**Wichtig für die paketierte App:** Sie nutzt eine eigene Datenbank unter
`%LOCALAPPDATA%\FacelessStudioAI\`. Die neun Provider sind dort **nicht**
enthalten; Keys müssen im Provider Hub der Installation einmalig neu
eingegeben werden. Absicht: kein Credential-Material im Release-Build.

## Live-Status (Probe vom 04.12.2026, 18:20 UTC)

| Provider | Katalog | Chat/Inference | Beobachtung |
|---|---|---|---|
| Groq | OK, 11 Modelle | OK | `openai/gpt-oss-20b` |
| LLM7 | OK, 90 Modelle | OK | `codestral-latest` |
| LiteRouter | OK, 1967 Modelle | OK | `deepseek-flash` |
| NVIDIA NIM | OK, 31 Modelle | **403 Authorization failed** | Key wird vom Endpoint abgelehnt |
| Kilo | 468 Katalogmodelle, 16 free | **OK anonym** | `kilo-auto/free`, PONG, SSE und JSON am 05.12.2026 |
| OpenRouter | Katalog | **402 Credits** | Gratis-Kontingent erschöpft |
| UnoRouter | Katalog | **403 Consent erforderlich** | Zustimmung im Account nötig |
| Nara (Bynara) | Katalog | **402** | Kontingent |
| Mistral | Katalog | **429 Rate Limit** | später erneut versuchen |

Diese Werte sind beobachtet, keine Provider-Garantien. NVIDIA bleibt live
bei 403; der lokale Scheduler begrenzt unabhängig davon konservativ auf
**40 RPM**. Das ist kein Nachweis des Anbieter-Kontingents.

## Kilo Free (anonym)

- Basis: `https://ai-gateway.kilo.ai/api/v1`, Modell `kilo-auto/free`.
- Im Provider Hub den Preset **Kilo AI Gateway** wählen und das Key-Feld
  **leer lassen**. Der Button verbindet dann anonym.
- Offiziell: 200 Requests/Stunde pro IP; Free-Modelle können Prompts beim
  Upstream-Anbieter protokollieren. Keine vertraulichen Inhalte senden.
- Der historische Alias `kc/kilo-auto/free` wird auf `kilo-auto/free`
  normalisiert. Ein Key ist optional, aber nicht erforderlich. Direkt an den
  Gateway gesendet ist `kc/...` kein gültiger Modellname und liefert HTTP 401
  `PAID_MODEL_AUTH_REQUIRED`.
- Anonyme Discovery zeigt textausgebende Modelle mit `pricing.prompt` und
  `pricing.completion` = 0 oder die dokumentierte ID `kilo-auto/free`;
  ein `:free`-Suffix allein genügt nicht. Audio-/bildgenerierende Nullpreis-
  Modelle werden nicht als Chat-Modelle angeboten. Bezahlte Modelle werden lokal vor dem Request mit
  HTTP 401 abgewiesen. HTTP 402 bedeutet
  offiziell „Insufficient balance“ für bezahlte Modelle und wird nicht durch
  einen kostenpflichtigen Fallback umgangen.
- Streaming (`/api/providers/kilo/chat/stream`) und JSON-Test
  (`/structured-test`) sind über die Studio-API und die Provider-UI verfügbar;
  der Live-Lauf ist in `docs/mission/kilo-free-live-2026-12-05.json` belegt.

## Provider hinzufügen

1. Provider Hub öffnen (`/providers/`).
2. Preset wählen oder eigene Base URL + Protokoll (`openai` / `anthropic`).
3. API-Key im maskierten Feld eingeben — die Verbindung wird vor dem
   Speichern getestet.
4. Modell auswählen, optional Health-Test ausführen.

Keys werden über DPAPI geschützt und nie im Klartext zurückgegeben.

Die Runtime nutzt `free_only=true` für **automatische** Fallbacks: nur
kostenlose, textausgebende Modelle mit Nullpreis-Metadaten werden ohne
explizite Auswahl versucht. Eine explizite Provider-Auswahl (z. B. ein
bewusster Inferenztest) wird nicht stillschweigend auf einen anderen Anbieter
umgeleitet; Kilo blockiert anonyme bezahlte Modelle weiterhin vor dem Request.

## Kosten

Standardmäßig werden nur kostenlose Kontingente und lokale Renderer genutzt.
Es entstehen keine zusätzlichen externen Kosten; 402/429-Antworten werden
als solche angezeigt und nicht durch kostenpflichtige Fallbacks ersetzt.
