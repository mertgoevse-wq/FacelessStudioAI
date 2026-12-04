# M2B & M2C Hybrid-Cinema-Studio: Verbleibende Bausteine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementierung der verbleibenden Ausbaustufen des M2B/M2C Hybrid-Cinema-Studios: Native Responses API Adapter, Chat-Completions-Erweiterungen (Ollama, LM Studio), Capability Registry & Cost/Budget Manager, sowie die Persistent Hybrid Agent Runtime (M2C) mit Live Agent Dashboard.

**Architecture:** Modulare Python-Service-Schicht (`scripts/providers/` und `scripts/agents/`), FastAPI-Erweiterungen, SQLite-Persistenz, vollständige Offline-Testbarkeit über MockTransports und In-Memory-Speicher, sowie saubere Web-Komponenten.

**Tech Stack:** Python 3.12+, FastAPI, SQLite, Pydantic V2, httpx, HTML/JS Web Studio.

**Spec:** `docs/MILESTONE_2_HYBRID_CINEMA_STUDIO.md`

## Global Constraints
- Immer zuerst Tests schreiben, dann Code (TDD / Unit Tests).
- Linting und Formatierung automatisch nach jeder Änderung (Ruff, Prettier).
- Aussagekräftige Commits mit Conventional Commits.
- Kein AI-Slop: Jede generierte Datei wird validiert (Lint + Type-Check + Test).
- Git Commit Messages endeten mit `Co-Authored-By: Claude Code <noreply@anthropic.com>`.

## Review Focus
- **Sicherheit & Geheimnisse:** Keine API-Keys oder Secrets im Klartext in der SQLite-DB; strikte Nutzung von DPAPI / `CredentialVault`.
- **Offline-Testbarkeit:** Alle Adapter und Services müssen vollständig ohne echte externe Netzwerkaufrufe testbar sein (`httpx.MockTransport`).
- **Resilienz & Fehlerhandling:** Sauber definierte HTTP-Fehlercodes und Exception-Mapping für Timeouts, Rate Limits und Authentifizierungsfehler.
- **Vollständigkeit der Capabilities:** Dynamische Erkennung und persistente Speicherung von Modellfähigkeiten ohne harte Annahmen.
- **Agenten-Zustandssicherheit:** Persistenz von Agenten-Zuständen und Laufzeitprotokollen in SQLite.

---

### Task 1: Native Responses API Adapter & AgentRouter

**Files:**
- Create: `scripts/providers/responses_adapter.py`
- Create: `scripts/providers/router.py`
- Create: `tests/providers/test_responses_adapter.py`
- Create: `tests/providers/test_router.py`

**Interfaces:**
- Consumes: `NvidiaAdapter`, `SQLiteStore`, `CredentialVault`
- Produces: `ResponsesAdapter`, `AgentRouter` für strukturierte Tool-Outputs und modellübergreifendes Routing.

- [ ] **Step 1: Write the failing test for ResponsesAdapter**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement `ResponsesAdapter` in `scripts/providers/responses_adapter.py`**
- [ ] **Step 4: Write the failing test for AgentRouter**
- [ ] **Step 5: Implement `AgentRouter` in `scripts/providers/router.py`**
- [ ] **Step 6: Run all tests and commit**

---

### Task 2: Alternative Chat-Completions-Adapter (Ollama & LM Studio)

**Files:**
- Create: `scripts/providers/ollama_adapter.py`
- Create: `scripts/providers/lmstudio_adapter.py`
- Create: `tests/providers/test_local_adapters.py`

**Interfaces:**
- Consumes: Base interfaces from `scripts/providers/base.py`
- Produces: `OllamaAdapter` und `LMStudioAdapter` für lokale OpenAI-kompatible Endpunkte.

- [ ] **Step 1: Write failing tests for Ollama & LM Studio adapters**
- [ ] **Step 2: Implement `OllamaAdapter` and `LMStudioAdapter`**
- [ ] **Step 3: Run tests and commit**

---

### Task 3: Capability Registry, Cost Tracking & Budget Manager

**Files:**
- Create: `scripts/providers/registry.py`
- Create: `scripts/providers/budget.py`
- Create: `tests/providers/test_registry_budget.py`

**Interfaces:**
- Consumes: SQLiteStore model metadata and usage statistics
- Produces: `CapabilityRegistry` und `BudgetManager`

- [ ] **Step 1: Write failing tests for CapabilityRegistry and BudgetManager**
- [ ] **Step 2: Implement registry and budget management**
- [ ] **Step 3: Run tests and commit**

---

### Task 4: Persistent Hybrid Agent Runtime (M2C) & Live Dashboard

**Files:**
- Create: `scripts/agents/runtime.py`
- Create: `web/agents/index.html`
- Create: `tests/agents/test_agent_runtime.py`

**Interfaces:**
- Consumes: ProviderHub services, SQLiteStore, AgentRouter
- Produces: `HybridAgentRuntime` und Web UI für Agenten-Überwachung.

- [ ] **Step 1: Write failing tests for AgentRuntime**
- [ ] **Step 2: Implement `HybridAgentRuntime` and UI view**
- [ ] **Step 3: Run full test suite and commit**
