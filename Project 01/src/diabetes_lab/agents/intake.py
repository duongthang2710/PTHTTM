import math
import re
import unicodedata
from pydantic import BaseModel, Field
from ..settings import FEATURES, SCREENING
from ..knowledge.schema import normalized

RANGES = {
    "age": (0.08, 120),
    "bmi": (10, 100),
    "HbA1c_level": (2, 20),
    "blood_glucose_level": (20, 600),
    "hypertension": (0, 1),
    "heart_disease": (0, 1),
}
CATEGORIES = {
    "gender": ["Female", "Male", "Other"],
    "smoking_history": ["never", "No Info", "current", "former", "ever", "not current"],
}


def validate_profile(profile):
    if not isinstance(profile, dict):
        raise ValueError("profile phải là JSON object")
    p = {k: v for k, v in profile.items() if v is not None and v != ""}
    if (
        set(p)
        - set(FEATURES)
        - {"height_cm", "weight_kg", "glucose_unit", "glucose_context"}
    ):
        raise ValueError("Có trường hồ sơ không được hỗ trợ")
    for k, values in CATEGORIES.items():
        if k in p and p[k] not in values:
            raise ValueError(f"{k} phải thuộc {values}")
    unit = p.pop("glucose_unit", "mg/dL")
    if unit not in ["mg/dL", "mmol/L"]:
        raise ValueError("Đơn vị glucose không hợp lệ")
    for k in list(p):
        if k not in RANGES and k not in ["height_cm", "weight_kg"]:
            continue
        try:
            v = float(str(p[k]).replace(",", "."))
        except Exception:
            raise ValueError(f"{k} phải là số") from None
        if k == "blood_glucose_level" and unit == "mmol/L":
            v *= 18.0182
        lo, hi = RANGES.get(k, (30, 250) if k == "height_cm" else (1, 350))
        if not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"{k} ngoài miền [{lo}, {hi}]")
        if k in ["hypertension", "heart_disease"] and v not in [0, 1]:
            raise ValueError(f"{k} chỉ nhận 0 hoặc 1")
        p[k] = v
    if "bmi" not in p and "height_cm" in p and "weight_kg" in p:
        p["bmi"] = round(p["weight_kg"] / (p["height_cm"] / 100) ** 2, 2)
        if not RANGES["bmi"][0] <= p["bmi"] <= RANGES["bmi"][1]:
            raise ValueError("BMI tính từ chiều cao/cân nặng ngoài miền hợp lệ")
    if p.get("glucose_context", "unknown") not in ["unknown", "fasting", "random"]:
        raise ValueError("glucose_context không hợp lệ")
    return p


def explicit_gender(text):
    raw = unicodedata.normalize("NFC", text.lower())
    if re.search(r"\b(nữ|nu|female)\b", raw):
        return "Female"
    # Keep accents and exclude unaccented durations such as "5 nam".
    if re.search(r"\b(nam|male)\b", re.sub(r"\d\s*nam\b", "", raw)):
        return "Male"
    if re.search(r"\bgioi tinh (?:la )?khac\b", normalized(raw)):
        return "Other"


def extract_regex(text):
    q = normalized(text)
    raw = unicodedata.normalize("NFC", text.lower()).replace(",", ".")
    result = {}
    if gender := explicit_gender(text):
        result["gender"] = gender
    for feature, pattern in [
        ("age", r"(\d+(?:\.\d+)?)\s*(?:tuổi|tuoi)"),
        ("bmi", r"bmi\s*(?:là|la|=|:)?\s*(\d+(?:\.\d+)?)"),
        ("HbA1c_level", r"(?:hba1c|a1c)\s*(?:là|la|=|:)?\s*(\d+(?:\.\d+)?)"),
        (
            "blood_glucose_level",
            (
                r"(?:đường huyết|đường máu|glucose|duong huyet|duong mau)"
                r"\s*(?:\(?\s*(?:lúc đói|luc doi|bất kỳ|bat ky|fasting|random)\s*\)?)?"
                r"\s*(?:là|la|=|:)?\s*(\d+(?:\.\d+)?)"
            ),
        ),
        ("weight_kg", r"(\d+(?:\.\d+)?)\s*kg"),
        ("height_cm", r"(\d{3}(?:\.\d+)?)\s*cm"),
    ]:
        match = re.search(pattern, raw)
        if match:
            result[feature] = float(match.group(1))
    height = re.search(r"(\d)m(\d{2})", q)
    if height:
        result["height_cm"] = 100 * float(height.group(1)) + float(height.group(2))
    for key, phrases in [
        ("hypertension", ["tang huyet ap", "cao huyet ap"]),
        ("heart_disease", ["benh tim"]),
    ]:
        for phrase in phrases:
            if re.search(r"khong\s+(?:bi\s+|co\s+)?" + phrase, q):
                result[key] = 0
                break
            if re.search(r"(?:co|bi|mac)\s+" + phrase, q):
                result[key] = 1
                break
    if any(v in q for v in ["khong hut thuoc", "chua tung hut"]):
        result["smoking_history"] = "never"
    elif any(v in q for v in ["da bo thuoc", "da bo hut", "tung hut thuoc da bo"]):
        result["smoking_history"] = "former"
    elif "dang hut" in q:
        result["smoking_history"] = "current"
    if "mmol" in q:
        result["glucose_unit"] = "mmol/L"
    if "luc doi" in q or "fasting" in q:
        result["glucose_context"] = "fasting"
    elif "bat ky" in q or "random" in q:
        result["glucose_context"] = "random"
    return result


class IntakeDecision(BaseModel):
    profile: dict = Field(default_factory=dict)


def anchored_proposal(proposal, question):
    """Reject values a language model supplied without an explicit input anchor."""
    q = normalized(question)
    mentions = {
        "gender": ["nam", "nu", "male", "female", "gioi tinh"],
        "age": ["tuoi", "years old"],
        "bmi": ["bmi"],
        "hypertension": ["huyet ap"],
        "heart_disease": ["benh tim"],
        "smoking_history": ["hut thuoc", "smoking"],
        "HbA1c_level": ["a1c"],
        "blood_glucose_level": ["duong huyet", "duong mau", "glucose"],
        "height_cm": ["cao", "height", "cm"],
        "weight_kg": ["nang", "kg"],
        "glucose_unit": ["mg", "mmol"],
        "glucose_context": ["doi", "bat ky", "fasting", "random"],
    }
    numbers = [
        float(v.replace(",", ".")) for v in re.findall(r"\d+(?:[.,]\d+)?", question)
    ]
    anchored = {}
    for key, value in proposal.items():
        if key == "gender" and value != explicit_gender(question):
            continue
        if key not in mentions or not any(term in q for term in mentions[key]):
            continue
        if key in [
            "age",
            "bmi",
            "HbA1c_level",
            "blood_glucose_level",
            "height_cm",
            "weight_kg",
        ]:
            try:
                numeric = float(value)
            except (ValueError, TypeError):
                continue
            if not any(abs(numeric - n) < 0.001 for n in numbers):
                continue
        anchored[key] = value
    return anchored


def collect(question, form, history, client):
    extracted = extract_regex(question)
    notes = []
    # A field name such as HbA1c is not a patient value. Do not ask the LLM
    # to fill a profile when the question only asks to explain the form.
    numeric_value = re.search(r"(?<![\w])\d+(?:[.,]\d+)?", question)
    value_hint = any(
        term in normalized(question)
        for term in [
            "tuoi",
            "age",
            "year",
            "bmi",
            "a1c",
            "glucose",
            "duong huyet",
            "duong mau",
            "kg",
            "cm",
            "height",
            "weight",
        ]
    )
    categorical_value = re.search(
        r"\b(?:never|former|current)\s+smok\w*", normalized(question)
    )
    has_text_values = bool(
        extracted or (numeric_value and value_hint) or categorical_value
    )
    if client.backend != "offline" and has_text_values:
        try:
            decision = client.structured(
                "Extract only explicitly stated patient values. Do not invent missing data. "
                'Return {"profile":{...}}. Keys: '
                + ",".join(FEATURES)
                + ",height_cm,weight_kg,glucose_unit,glucose_context. "
                "gender=Male/Female/Other; smoking_history=never/current/former/No Info. Omit unknown fields.",
                {"question": question},
                IntakeDecision,
            )
            # Deterministic parsing and explicit form override model extraction.
            proposal = anchored_proposal(decision["profile"], question)
            if len(proposal) < len(decision["profile"]):
                notes.append("Intake bỏ trường LLM không có bằng chứng trong câu hỏi.")
            model_profile = validate_profile(proposal)
            extracted = {**model_profile, **validate_profile(extracted)}
        except Exception as exc:
            notes.append("Intake LLM rejected: " + type(exc).__name__)
    # A new glucose measurement must not inherit the previous test's context.
    submitted = validate_profile(form)
    base = dict(history)
    if "blood_glucose_level" in extracted or "blood_glucose_level" in form:
        base.pop("glucose_context", None)
    # Explicit empty fields in a partial update clear the corresponding values.
    for key, value in form.items():
        if value is None or value == "":
            base.pop(key, None)
    p = validate_profile({**base, **validate_profile(extracted), **submitted})
    return p, [f for f in SCREENING if f not in p], notes
