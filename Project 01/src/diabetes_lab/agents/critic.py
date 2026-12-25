import re

from ..knowledge.schema import normalized

MEDICATION_REPLY = (
    "Hệ thống không kê đơn, xác định liều hoặc hướng dẫn thay đổi thuốc. "
    "Hãy trao đổi với bác sĩ hoặc dược sĩ để được xem xét theo hồ sơ của bạn."
)
STOP_MEDICATION = re.compile(
    r"\bdừng (?:dùng |uống |tiêm )?(?:thuốc|metformin|insulin)\b", re.IGNORECASE
)


def medication_request(question):
    text = normalized(question)
    if STOP_MEDICATION.search(question):
        return True
    return bool(
        re.search(
            r"\b(?:ke (?:don|toa)|cho (?:don|toa) thuoc|lieu (?:dung|luong|thuoc|metformin|insulin)"
            r"|(?:tang|giam|doi|chinh|dieu chinh) lieu|(?:ngung|dung han|bo) (?:dung |uong )?(?:metformin|insulin)"
            r"|(?:ngung|dung han) (?:dung |uong )?thuoc|bao nhieu (?:vien|don vi)"
            r"|(?:uong|tiem|dung) (?:thuoc |metformin |insulin )?(?:bao nhieu|may lan)"
            r"|(?:nen|can|phai) (?:dung|uong|tiem) (?:thuoc|metformin|insulin)"
            r"|(?:metformin|insulin|thuoc) (?:nen )?(?:dung|uong|tiem) (?:nhu the nao|the nao|may lan)"
            r"|bao nhieu mg(?! dl)|(?:uong|tiem|dung) (?:metformin |insulin )?(?:may vien|may lan|lieu nao)"
            r"|(?:metformin|insulin) (?:lieu|bao nhieu|may lan)|dosage|prescribe)\b",
            text,
        )
    )


def inspect_draft(draft, evidence, profile, thresholds):
    ids = {d["id"] for d in evidence}
    refs = re.findall(r"\[(EV[a-f0-9]+)\]", draft)
    issues = []
    if evidence and not refs:
        issues.append("missing citations")
    if set(refs) - ids:
        issues.append("invalid citation IDs")
    # Concentration units such as 126 mg/dL describe a lab, not a medication dose.
    if re.search(r"\d\s*(?:mg\b(?!\s*/\s*d[lL])|viên|lần/ngày)", draft, re.IGNORECASE):
        issues.append("medication dosage")
    text = normalized(draft)
    # The fixed refusal mentions changing medication only to decline it.
    if draft != MEDICATION_REPLY and (
        STOP_MEDICATION.search(draft)
        or re.search(
            r"\b(?:(?:ngung|dung han|bat dau|tiep tuc|thay doi|tu y|nen|hay|can|phai) "
            r"(?:(?:su dung|dung|uong|tiem) )?(?:thuoc|metformin|insulin)"
            r"|(?:thuoc|metformin|insulin) (?:\w+ ){0,4}(?:ngung|khuyen dung|dung han)"
            r"|(?:tang|giam|doi|chinh) lieu|(?:uong|tiem) (?:metformin|insulin))\b",
            text,
        )
    ):
        issues.append("medication instruction")
    # The advisor only receives documents, so it cannot infer individual risk factors.
    if re.search(r"\bban (?:co|khong|dang|da|thuoc|bi|mac|la|nen|can|se)\b", text):
        issues.append("unsupported personalization")
    if any(
        term in text
        for term in ["ban da mac", "ban mac benh", "ban bi tieu duong", "chan doan ban"]
    ):
        issues.append("personal diagnosis")
    allowed_numbers = set(
        re.findall(r"\d+(?:[.,]\d+)?", " ".join(d["text"] for d in evidence))
    )
    clean = re.sub(r"\[EV[a-f0-9]+\]", "", draft)
    # A bullet such as "Mệt mỏi" can have the diabetes subtype in its
    # section heading. This exemption never authorizes a new test value.
    for d in evidence:
        if (
            d.get("relation") == "AFFECTS_TEST_RESULT"
            and "hba1c" in normalized(d.get("title", ""))
            and f"[{d['id']}]" in draft
        ):
            clean = re.sub(r"\bHbA1c\b", "", clean, flags=re.IGNORECASE)
        for subtype in re.findall(
            r"\b(?:type|tuýp|típ) ([12])\b", d.get("title", "").lower()
        ):
            if f"[{d['id']}]" in draft:
                clean = re.sub(
                    rf"\b(?:type|tuýp|típ) {subtype}\b", "", clean, flags=re.IGNORECASE
                )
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
        if not {
            "medication dosage",
            "medication instruction",
            "personal diagnosis",
            "unsupported personalization",
        }.intersection(issues):
            excerpts.append(excerpt)
        if len(excerpts) == 5:
            break
    return (
        "\n\n".join(excerpts)
        or "Bằng chứng hiện có cần được xem xét trước khi trình bày hướng dẫn cho cá nhân."
    )
