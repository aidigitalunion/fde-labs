# Architecture Decision Records — KYC extraction (write 3)

## ADR-001: Model choice for KYC extraction
- **Status:** Proposed / Accepted
- **Context:** (volume, accuracy needed, PEP must never be missed, EU residency, budget)
- **Options considered:** (from your benchmark — at least 2 models)
- **Decision:**
- **Evidence:** (paste the rows from output/model_scorecard.md)
- **Consequences:** (what gets easier / harder)
- **Review trigger:** (e.g. accuracy < 95% on monthly sample, new model release)

## ADR-002: Routing strategy (single model vs small→large)
- **Status:**
- **Context:**
- **Options considered:** always large · always small · small→large on failed checks
- **Decision:**
- **Evidence:** (output/routing_report.md)
- **Consequences:** (which errors are NOT caught by checks? what extra control do you add?)
- **Review trigger:**

## ADR-003: Hosting & human oversight
- **Status:**
- **Context:** (personal data, EU AI Act / AML obligations, bank IT standards)
- **Options considered:** local open-weight on bank infrastructure · cloud AI platform in EU region · external API via gateway
- **Decision:**
- **Human-in-the-loop:** (which fields always need human review? e.g. PEP = true)
- **Consequences:**
- **Review trigger:**
