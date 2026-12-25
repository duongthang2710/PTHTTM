import csv
from unittest.mock import Mock

import pytest

from diabetes_lab.agents.grounding import (
    candidates,
    select_grounded,
    supported_sentence,
)
from diabetes_lab.knowledge.focus import query_focus
from diabetes_lab.settings import REPORT


@pytest.mark.parametrize(
    "question,relation",
    [
        ("Triệu chứng tiểu đường tuýp 2 là gì?", "HAS_SYMPTOM"),
        ("Dấu hiệu đái tháo đường type 2", "HAS_SYMPTOM"),
        ("Metformin có tác dụng phụ gì?", "HAS_SIDE_EFFECT"),
        ("Metformin chống chỉ định khi nào?", "CONTRAINDICATED_IN"),
        ("Cách phòng tránh tiểu đường?", "PREVENTED_BY"),
        ("Hút thuốc liên quan đến tiểu đường như thế nào?", "HAS_RISK_FACTOR"),
        ("Biến chứng mắt của tiểu đường là gì?", "HAS_COMPLICATION"),
    ],
)
def test_focus_restricts_results(engine, question, relation):
    rows = engine.kg.search(question)
    assert rows and all(d["relation"] == relation for d in rows)
    if "Metformin" in question:
        assert all(d["head"] == "Drug:metformin" for d in rows)
    if "2" in question:
        assert all("tuyp 1" not in d["head"] for d in rows)
    assert candidates(rows)


@pytest.mark.parametrize(
    "question",
    [
        "Kết quả bóng đá Tây Ban Nha hôm qua thế nào?",
        "Thuốc XYZ987 có tác dụng phụ nào?",
    ],
)
def test_unsupported_queries_abstain(engine, question):
    r = engine.run(question)
    assert not r.get("evidence") and r["answer_mode"] == "abstain"
    assert "[EV" not in r["answer"]


def test_no_fuzzy_substitution_for_unknown_drug():
    focus = query_focus("Gliflozin XYZ có tác dụng phụ gì?", {"dapagliflozin"})
    assert not focus.subject and focus.topic == "drug"


@pytest.mark.parametrize(
    "output",
    [
        '{"select":[0]}',
        '{"select":[-1]}',
        '{"select":[true]}',
        '{"select":[2]}',
        '{"select":[1],"answer":"ignored"}',
        '{"select":[]}',
        "not json",
    ],
)
def test_llm_cannot_invent_evidence(output):
    client = Mock()
    client.complete.return_value = output
    record = {"id": "EV12", "text": "text"}
    text, issues = select_grounded(client, "question", [(record, "[EV12] text")], [])
    assert not text and "invalid evidence selection" in issues


def test_selection_preserves_order_and_citations():
    client = Mock()
    client.complete.return_value = '{"select":[2,1,2]}'
    choices = [({}, "[EV01] first."), ({}, "[EV02] second."), ({}, "[EV03] third.")]
    text, issues = select_grounded(client, "question", choices, [])
    assert text == "[EV02] second.\n\n[EV01] first." and not issues


def test_dose_is_filtered_before_selection():
    d = {
        "id": "EVa",
        "relation": "HAS_SIDE_EFFECT",
        "title": "Tác dụng phụ",
        "head_name": "Metformin",
        "text": "Uống 500 mg thuốc.",
    }
    assert not supported_sentence(d)


def test_review_rows_match_original_sample():
    def read(name):
        with (REPORT / name).open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    rows = read("kg_precision_review_ai.csv")
    original = read("kg_precision_review.csv")
    assert len(rows) == len(original) == len({d["id"] for d in rows}) == 50
    for d, ref in zip(rows, original, strict=True):
        assert all(
            d[key] == ref[key] for key in ref if key not in ("correct", "reason")
        )
        assert (
            d["correct"] in ("0", "1")
            and d["reason"]
            and d["reviewer"].startswith("AI")
        )
