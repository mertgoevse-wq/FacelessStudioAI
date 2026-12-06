# Provider-Setup

## Entwicklungsstand vom 05.12.2026

**NVIDIA NIM.** Im Provider Hub lädt **Modelle laden** den
angemeldeten NVIDIA-Katalog. **Fähigkeiten-Stichprobe** prüft gezielt
Nemotron 3 Ultra, 3.5 Lightning und 3.5 Bolt aus diesem Katalog.
NVIDIA dokumentiert diese IDs als kostenlose Prototyp-Endpunkte. Der
vorhandene Schlüssel konnte den Katalog lesen. Die kurzen Textproben
lieferten HTTP 403, einschließlich der dokumentierten Staging-ID von
Bolt. Der lokale Scheduler bleibt bei 40 RPM.
[Ultra](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b/build) ·
[Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/build) ·
[Bolt](https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b)

**OmniRoute.** Wähle im Provider Hub das OmniRoute-Preset für
`http://localhost:20128/v1`. Das Schlüsselfeld kann leer bleiben,
wenn `OMNIROUTE_API_KEY` bereits in der Studio-Umgebung vorhanden ist.
Der Live-Test importierte 16.971 sichtbare Katalogeinträge. Der
Suchfilter ermöglicht die gezielte Auswahl aus dem großen Katalog.
Inferenz und automatisches Routing warten auf einen überprüfbaren
Free-Zugriff des gewählten OmniRoute-Pfads.
[OmniRoute](https://github.com/cheaper-inference/OmniRoute) ·
[Strict Zero Cost](https://github.com/cheaper-inference/OmniRoute/wiki/Strict-Zero-Cost)

## Bereits migrierte Provider

Die neun freigegebenen cc-Launcher wurden lokal ausgelesen und ihre Keys
ausschließlich prozessintern in den DPAPI-Credential-Store übernommen:

`nvidia_nim`, `groq`, `llm7`, `literouter`, `kilo`, `openrouter`,
`unorouter`, `nara` (Bynara), `mistral`.

**OVHcloud Anonymous** lässt sich in **AI Accounts** mit leerem Schlüsselfeld
verbinden. Das Studio verwendet den anonymen Textzugang für
`Mistral-Small-3.2-24B-Instruct-2506` und einen lokalen Scheduler mit zwei
Aufrufen pro Minute. [OVHcloud-Dokumentation](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-getting-started)

**OpenRouter** benötigt einen eigenen Schlüssel im Studio-Vault.
`openrouter/free` ist im Free-Katalog bevorzugt, sobald der Anbieter das
Modell meldet. Bei Einzelmodellen entscheidet die Preisangabe des Gateways.
[OpenRouter Free Models Router](https://openrouter.ai/openrouter/free)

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
- Die Runtime prüft vor jedem Chat, Inferenztest, Stream, JSON-Aufruf und
  Fähigkeiten-Test dieselbe zentrale 0-EUR-Policy. Ein Modell mit unbekanntem
  Preis ist ohne ausdrückliche Freigabe gesperrt; die Freigabe wird pro
  Provider in der UI gesetzt (`PUT /api/providers/{id}/cost-policy`) und gilt
  **nie** für automatische Fallbacks. Bekannte Preise bleiben immer gesperrt.
- Die Modellliste zeigt `Free`, `Lokal`, `Preis unbekannt · gesperrt` bzw.
  `Preis unbekannt · freigegeben` sowie getrennte Text-/JSON-/Stream-Status.
  `Fähigkeiten-Stichprobe` testet bis zu sechs Modelle und speichert
  `supported`, `unsupported` oder `unverified`; Discovery überschreibt diese
  Ergebnisse nicht. Live-Beleg: 8 von 16 Modellen getestet, 6× Text OK,
  5× davon auch JSON OK, 1× Toolcall-only nicht unterstützt, 1× Text (429)
  und 1× JSON (Reasoning-Limit) unbestimmt
  (`docs/mission/kilo-free-capability-sample-2026-12-05.json`).
- Meldet eine Antwort trotz beworbenem Nullpreis echte `usage.cost` > 0, wird
  dieser Betrag als `observed_cost_usd` gespeichert und das Modell für weitere
  Calls als kostenpflichtig blockiert. Der UI-Status zeigt die Kostenlage und
  die Fähigkeiten getrennt; ein blockierter Probe-Lauf wird nicht als
  Modellfehler ausgegeben.

## Provider hinzufügen

1. Provider Hub öffnen (`/providers/`).
2. Preset wählen oder eigene Base URL + Protokoll (`openai` / `anthropic`).
3. API-Key im maskierten Feld eingeben — die Verbindung wird vor dem
   Speichern getestet.
4. Modell auswählen, optional Health-Test ausführen.

Keys werden über DPAPI geschützt und nie im Klartext zurückgegeben.

Die Runtime ist immer im strikten 0-EUR-Modus. Automatische Fallbacks nutzen
nur verifizierte Nullpreise oder lokale Modelle. Eine explizite Auswahl wird
nicht stillschweigend auf einen anderen Anbieter umgeleitet. Unbekannte Preise
sind ohne den bewussten Provider-Opt-in gesperrt; bekannte Kosten bleiben
unabhängig davon gesperrt, auch mit Opt-in.

## Kosten

Standardmäßig werden nur kostenlose Kontingente und lokale Renderer genutzt.
Es entstehen keine zusätzlichen externen Kosten; 402/429-Antworten werden
als solche angezeigt und nicht durch kostenpflichtige Fallbacks ersetzt.
