import pytest
from diabetes_lab.agents.intake import validate_profile, extract_regex, collect
from diabetes_lab.agents.language import LanguageClient
from diabetes_lab.agents.intake import anchored_proposal


@pytest.mark.parametrize(
    "feature,value",
    [
        ("age", -1),
        ("age", 121),
        ("bmi", 0),
        ("HbA1c_level", 21),
        ("blood_glucose_level", 10),
        ("hypertension", 0.5),
        ("heart_disease", 2),
    ],
)
def test_ranges(feature, value):
    with pytest.raises(ValueError):
        validate_profile({feature: value})


@pytest.mark.parametrize("value", ["NaN", "inf", "-inf", "abc"])
def test_finite(value):
    with pytest.raises(ValueError):
        validate_profile({"age": value})


@pytest.mark.parametrize(
    "profile",
    [
        {"gender": "invalid"},
        {"smoking_history": "sometimes"},
        {"glucose_unit": "g/L"},
        {"glucose_context": "postmeal"},
        {"unknown": 1},
        ["not dict"],
    ],
)
def test_invalid_profile(profile):
    with pytest.raises(ValueError):
        validate_profile(profile)


def test_mmol():
    assert validate_profile({"blood_glucose_level": "7,5", "glucose_unit": "mmol/L"})[
        "blood_glucose_level"
    ] == pytest.approx(135.1365)


def test_bmi():
    assert validate_profile({"height_cm": 160, "weight_kg": 64})["bmi"] == 25


def test_computed_bmi_range():
    with pytest.raises(ValueError):
        validate_profile({"height_cm": 30, "weight_kg": 300})


def test_unstated_llm_fields_are_rejected():
    assert (
        anchored_proposal(
            {"age": 50, "smoking_history": "never"}, "Đánh giá nguy cơ của tôi"
        )
        == {}
    )


def test_gender_other():
    assert validate_profile({"gender": "Other"})["gender"] == "Other"


def test_text():
    p = extract_regex(
        "Tôi nữ 41 tuổi, BMI 26, không tăng huyết áp, không bệnh tim, không hút thuốc, HbA1c 6,7%"
    )
    assert (
        p["HbA1c_level"] == 6.7 and p["hypertension"] == 0 and p["heart_disease"] == 0
    )


def test_priority(full):
    p, missing, _ = collect(
        "Tôi nữ 41 tuổi", {"age": 52}, full, LanguageClient("offline")
    )
    assert p["age"] == 52 and not missing
