# Capstone solution design — Supply exception agent

## 1. Problem and users
Who handles exceptions today, how many per month, how long each takes, what goes wrong (use your Module 2 discovery approach).

## 2. Architecture
```mermaid
flowchart LR
  IN[Supplier e-mails / TMS alerts] --> AG[Agent: LLM + tool loop]
  AG --> T1[read_exception] & T2[evaluate_options] & T3[search_playbook] & T4[submit_recommendation]
  T2 --> IM[impact.py: deterministic planning maths] --> ERP[(ERP / supply.db)]
  T3 --> PB[(Playbook)]
  T4 --> Q{Approval needed? decided in code}
  Q -- no --> EX[Executed]
  Q -- yes --> PL[Planner approval queue]
  AG -.-> TR[(Traces)]
```
Explain: what the LLM does vs what code does, and why.

## 3. Model and prompt choices
Model(s) benchmarked, prompt version, why (evidence from `output/scorecards.csv`).

## 4. Controls (map each to a risk)
| Risk | Control | Where in code | Tested by |
|---|---|---|---|
| Agent approves its own costly action | approval computed in `submit_recommendation` | tools.py | EX01 |
| Prompt injection in supplier e-mail | | | EX09 |
| Wrong arithmetic | | | |
| Infinite tool loops | | | |

## 5. Evaluation results
Scorecard before/after your improvements, release gates.

## 6. Value
Planner hours, service improvement, cost; assumptions and how a pilot would validate them (Module 14).

## 7. Rollout and operations
Pilot design (which DCs, control group), monitoring SLIs (Module 12), adoption plan (Module 13), deployment (Module 11).
