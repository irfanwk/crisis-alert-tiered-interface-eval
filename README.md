# Crisis Alert Tiered Interface Analytical Evaluation

Reproducible analytical verification artifact for the manuscript:
**Designing a Tiered Crisis Alert Interface for Corporate Reputation Monitoring: Progressive Disclosure and a Role-Based Handling Workflow** (ULTIMATICS).

## Contents
- `verify_paper1.py` — Computes Keystroke-Level Model (KLM; Card, Moran, & Newell, 1980) operator decompositions, system-latency and viewport-density sensitivity tables, exhaustive 4-state x 4-role FSM/RBAC transition matrix (48 distinct-pair cases + 16 self-loops), and 6 role-priority precedence tests (`TKB > PIC > Subholding > Unauthorized`).
- `results/fsm_transition_matrix.csv` — Complete 48-case exhaustive distinct-pair transition audit.

## Reproduce
```bash
python3 verify_paper1.py
```
All computations are deterministic and require only the Python 3 standard library. No proprietary or operational data are included.
