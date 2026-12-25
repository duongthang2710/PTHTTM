import csv
from collections import Counter

import pytest

from diabetes_lab.agents.grounding import candidates
from diabetes_lab.knowledge.cleanup import review
from diabetes_lab.knowledge.schema import validate_record
from diabetes_lab.settings import DATA, OUT, REPORT, read_json


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_full_review_accounting(engine):
    folder = OUT / "knowledge"
    audit = csv_rows(folder / "cleanup_audit.csv")
    stats = read_json(folder / "stats.json")
    decisions = read_json(DATA / "processed/kg_corrections.json")
    removed = {r["id"] for r in read_json(folder / "quarantined.json")}
    active = engine.kg.by_id
    assert len(audit) == stats["reviewed"] >= 1197
    assert len({r["id"] for r in audit}) == len(audit)
    assert not removed.intersection(active)
    assert len(removed) == stats["quarantined"]
    assert len(active) == stats["evidence"] == stats["relations"]
    assert set(decisions) == {r["id"] for r in audit if r["status"] != "kept"}
    for row in audit:
        eid = row["id"]
        if eid in removed:
            assert row["status"] == "quarantined" and row["reason"]
            continue
        r = active[eid]
        assert all(
            row[k] == r[k] for k in ("head", "relation", "tail", "text", "source_url")
        )
        assert r["head"] != r["tail"]
        assert engine.kg.graph[r["head"]][r["tail"]][eid]["relation"] == r["relation"]
        validate_record(
            {
                "head": r["head_name"],
                "tail": r["tail_name"],
                "head_type": r["head"].split(":")[0],
                "tail_type": r["tail"].split(":")[0],
                "relation": r["relation"],
                "evidence": r["text"],
                "source_url": r["source_url"],
            }
        )
    assert all(
        r["id"] in active and r["relation"] == "DIAGNOSED_BY"
        for r in read_json(folder / "thresholds.json")
    )
    assert engine.kg.index["word_matrix"].shape[0] == len(active)
    if "dense" in engine.kg.index:
        assert engine.kg.index["dense"].shape == (len(active), 384)


def test_original_eight(engine):
    expected = {
        "EV912f0eb36c": ("HAS_DIETARY_CONTEXT", "Lifestyle:ca moi"),
        "EVfcfae49ef9": (
            "HAS_DIETARY_CONTEXT",
            "Lifestyle:nen an ca it nhat 3 lan tuan",
        ),
        "EV87f666b37b": (
            "HAS_DIETARY_GOAL",
            "Lifestyle:khong lam gia tang nguy co roi loan chuyen hoa lipid mau",
        ),
        "EVc435a8bab1": ("TREATED_BY", "Lifestyle:thay doi thoi quen an uong"),
        "EV962d2e78eb": ("AFFECTS_TEST_RESULT", "Test:hba1c"),
        "EV2d9669ec85": ("AFFECTS_TEST_RESULT", "Test:hba1c"),
        "EV778cd1b511": ("MONITORED_BY", "Test:kiem tra duong huyet dinh ky"),
        "EV11245913bf": ("INTERACTS_WITH", "Drug:danazol"),
    }
    sample = csv_rows(REPORT / "kg_precision_review_ai.csv")
    assert set(expected) == {r["id"] for r in sample if r["correct"] == "0"}
    for eid, pair in expected.items():
        d = engine.kg.by_id[eid]
        assert (d["relation"], d["tail"]) == pair
        assert candidates([d])
    assert engine.kg.by_id["EV11245913bf"]["head"] == "Drug:dorocron mr 30mg"


@pytest.mark.parametrize(
    "query,relation,term",
    [
        ("Cắt lách có ảnh hưởng đến HbA1c không?", "AFFECTS_TEST_RESULT", "cắt lách"),
        ("Chế độ ăn tim mạch có nhắc đến cá mòi?", "HAS_DIETARY_CONTEXT", "cá mòi"),
        ("Dorocron tương tác với danazol không?", "INTERACTS_WITH", "danazol"),
        (
            "Mục tiêu chế độ ăn tiểu đường là gì?",
            "HAS_DIETARY_GOAL",
            "không làm gia tăng",
        ),
        ("Theo dõi đường huyết khi phòng ngừa tiểu đường?", "MONITORED_BY", "kiểm tra"),
        ("Hút thuốc có điều trị được bệnh tim mạch?", "HAS_RISK_FACTOR", "hút thuốc"),
    ],
)
def test_cleaned_answers(engine, query, relation, term):
    rows = engine.kg.search(query)
    assert rows and all(r["relation"] == relation for r in rows)
    assert term in candidates(rows)[0][1].lower()


def test_no_substitution(engine):
    assert not engine.kg.search("Dorocron có tương tác với XYZ987 không?")


def test_reject_stale_or_modified_source():
    row = {
        "head": "a",
        "head_type": "Disease",
        "relation": "TREATED_BY",
        "tail": "b",
        "tail_type": "Drug",
        "evidence": "source text",
        "source_url": "https://example.org",
    }
    decision = {
        "reason": "test",
        "original": ["Disease:a", "TREATED_BY", "Drug:b"],
        "changes": {"evidence": "new"},
    }
    with pytest.raises(ValueError, match="provenance"):
        review("EV1", row, {"EV1": decision})
    with pytest.raises(ValueError, match="Stale"):
        review("EV1", dict(row, tail="c"), {"EV1": decision})


def test_neo4j_no_old_or_duplicate_edges(engine):
    if engine.kg.store != "neo4j":
        pytest.skip("Neo4j integration")
    import os

    from diabetes_lab.knowledge.neo4j_store import connection

    with connection() as driver:
        expected = Counter(
            (r["id"], r["head"], r["relation"], r["tail"]) for r in engine.kg.evidence
        )
        for q in [
            "MATCH (h:Project01Entity)-[r]->(t:Project01Entity) WHERE r.evidence_id IS NOT NULL RETURN r.evidence_id,h.id,type(r),t.id",
            "MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity) RETURN e.id,h.id,e.relation,t.id",
            "MATCH (e:Project01Evidence) RETURN e.id,e.head,e.relation,e.tail",
        ]:
            result = driver.execute_query(
                q, database_=os.getenv("NEO4J_DATABASE", "neo4j"), routing_="r"
            )
            assert Counter(tuple(r.values()) for r in result.records) == expected
