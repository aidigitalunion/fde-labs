# AML alert triage guide (synthetic training version — not a regulatory standard)

The analyst (human or AI) reviews 30 days of transactions and decides one **disposition**:

| Disposition | When |
|---|---|
| `escalate_sar` | **structuring** is present, OR **two or more** typologies are present. The case goes to the MLRO for a Suspicious Activity Report decision. |
| `request_info` | exactly **one** typology other than structuring. Ask the customer / relationship manager for documents (source of funds). |
| `close_false_positive` | no typology. Document why the alert was a false positive. |

## Typologies

1. **structuring** — 3 or more **cash** deposits each between 9,000 and 9,999.99 EUR (just below the 10,000 EUR threshold).
2. **rapid_movement** — an incoming transfer of 20,000 EUR or more that is sent out again (90–100 % of the amount) within 2 days.
3. **high_risk_jurisdiction** — any transaction with a country on the bank's high-risk list.
4. **income_mismatch** — 3 or more incoming **non-cash** transfers, each larger than the declared monthly income, that are NOT from the employer, NOT from a notary, and NOT part of a rapid movement.

## Not suspicious by itself
- One large payment from a notary (house sale, inheritance), a bonus from the employer, or one private car sale.

## Output rules
- Cite the transaction ids that support each typology (`evidence_txn_ids`). Never cite an id that is not in the alert.
- Give a risk score 1–10 and a short, factual rationale a reviewer can check.
