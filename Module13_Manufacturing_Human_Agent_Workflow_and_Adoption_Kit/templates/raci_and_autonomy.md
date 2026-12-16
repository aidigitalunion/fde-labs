# RACI and autonomy map — work-order drafting agent

R = Responsible (does it) · A = Accountable (owns the outcome) · C = Consulted · I = Informed. **An AI agent can be R, never A.**

| Activity | Agent | Technician | Shift lead | Maintenance planner | Maintenance manager | EHS (safety) |
|---|---|---|---|---|---|---|
| Draft corrective WO | R | | | | | |
| Approve corrective WO (L2) | | R | A | | | |
| Safety-related WO (L1) | C (advisory) | R | A | | | C |
| Release preventive WO (L3) | R | | | A (audit 20 %) | | |
| Change workflow rules | | C | C | R | A | C |
| Monitor adoption & quality | | | I | R | A | I |

## Autonomy decisions
| Task type | Level | Why this level | Condition to move up a level |
|---|---|---|---|
| Safety-related | L1 | | (never above L1) |
| Production stop (P1) | L2 | | |
| Corrective P2/P3 | L2 | | e.g. rejection < 5 % for 8 weeks on that line |
| Preventive | L3 | | |
