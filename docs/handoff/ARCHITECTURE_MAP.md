# Architecture Map — Faceless Studio AI

```
FacelessStudioAI/
├── src/                        # Remotion React/TypeScript Video Engine
│   ├── Root.tsx                # Hauptkomposition & B-Roll Integration
│   └── basic-captions.element.tsx # Kinetische Untertitel
├── web/                        # Web Workspace SPAs
│   ├── studio/                 # Real-Time Studio Dashboard
│   └── providers/              # Provider Settings UI (10-Schritte-Flow)
├── scripts/                    # Backend & Agent Python Scripts
│   ├── agents/                 # Agent Framework, Planner, Director, Editor, QA, Collaboration, Scheduler
│   ├── providers/              # Multi-Provider Hub, Adapters, DPAPI Credentials, Router, Budget
│   ├── state/                  # Optimistic Concurrency Control SQLite State
│   ├── timeline/               # Multitrack Timeline Engine
│   ├── events/                 # Persistent Event Bus
│   ├── autonomous_runtime.py   # Autonome Produktions-Runtime
│   ├── desktop_shell.py        # Python Desktop Launcher
│   └── server.py               # FastAPI Backend Server
├── tests/                      # Umfangreiche pytest Test-Suite
├── docs/                       # Projektdokumentation & Handoffs
└── output/                     # Generierte Video- und Manifest-Artefakte
```
