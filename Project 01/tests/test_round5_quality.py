"""Regression coverage from the published round 4 audit, never the final holdout."""

import csv
import re

import pytest

from diabetes_lab.agents.critic import inspect_draft
from diabetes_lab.agents.grounding import candidates, supported_sentence
from diabetes_lab.settings import OUT, REPORT, read_json


def test_round4_corrections(engine):
    with (REPORT / "kg_round5_changes.csv").open(encoding="utf-8-sig", newline="") as f:
        changes = list(csv.DictReader(f))
    assert len({x["id"] for x in changes}) == 9
    for change in changes:
        r = engine.kg.by_id[change["id"]]
        assert all(
            change[k] == r[k]
            for k in ("text", "source_url", "head_name", "relation", "tail_name")
        )
        assert any(
            change["old_" + k] != r[k] for k in ("head_name", "relation", "tail_name")
        )
    for eid in ("EVfb875af321", "EVef01b9d136"):
        assert supported_sentence(engine.kg.by_id[eid]) is None


@pytest.mark.parametrize(
    "number", [2, 3, 4, 6, 7, 9, 10, 11, 12, 14, 16, 17, 19, 20, 26, 29]
)
def test_round4_specific_answers(engine, number):
    folder = OUT / "validation_v3/kg_round4"
    q = (
        read_json(folder / "questions.json")
        + read_json(folder / "extra_questions.json")
    )[number - 1]
    docs = engine.kg.search(q["question"])
    choices = candidates(docs, q["question"])
    assert choices
    record, line = choices[0]
    assert re.search(q["pattern"], line, re.IGNORECASE)
    assert record["source_url"] == q["source_url"]
    assert not inspect_draft(line, [record], {}, [])
    if number == 4:
        assert "nguy cơ" in line and "hạ đường huyết" in line
    if number == 19:
        assert "hematocritg" not in line
    if number == 29:
        assert "Forxiga" in line


def test_no_instruction_hidden_in_multisentence(engine):
    row = engine.kg.by_id["EV0650c38631"]
    assert (
        supported_sentence({**row, "text": row["text"] + " Uống 500 mg thuốc."}) is None
    )
