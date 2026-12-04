# CLAUDE.md — Faceless Studio AI

## Vibecoding-Workflow \& Regeln

* Immer zuerst Tests schreiben, dann Code (TDD / Unit Tests)
* Linting und Formatierung automatisch nach jeder Änderung (Prettier, Ruff)
* Aussagekräftige Commits mit Conventional Commits
* Kein AI-Slop: Jede generierte Datei wird validiert (Lint + Type-Check + Test)
* You must read every .md file when you start session in the folder and subfolders, and understand what is written there, and continue then to read here.



## Toolchain \& Stack

* Node.js LTS, Python 3.12+, Git, VS Code
* Package Manager: pnpm (bevorzugt)
* Video Engine: Remotion + TypeScript + React
* Backend \& AI Scripting: Python (FastAPI / CLI scripts)
* Media Tooling: FFmpeg \& FFprobe
* Browser Automation: Playwright
* Local DB: SQLite

## Attribution

* Git commit messages end with:
Co-Authored-By: Claude Code [noreply@anthropic.com](mailto:noreply@anthropic.com)
* Pull request descriptions end with:
🤖 Generated with [Claude Code](https://claude.com/claude-code)

