import csv
import re
from unittest.mock import Mock

import pytest

from diabetes_lab.agents.critic import inspect_draft
from diabetes_lab.agents.grounding import candidates, supported_sentence
from diabetes_lab.knowledge.focus import query_focus
from diabetes_lab.settings import OUT, REPORT, read_json


@pytest.mark.parametrize("accepted", [True, False])
def test_retry_checks_each_selected_line_against_its_own_source(
    engine, monkeypatch, accepted
):
    docs = [engine.kg.by_id[eid] for eid in ("EVf389a6432e", "EV28a666295b")]
    draft = "\n\n".join(supported_sentence(d) for d in docs)
    state = {
        "draft": draft,
        "question": "Tiểu đường type 2 có những dấu hiệu nào?",
        "rounds": 2,
        "agent_messages": [],
        "request_id": "test",
        "answer_mode": "llm_selection",
        "evidence": docs,
    }
    judge = Mock(side_effect=[{"supported": True}, {"supported": accepted}])
    monkeypatch.setattr(engine.client, "backend", "ollama")
    monkeypatch.setattr(engine.client, "structured", judge)
    result = engine.critic(state)
    assert judge.call_count == 2
    for call, doc in zip(judge.call_args_list, docs, strict=True):
        payload = call.args[1]
        assert payload["answer"] == supported_sentence(doc)
        assert [item["excerpt"] for item in payload["evidence"]] == [doc["text"]]
    assert result["answer_mode"] == (
        "llm_selection" if accepted else "extractive_fallback"
    )


def test_five_corrections_preserve_attribution(engine):
    expected = {
        "EVc75bd345a5": (
            "OBSERVED_AT",
            "Khoảng đường huyết thường gặp khi có triệu chứng",
        ),
        "EV5680f5d088": ("HAS_MONITORING_THRESHOLD", "Đường huyết sau ăn"),
        "EV968c87ca6c": ("IS_A", "Bệnh tim mạch"),
        "EVa5ec87a746": ("ASSOCIATED_WITH", "Béo phì"),
        "EV8c67999570": ("AFFECTS_RECEPTOR", "Thụ thể insulin"),
    }
    with (REPORT / "kg_precision_review_ai_round2.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        old = {r["id"]: r for r in csv.DictReader(f) if r["correct"] == "0"}
    assert old.keys() == expected.keys()
    for eid, pair in expected.items():
        r = engine.kg.by_id[eid]
        assert (r["relation"], r["tail_name"]) == pair
        assert all(old[eid][k] == r[k] for k in ("source_url", "text", "title"))
    assert engine.kg.by_id["EV968c87ca6c"]["head_name"] == "Bệnh van tim"
    assert engine.kg.by_id["EVa5ec87a746"]["head_name"] == "Kháng insulin"
    assert not old.keys() & {
        r["id"] for r in read_json(OUT / "knowledge/thresholds.json")
    }


def test_random_measurement_alone_is_not_a_clinical_match(engine):
    checks = engine.kg.thresholds(
        {"blood_glucose_level": 240, "glucose_context": "random"}
    )
    assert any(row["numeric_match"] for row in checks)
    assert all(row["requires_clinical_context"] and not row["meets"] for row in checks)


@pytest.mark.parametrize(
    "question,term",
    [
        ("Tương tác giữa Dorocron và rượu được ghi thế nào?", "vì tăng"),
        ("Dorocron MR tương tác với miconazol thế nào?", "gel bôi miệng"),
        ("Có tương tác giữa dapagliflozin và lithi không?", "bài tiết"),
        ("Nhiễm trùng có phải tác dụng phụ của dapagliflozin không?", "nhiễm trùng"),
        ("Tác dụng phụ của metformin liên quan đến vitamin B 12?", "vitamin b 12"),
        ("Thần kinh bị ảnh hưởng thế nào trong biến chứng đái tháo đường?", "tê"),
        ("Điện tâm đồ trong chẩn đoán bệnh tim mạch dùng để làm gì?", "tín hiệu điện"),
    ],
)
def test_explains_subject_and_effect(engine, question, term):
    hits = engine.kg.search(question)
    replies = candidates(hits, question)
    assert replies and any(term in line.lower() for _, line in replies)
    for record, line in replies:
        assert not inspect_draft(line, [record], {}, [])


@pytest.mark.parametrize(
    "question,head",
    [
        ("Hạ đường huyết có những dấu hiệu nào?", "Disease:ha duong huyet"),
        ("Tụt đường huyết có triệu chứng gì?", "Disease:ha duong huyet"),
        (
            "Lười vận động làm tăng nguy cơ bệnh tim mạch không?",
            "Disease:benh tim mach",
        ),
    ],
)
def test_no_disease_mixing(engine, question, head):
    docs = engine.kg.search(question)
    assert docs and {d["head"] for d in docs} == {head}


@pytest.mark.parametrize("food", ["dầu ô liu", "hạnh nhân", "dầu hướng dương"])
def test_prefers_named_food_over_sibling_edge(engine, food):
    docs = engine.kg.search(
        f"Trong chế độ ăn tiểu đường tuýp 2 có đề cập {food} không?"
    )
    assert docs and docs[0]["tail_name"].lower() == food


@pytest.mark.parametrize("eid", ["EV2874bee5cd", "EV4d25119906"])
def test_adverse_observation_keeps_effect_but_no_dose(engine, eid):
    record = engine.kg.by_id[eid]
    line = supported_sentence(record)
    assert (
        line
        and "nhiễm trùng" in line
        and eid in line
        and not re.search(r"\d+\s*mg", line)
    )
    assert "10 mg" in record["text"]
    for text in (
        "Uống dapagliflozin 10 mg.",
        "Không có nhiễm trùng được ghi nhận ở nhóm dùng dapagliflozin 10 mg.",
    ):
        assert (
            supported_sentence({**record, "text": text, "tail_name": "Nhiễm trùng"})
            is None
        )


def test_no_historical_or_unknown_drug_substitution(engine):
    assert not engine.kg.search("Thuốc troglitazone điều trị bệnh tiểu đường?")
    assert not engine.kg.search("Dorocron có tương tác với thuốc lạ không?")
    for d in engine.kg.evidence:
        if "troglitazone" in d["text"].lower():
            assert supported_sentence(d) is None
    focus = query_focus("Tác dụng phụ trên da của gliclazide là gì?", engine.kg.drugs)
    assert all(
        focus.bonus(d) is None
        for d in engine.kg.evidence
        if d["head"] != "Drug:gliclazide"
    )
