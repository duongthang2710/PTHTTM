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
    assert len(engine.kg.graph) > 800 and len(engine.kg.evidence) > 1000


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
