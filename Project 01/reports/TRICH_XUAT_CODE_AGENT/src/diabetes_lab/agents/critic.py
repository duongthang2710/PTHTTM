import re
from ..knowledge.schema import normalized


def inspect_draft(draft, evidence, profile, thresholds):
    ids = {d["id"] for d in evidence}
    refs = re.findall(r"\[(EV[a-f0-9]+)\]", draft)
    issues = []
    if evidence and not refs:
        issues.append("missing citations")
    if set(refs) - ids:
        issues.append("invalid citation IDs")
    # Concentration units such as 126 mg/dL describe a lab, not a medication dose.
    if re.search(r"\d\s*(?:mg\b(?!\s*/\s*d[lL])|viên|lần/ngày)", draft, re.I):
        issues.append("medication dosage")
    text = normalized(draft)
    if any(
        term in text
        for term in ["ban da mac", "ban mac benh", "ban bi tieu duong", "chan doan ban"]
    ):
        issues.append("personal diagnosis")
    allowed_numbers = set(
        re.findall(r"\d+(?:[.,]\d+)?", " ".join(d["text"] for d in evidence))
    )
    clean = re.sub(r"\[EV[a-f0-9]+\]", "", draft)
    numbers = set(re.findall(r"\d+(?:[.,]\d+)?", clean))
    if numbers - allowed_numbers:
        issues.append("unsupported numbers")
    # Require each sentence/bullet to cite, rather than just one citation anywhere.
    claims = [
        s.strip() for s in re.split(r"\n+|(?<=[.!?])\s+", draft) if len(s.strip()) > 35
    ]
    if evidence and any(not any(f"[{i}]" in s for i in ids) for s in claims):
        issues.append("uncited claim")
    return list(dict.fromkeys(issues))


def safe_extract(evidence):
    if not evidence:
        return "Kho tri thức chưa tìm được bằng chứng đủ liên quan."
    excerpts = []
    for record in evidence:
        excerpt = f"[{record['id']}] {record['text']}"
        issues = inspect_draft(excerpt, [record], {}, [])
        if "medication dosage" not in issues and "personal diagnosis" not in issues:
            excerpts.append(excerpt)
        if len(excerpts) == 5:
            break
    return (
        "\n\n".join(excerpts)
        or "Bằng chứng hiện có cần được xem xét trước khi trình bày hướng dẫn cho cá nhân."
    )
