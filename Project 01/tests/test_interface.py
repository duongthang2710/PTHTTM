import json
from diabetes_lab.interface.memory import SessionMemory
from diabetes_lab.interface.server import create_app


def test_memory_isolation(tmp_path):
    m = SessionMemory(tmp_path / "s.db")
    m.save("a", {"age": 40}, [])
    assert m.load("b")["profile"] == {}


def test_memory_clear(tmp_path):
    m = SessionMemory(tmp_path / "s.db")
    m.save("a", {"age": 40}, [])
    m.clear("a")
    assert not m.load("a")["profile"]


def test_web_index():
    with create_app().test_client() as c:
        assert c.get("/").status_code == 200


def test_web_metrics():
    with create_app().test_client() as c:
        assert len(c.get("/api/metrics").json["models"]) == 8


def test_web_invalid():
    with create_app().test_client() as c:
        for body in [
            [],
            {"profile": {"age": -1}},
            {"backend": "unknown"},
            {"question": None},
            {},
        ]:
            assert c.post("/api/chat", json=body).status_code == 400


def test_stream():
    with create_app().test_client() as c:
        response = c.post(
            "/api/chat",
            json={"question": "Triệu chứng tiểu đường là gì?", "backend": "offline"},
        )
        events = [json.loads(s) for s in response.data.decode().splitlines()]
        assert events[-1]["event"] == "done"
        assert any(e.get("data", {}).get("answer") for e in events)
