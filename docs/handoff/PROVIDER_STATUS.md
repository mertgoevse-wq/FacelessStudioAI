# Provider Status — Faceless Studio AI

> **Historisch (Stand 04.12.2026):** Diese Tabelle ist überholt und keine
> aktuelle Statusquelle. Real (2.8.0): 9/9 Credentials importiert; live
> verifiziert sind **Groq, LLM7, LiteRouter und Kilo Free**; NVIDIA NIM 403,
> OpenRouter/Nara 402, UnoRouter 403 Consent, Mistral 429. Maßgeblich:
> `docs/mission/CURRENT_STATE.json` und `docs/mission/BLOCKERS.md`.

| Provider | Adapter | Status | Live-Inferenz | DPAPI Credentials |
|----------|---------|--------|---------------|-------------------|
| **NVIDIA NIM** | `nvidia_adapter.py`, `nvidia_nim.py` | IMPLEMENTED | Unverifiziert (Key offen) | Unterstützt ✅ |
| **Ollama** | `ollama_adapter.py` | IMPLEMENTED | Lokal (Unverifiziert) | N/A |
| **LM Studio** | `lmstudio_adapter.py` | IMPLEMENTED | Lokal (Unverifiziert) | N/A |
| **Groq** | `groq.py` (geplant) | NOT IMPLEMENTED | — | — |
| **Google Gemini**| `gemini.py` (geplant) | NOT IMPLEMENTED | — | — |
