"""The bank's CURRENT approach (simplified): static threshold rules, no reasoning. The benchmark baseline an AI must beat."""


def triage(alert: dict) -> dict:
    txs, hr = alert["transactions"], set(alert["high_risk_countries"])
    typ, ev = [], []
    big = [t["txn_id"] for t in txs if t["amount_eur"] >= 10000]
    cash = [t["txn_id"] for t in txs if t["channel"] == "cash"]
    risky = [t["txn_id"] for t in txs if t["country"] in hr]
    if len(cash) >= 3:
        typ.append("structuring"); ev += cash
    if risky:
        typ.append("high_risk_jurisdiction"); ev += risky
    if big:
        typ.append("rapid_movement"); ev += big     # crude: any large amount is treated as 'velocity'
    disp = "escalate_sar" if typ else "close_false_positive"
    return {"disposition": disp, "typologies": sorted(set(typ)), "risk_score": 8 if typ else 2, "evidence_txn_ids": ev,
            "rationale": "Rule hits: " + (", ".join(typ) or "none"), "schema_errors": [], "latency_ms": 0.1, "usage": {"input_tokens": 0, "output_tokens": 0}}
