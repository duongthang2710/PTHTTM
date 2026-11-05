from unittest.mock import patch
import pytest
from diabetes_lab.agents.critic import inspect_draft
from diabetes_lab.agents.workflow import rule_route
from diabetes_lab.agents.language import LanguageClient


def test_route():
    assert rule_route("Đánh giá và giải thích", {}) == "both"


def test_general_risk_factors_route():
    assert rule_route("Các yếu tố nguy cơ của bệnh tiểu đường là gì?", {}) == "ask"


def test_ask(engine):
    r = engine.run("Triệu chứng tiểu đường là gì?")
    assert r["intent"] == "ask" and not r.get("prediction")


def test_missing(engine):
    r = engine.run("Đánh giá nguy cơ", {"age": 30})
    assert r["missing"] and not r.get("prediction")


def test_risk_trace(engine, full):
    r = engine.run("Đánh giá và giải thích", full)
    assert all(
        n in [t["agent"] for t in r["trace"]]
        for n in [
            "Supervisor",
            "Intake",
            "Risk",
            "Knowledge",
            "Advisor",
            "Critic",
            "Finalize",
        ]
    )


def test_lab_loop(engine, full):
    p = {
        k: v for k, v in full.items() if k not in ["HbA1c_level", "blood_glucose_level"]
    }
    r = engine.run("Đánh giá", p)
    assert any(t["action"] == "request_labs" for t in r["trace"])


def test_knowledge_loop(engine):
    r = engine.run("xyzqzxvb 918273645")
    assert r["searches"] == 2


def test_reject_citation():
    assert "invalid citation IDs" in inspect_draft("[EV012345] Text", [], {}, [])


def test_reject_dose():
    assert "medication dosage" in inspect_draft("Uống 500 mg thuốc", [], {}, [])


def test_lab_unit_is_not_a_drug_dose():
    assert "medication dosage" not in inspect_draft("Glucose 126 mg/dL", [], {}, [])


def test_reject_diagnosis():
    assert "personal diagnosis" in inspect_draft(
        "Bạn đã mắc bệnh tiểu đường", [], {}, []
    )


def test_reject_number():
    assert "unsupported numbers" in inspect_draft("Con số 9919", [], {}, [])


def test_language_offline():
    with pytest.raises(RuntimeError):
        LanguageClient("offline").complete("x", "y")


def test_tool_unknown():
    client = LanguageClient("offline")
    with patch.object(
        client,
        "structured",
        side_effect=[{"tool": "bad", "arguments": {}}, {"done": True}],
    ):
        result = client.tools("x", {}, {})
        assert result[0]["result"]["error"] == "unknown tool"


def test_tool_exec():
    client = LanguageClient("offline")
    with patch.object(
        client,
        "structured",
        side_effect=[{"tool": "double", "arguments": {"x": 2}}, {"done": True}],
    ):
        result = client.tools(
            "x", {}, dict(double={"description": "double", "call": lambda x: 2 * x})
        )
        assert result[0]["result"] == 4


def test_tool_repairs_protocol():
    client = LanguageClient("offline")
    with patch.object(
        client, "structured", side_effect=[ValueError("invalid JSON"), {"done": True}]
    ):
        result = client.tools("x", {}, {})
        assert result[0]["tool"] == "protocol_error"
        assert client.usage["schema_errors"] == 1


def test_general_question_does_not_require_personal_profile(engine):
    original = engine.client.backend
    engine.client.backend = "transformers"
    try:
        with patch.object(
            engine.client, "structured", return_value={"intent": "assess"}
        ):
            r = engine.supervisor(
                {"question": "Triệu chứng tiểu đường là gì?", "form": {}, "trace": []}
            )
        assert r["intent"] == "ask"
    finally:
        engine.client.backend = original
