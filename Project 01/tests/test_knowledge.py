import pytest
from diabetes_lab.knowledge.schema import validate_record, entity_key
from diabetes_lab.knowledge.documents import parse_document


def test_alias():
    assert entity_key("Tiểu đường", "Disease") == entity_key(
        "Đái tháo đường", "Disease"
    )


def test_ontology():
    with pytest.raises(ValueError):
        validate_record(
            dict(
                head="x",
                head_type="Drug",
                relation="HAS_SYMPTOM",
                tail="y",
                tail_type="Symptom",
                evidence="some evidence",
                source_url="https://a.example",
            )
        )


def test_graph_counts(engine):
    kg = engine.kg
    redirects = kg.payload["redirects"]
    assert len(kg.graph) + len(redirects) == 842
    assert len(kg.evidence) == len(kg.by_id) == 1105
    assert set(redirects).isdisjoint(kg.graph)
    assert set(redirects.values()) <= set(kg.graph)
    assert len({(r["head"], r["relation"], r["tail"]) for r in kg.evidence}) == 928


def test_typed_aliases(engine):
    from diabetes_lab.knowledge.entities import resolve

    kg = engine.kg
    for alias in ("Bệnh tiểu đường type 2", "Đái tháo đường týp 2", "Tiểu đường tuýp 2"):
        assert kg.link(alias)[0] == "Disease:dai thao duong tuyp 2"
    assert kg.neighbors("Disease:dai thao duong typ 2") == kg.neighbors("Disease:dai thao duong tuyp 2")
    assert resolve("HbA1c", "Test") == resolve("Định lượng HbA1c", "Test")
    assert resolve("Huyết áp cao", "Disease") != resolve("Huyết áp cao", "RiskFactor")
    assert resolve("Tiểu đường type 1", "Disease") != resolve("Tiểu đường type 2", "Disease")
    assert resolve("Đái tháo đường tuýp 2 nhẹ", "Disease") != resolve("Tiểu đường type 2", "Disease")


def test_graph_api(engine):
    from diabetes_lab.interface.server import create_app

    data = create_app().test_client().get("/api/knowledge-graph").get_json()
    assert {n["id"] for n in data["nodes"]} == set(engine.kg.graph)
    assert {e["id"] for e in data["edges"]} == set(engine.kg.by_id)
    assert all(e["url"] == engine.kg.by_id[e["id"]]["source_url"] for e in data["edges"])
    assert all(not e["text"] for e in data["edges"] if e["archive"])



def test_link(engine):
    assert engine.kg.link("Đái tháo đường tuýp 2")


def test_neighbors(engine):
    assert engine.kg.neighbors("metformin")


def test_search(engine):
    assert engine.kg.search("Triệu chứng tiểu đường tuýp 2")


def test_no_evidence(engine):
    assert not engine.kg.search("xyzqzxvb 918273645")


def test_vector(engine):
    assert engine.kg.search("Phòng ngừa tiểu đường", graph=False)


def test_threshold(engine, full):
    assert any(t["meets"] for t in engine.kg.thresholds(full))


def test_unknown_glucose(engine):
    assert not engine.kg.thresholds({"blood_glucose_level": 150})


def test_feature(engine):
    assert engine.kg.explain_feature("bmi")


def test_subgraph(engine):
    d = engine.kg.evidence[0]
    assert engine.kg.subgraph([d["id"]])["edges"]


def test_html(tmp_path):
    p = tmp_path / "sample.html"
    p.write_text(
        "<article><h1>Demo</h1><p>"
        + ("Nội dung minh họa để kiểm tra bộ đọc tài liệu. " * 4)
        + "</p><h2>Liều dùng</h2><p>Không nhập phần này.</p></article>",
        encoding="utf-8",
    )
    chunks = parse_document(p)
    assert len(chunks) == 1 and "Không nhập" not in chunks[0]["text"]
