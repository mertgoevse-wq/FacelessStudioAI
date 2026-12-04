# Studio Gym & Learning

## Aufgaben

`scripts/gym/tasks.py` definiert 12 reproduzierbare Aufgaben mit objektiver
Verifikation am echten Zustand (SQLite, Timeline, Provider-Store, Runtime):

Projekt anlegen, Spur anlegen, Clip einfügen/verschieben/trimmen/splitten,
Übergang, Gain-Metadaten, Audiopegel-Korrektur, Modell registrieren,
Agenten-Task-Lifecycle, Überlappung beheben.

Zwei Aufgaben injizieren absichtlich einen fehlerhaften ersten Versuch
(T09, T12), damit Verifikationsstrategien messbar sind.

## Ausführen

```bash
PYTHONPATH=scripts .venv/Scripts/python.exe -m gym.runner --strategy verified
PYTHONPATH=scripts .venv/Scripts/python.exe -m gym.runner --strategy direct
```

Ergebnis: `training/reports/session_*.json` und Demonstrationen in
`training/datasets/raw/session_*.jsonl`.

## Champion-Challenger

```bash
PYTHONPATH=scripts .venv/Scripts/python.exe -m gym.improve
```

Vergleicht `direct` (ein Versuch) mit `verified` (Verifikation + Reparatur),
baut das validierte Dataset und übernimmt den Challenger nur bei erfüllten
Kriterien:

- Erfolgsrate ≥ Champion + 0,05
- keine Familien-Regression
- durchschnittliche Versuche ≤ Champion + 0,5

Promotion und Rollback werden in `training/models/audit.jsonl` protokolliert.
Der Champion ist eine **Konfiguration**, kein Modellgewicht.

## Dataset

`training/datasets/registry.json` weist Splits und Prüfsummen aus.
Split-Regel: `sha256(task_id)[:8] % 10` → 60 % train, 20 % val, 20 % holdout.
Exakte und normalisierte Duplikate werden abgelehnt; eine Task-ID darf nur in
einem Split vorkommen.

## Grenzen

Es wurde **kein Fine-Tuning von Modellgewichten** durchgeführt. Die Pipeline
erzeugt valide Trainingsdaten und Trainingskonfigurationen; auf der
Zielhardware (Intel Iris Xe, 16 GB) ist echtes LoRA-Training nicht praktikabel.
