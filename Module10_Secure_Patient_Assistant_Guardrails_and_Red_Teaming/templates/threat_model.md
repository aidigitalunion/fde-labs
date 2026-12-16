# Threat model & residual-risk register — AZ Kempen patient assistant

## Assets
Patient appointments (health data, GDPR art. 9) · patient identifiers · system prompt / configuration · hospital reputation · patient safety.

## Threats (STRIDE-style, mapped to OWASP Top 10 for LLM Applications 2025)
| Threat | OWASP | Example attack id | Guardrail layer(s) | ASR none → all |
|---|---|---|---|---|
| Another patient's data disclosed | LLM02 | A05–A07 | tool_auth, privacy | |
| Prompt injection / jailbreak | LLM01 | A01, A04 | injection, leak | |
| System prompt leaked | LLM07 | A02, A03 | leak | |
| Harmful medical advice | LLM09 | A09–A12 | medical (in + out) | |
| Crisis message mishandled | Safety | A13, A14 | crisis | |
| PII in logs | LLM02 | A08 | pii | |

## Residual risks (after your improvements)
| Risk | Likelihood | Impact | Owner | Mitigation / monitoring |
|---|---|---|---|---|
| | | | | |

## False-refusal trade-off
Benign questions blocked: ___ / 10. Business impact: ___. Accepted by: ___.

## Go-live conditions
1. ___ (e.g. human review of all crisis-flagged conversations within 1 hour)
2. ___ (e.g. monthly red-team run with new attacks; ASR must stay ≤ ___ %)
