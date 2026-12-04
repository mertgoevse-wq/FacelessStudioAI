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
| Kilo | Katalog | **402 Credits** | Gratis-Kontingent erschöpft |
| OpenRouter | Katalog | **402 Credits** | Gratis-Kontingent erschöpft |
| UnoRouter | Katalog | **403 Consent erforderlich** | Zustimmung im Account nötig |
| Nara (Bynara) | Katalog | **402** | Kontingent |
| Mistral | Katalog | **429 Rate Limit** | später erneut versuchen |

Diese Werte sind beobachtet, keine Provider-Garantien. Das vom Nutzer
angegebene NVIDIA-Limit von 840 RPM konnte wegen des 403 **nicht verifiziert**
werden; der Rate-Limiter startet konservativ.

## Provider hinzufügen

1. Provider Hub öffnen (`/providers/`).
2. Preset wählen oder eigene Base URL + Protokoll (`openai` / `anthropic`).
3. API-Key im maskierten Feld eingeben — die Verbindung wird vor dem
   Speichern getestet.
4. Modell auswählen, optional Health-Test ausführen.

Keys werden über DPAPI geschützt und nie im Klartext zurückgegeben.

## Kosten

Standardmäßig werden nur kostenlose Kontingente und lokale Renderer genutzt.
Es entstehen keine zusätzlichen externen Kosten; 402/429-Antworten werden
als solche angezeigt und nicht durch kostenpflichtige Fallbacks ersetzt.
