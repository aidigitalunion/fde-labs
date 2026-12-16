# KPI tree — AI replenishment (fill the numbers from output/value_report.md)

```mermaid
flowchart LR
  V[Value: NPV €___] --> B[Benefit €___/yr]
  V --> C[Cost €___/yr + one-off €___]
  B --> M[Recovered margin] --> S[Fewer stock-outs: ___ pts] --> F[Forecast accuracy, order compliance]
  B --> W[Less fresh waste: €___/store/wk] --> F
  B --> H[Ordering hours saved: ___ h/store/wk] --> A[Adoption: % orders accepted as proposed]
  C --> L[Licences] & P[Platform & support] & T[LLM tokens]
```

| Level | KPI | Owner | Source | Frequency | Target |
|---|---|---|---|---|---|
| Value | NPV / cumulative net benefit | CFO | value model | quarterly | |
| Outcome | Fresh waste €/store/week | Fresh category manager | ERP write-offs | weekly | |
| Outcome | Stock-out rate | Supply chain | shelf scans | weekly | |
| Driver | Orders accepted as proposed | Store ops | app logs | weekly | |
| Driver | Forecast accuracy (WAPE) | Data science | model monitoring | weekly | |
| Cost | Run cost per store | IT finance | invoices | monthly | |
