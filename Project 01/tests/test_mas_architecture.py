from unittest.mock import Mock, patch

import pytest

from diabetes_lab.agents.contracts import AgentMessage
from diabetes_lab.agents.workflow import Coordinator, CriticDecision
from diabetes_lab.agents.components import MonitoringAgent
from diabetes_lab.agents.critic import safe_extract
from diabetes_lab.interface.server import create_app
from diabetes_lab.knowledge.search import EvidenceGraph
from diabetes_lab.knowledge.cypher import split_statements
from diabetes_lab.agents.single import single_agent


@pytest.fixture
def mas(tmp_path):
    return Coordinator(
        "offline",
        knowledge=EvidenceGraph(store="local"),
        audit_path=tmp_path / "audit.sqlite",
    )


def test_pdf_roles_and_dl_report(mas, full):
    result = mas.run("Đánh giá và giải thích", full)
    assert result["status"] == "ok"
    assert result["prediction"]["model"] == "mlp"
    assert result["prediction"]["model_metadata"]["version"].startswith("mlp-full-")
    required = {
        "PatientDataAgent",
        "DiabetesPredictionAgent",
        "RuleBasedAgent",
        "KnowledgeRetrievalAgent",
        "CoordinatorAgent",
        "ExplanationAgent",
        "MonitoringAgent",
    }
    assert required <= {message["agent"] for message in result["agent_messages"]}
    for message in result["agent_messages"]:
        assert AgentMessage.model_validate(message).request_id == result["request_id"]
    report = result["report"]
    assert (
        report["prediction"] and report["rule_results"] and report["retrieved_evidence"]
    )
    assert mas.monitoring_agent.get(result["request_id"])["report"]["model"]["sha256"]


def test_invalid_data_stops_before_llm_dl_and_kg(mas):
    mas.client = Mock(backend="ollama")
    with (
        patch.object(mas.dl_agent, "run") as prediction,
        patch.object(mas.kg, "search") as search,
    ):
        result = mas.run("Đánh giá", {"age": -1})
    prediction.assert_not_called()
    search.assert_not_called()
    mas.client.structured.assert_not_called()
    assert result["status"] == "error" and result["report"]["errors"]
    assert mas.monitoring_agent.get(result["request_id"])["status"] == "error"


def test_missing_features_are_explicit_validation_error(mas):
    result = mas.run("Đánh giá nguy cơ", {"age": 40})
    assert result["status"] == "error"
    assert "bmi" in result["missing"]
    assert not result.get("prediction")
    assert all(
        message["agent"] != "KnowledgeRetrievalAgent"
        for message in result["agent_messages"]
    )


def test_knowledge_failure_is_returned_and_audited(mas, full):
    with patch.object(
        mas.kg, "search", side_effect=ConnectionError("Neo4j unavailable")
    ):
        result = mas.run("Đánh giá và giải thích", full)
    assert result["status"] == "degraded"
    assert result["report"]["prediction"]["model"] == "mlp"
    assert not result["report"]["retrieved_evidence"]
    assert any(
        error["agent"] == "KnowledgeRetrievalAgent"
        for error in result["report"]["errors"]
    )
    assert mas.monitoring_agent.get(result["request_id"])["status"] == "degraded"


def test_dl_failure_does_not_fabricate_prediction(mas, full):
    with patch.object(
        mas.dl_agent, "run", side_effect=FileNotFoundError("missing MLP")
    ):
        result = mas.run("Đánh giá và giải thích", full)
    assert result["status"] == "degraded"
    assert result["report"]["prediction"] is None
    assert any(
        error["code"] == "FileNotFoundError" for error in result["report"]["errors"]
    )


def test_rule_flags_keep_source_and_conflict(mas, full):
    result = mas.rule_agent.run(
        "req_rules",
        {**full, "HbA1c_level": 10, "glucose_context": "unknown"},
        {"label": 0, "mode": "full"},
        "Giải thích",
    )
    ids = {flag["rule_id"] for flag in result.payload["flags"]}
    assert {
        "R002_GLUCOSE_CONTEXT",
        "R003_SOURCED_THRESHOLD",
        "R004_MODEL_KNOWLEDGE_CONFLICT",
    } <= ids
    assert result.evidence and all(e["source_url"] for e in result.evidence)


def test_analyze_and_audit_entrypoints(mas, full):
    with (
        patch("diabetes_lab.interface.server.Coordinator", return_value=mas),
        patch(
            "diabetes_lab.interface.server.MonitoringAgent",
            return_value=mas.monitoring_agent,
        ),
    ):
        with create_app().test_client() as client:
            response = client.post(
                "/api/analyze",
                json=dict(question="Đánh giá", profile=full, backend="offline"),
            )
            assert response.status_code == 200
            result = response.json
            assert result["report"]["prediction"]["model"] == "mlp"
            saved = client.get("/api/audit/" + result["request_id"])
            assert (
                saved.status_code == 200
                and saved.json["request_id"] == result["request_id"]
            )
            invalid = client.post(
                "/api/analyze",
                json=dict(question="Đánh giá", profile={"age": 40}, backend="offline"),
            )
            assert invalid.status_code == 422 and invalid.json["report"]["errors"]


def test_cypher_split_preserves_quoted_sources():
    statements = split_statements(
        'RETURN "https://example.org/a;b"; // comment\nRETURN "quote\\";x";'
    )
    assert len(statements) == 2 and "a;b" in statements[0] and ";x" in statements[1]


def test_fallback_does_not_publish_dosage_instruction():
    evidence = [dict(id="EV012345", text="Uống 500 mg hai lần/ngày.")]
    assert "500" not in safe_extract(evidence)


def test_audit_unknown_id_is_empty(tmp_path):
    assert MonitoringAgent(tmp_path / "not_created.sqlite").get("missing") is None


def test_critic_decision_rejects_boolean_text():
    with pytest.raises(ValueError):
        CriticDecision.model_validate({"supported": "true|false", "reason": "invalid"})
    assert (
        CriticDecision.model_validate(
            {"supported": False, "reason": "unsupported"}
        ).supported
        is False
    )


def test_single_agent_baseline_uses_same_dl_model_family(mas, full):
    with patch("diabetes_lab.agents.single.EvidenceGraph", return_value=mas.kg):
        result = single_agent("Đánh giá", full, backend="offline")
    assert result["prediction"]["model"] == "mlp"
