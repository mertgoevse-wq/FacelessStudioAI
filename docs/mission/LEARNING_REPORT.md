# Learning Report

## Gym

12 Aufgaben, jede mit Reset, Aktion und objektiver Verifikation:

`T01` Projekt, `T02` Spur, `T03` Clip einfügen, `T04` verschieben,
`T05` trimmen, `T06` splitten, `T07` Übergang, `T08` Gain,
`T09` falschen Pegel korrigieren (Fault injiziert), `T10` Modell registrieren,
`T11` Agenten-Task, `T12` Überlappung beheben (Fault injiziert).

## Gemessene Ergebnisse

| Strategie | Erfolg | Versuche/Aufgabe |
|---|---|---|
| direct (1 Versuch) | 10/12 = 83,33 % | 1,0 |
| verified (Verifikation + Reparatur) | 12/12 = 100 % | 1,167 |

Die beiden Fehlschläge von `direct` sind genau die injizierten Faults T09
und T12. `verified` erkennt sie über die Verifikation und korrigiert sie.

## Champion-Challenger

- Entscheidung: angenommen (Erfolgsrate +16,67 Prozentpunkte, keine
  Familien-Regression, Versuche im Rahmen).
- Champion v1 = `verified`, Audit in `training/models/audit.jsonl`.
- Rollback ist implementiert und getestet.

## Dataset

- Roh-Demonstrationen: 40
- Validiert: 28
- Abgelehnt: 12 (10 fehlgeschlagene Verifikationen, 2 Duplikate)
- Splits: 16 train / 3 val / 9 holdout
- Regel: `sha256(task_id)[:8] % 10`, keine Task-ID in zwei Splits.
- Dateien: `training/datasets/{raw,validated,rejected}`, Registry mit
  Prüfsummen.

## Nicht durchgeführt

Kein Fine-Tuning, keine Modellgewichte trainiert, keine Behauptung von
Lernfortschritt jenseits dieser messbaren Task-Erfolge.
