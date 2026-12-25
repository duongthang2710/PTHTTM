"""Curate assertions by original evidence ID without rewriting the source text."""

from .schema import entity_key, normalized, validate_record


def triple(row):
    return [
        entity_key(row["head"], row["head_type"]),
        row["relation"],
        entity_key(row["tail"], row["tail_type"]),
    ]


def flags(row):
    """Review hints only. A keyword alone cannot establish a medical relation."""
    head, rel, tail = triple(row)
    heading = normalized(row.get("heading", ""))
    text = normalized(row["evidence"])
    if head == tail:
        yield "self_loop"
    if rel == "HAS_RISK_FACTOR":
        if "khong lam gia tang" in text or "khong lam tang" in text:
            yield "negated_risk"
        if "anh huong" in heading and "a1c" in heading:
            yield "test_context"
        if tail == "RiskFactor:duong huyet" and "kiem tra" in text:
            yield "monitoring"
    if rel == "CONTRAINDICATED_IN" and "tuong tac" in heading:
        yield "interaction"
    if rel in ("TREATED_BY", "PREVENTED_BY"):
        if any(s in heading for s in ("dinh duong", "che do an", "thuc pham")) or (
            "thoi quen sinh hoat" in heading and " ca " in f" {text} "
        ):
            yield "diet_context"
        if normalized(row["tail"]) in {"hut thuoc", "thoi quen an uong"}:
            yield "missing_action"
    if rel == "DIAGNOSED_BY" and ("thuong xay ra" in text or "cach xu ly" in heading):
        yield "descriptive_value"
    if row.get("props") and rel not in {
        "DIAGNOSED_BY",
        "OBSERVED_AT",
        "HAS_MONITORING_THRESHOLD",
    }:
        yield "threshold_context"


def review(eid, row, decisions):
    before = triple(row)
    decision = decisions.get(eid)
    result, status, reason = row, "kept", ""
    if decision is not None:
        if decision["original"] != before or not decision["reason"].strip():
            raise ValueError(f"Stale or incomplete KG review for {eid}")
        changes, reason = decision["changes"], decision["reason"]
        if changes is None:
            result, status = None, "quarantined"
        else:
            if set(changes) - {"head", "head_type", "relation", "tail", "tail_type"}:
                raise ValueError(f"Cannot modify provenance for {eid}")
            result, status = dict(row, **changes), "corrected"
            validate_record(result)
            if triple(result) == before:
                raise ValueError(f"Empty correction for {eid}")
    after = triple(result) if result else ["", "", ""]
    audit = {
        "id": eid,
        "status": status,
        "reason": reason,
        "old_head": before[0],
        "old_relation": before[1],
        "old_tail": before[2],
        "head": after[0],
        "relation": after[1],
        "tail": after[2],
        "flags_before": "|".join(flags(row)),
        "flags_after": "|".join(flags(result)) if result else "",
        "source_url": row["source_url"],
        "title": row.get("heading", ""),
        "text": row["evidence"],
    }
    return result, audit
