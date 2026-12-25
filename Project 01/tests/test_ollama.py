import io
import json
import urllib.error
from unittest.mock import patch

import pytest

from diabetes_lab.agents import language
from diabetes_lab.interface.server import create_app
from diabetes_lab.agents.workflow import Routing


def response(data):
    return io.BytesIO(json.dumps(data).encode())


def test_config_normalizes_host(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:11434/api/")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:7b")
    assert language.ollama_config() == ("http://127.0.0.1:11434", "qwen2.5:7b")


def test_missing_service_explains_setup():
    with patch.object(
        language.urllib.request, "urlopen", side_effect=urllib.error.URLError("refused")
    ):
        with pytest.raises(RuntimeError, match="ollama serve"):
            language.check_ollama()


def test_missing_model_explains_pull(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:7b")
    with patch.object(
        language.urllib.request,
        "urlopen",
        return_value=response({"models": [{"name": "other:latest"}]}),
    ):
        with pytest.raises(RuntimeError, match="ollama pull qwen2.5:7b"):
            language.check_ollama()


def test_installed_model_ready(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:7b")
    with patch.object(
        language.urllib.request,
        "urlopen",
        return_value=response({"models": [{"name": "qwen2.5:7b"}]}),
    ):
        assert language.check_ollama()["ready"]


def test_cache_separates_ollama_models_and_hosts(monkeypatch, tmp_path):
    monkeypatch.setattr(language, "OUT", tmp_path)
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    client = language.LanguageClient("ollama")
    replies = [
        response({"message": {"content": s}}) for s in ["model A", "model B", "host B"]
    ]
    with patch.object(
        language.urllib.request, "urlopen", side_effect=replies
    ) as request:
        monkeypatch.setenv("OLLAMA_MODEL", "a:latest")
        assert client.complete("system", "question") == "model A"
        assert client.complete("system", "question") == "model A"
        monkeypatch.setenv("OLLAMA_MODEL", "b:latest")
        assert client.complete("system", "question") == "model B"
        monkeypatch.setenv("OLLAMA_HOST", "http://localhost:11435")
        assert client.complete("system", "question") == "host B"
        assert request.call_count == 3
        payload = json.loads(request.call_args.args[0].data)
        assert payload["model"] == "b:latest"
        assert request.call_args.args[0].full_url == "http://localhost:11435/api/chat"


def test_web_reports_unavailable_before_workflow():
    with (
        patch(
            "diabetes_lab.interface.server.check_ollama",
            side_effect=RuntimeError("Hãy mở Ollama"),
        ),
        patch("diabetes_lab.interface.server.Coordinator") as coordinator,
    ):
        with create_app().test_client() as client:
            result = client.post(
                "/api/chat", json={"question": "Xin chào", "backend": "ollama"}
            )
        assert result.status_code == 503
        assert "Ollama" in result.json["error"]
        coordinator.assert_not_called()


@pytest.mark.parametrize("backend", ["transformers", "ollama", "offline"])
def test_web_default_backend_uses_configuration(monkeypatch, backend):
    monkeypatch.setenv("LLM_BACKEND", backend)
    with create_app().test_client() as client:
        html = client.get("/").get_data(as_text=True)
    assert f'value="{backend}" selected' in html


def test_http_error_includes_ollama_detail(monkeypatch):
    error = urllib.error.HTTPError(
        "http://localhost/api/chat",
        404,
        "missing",
        {},
        response({"error": "model missing"}),
    )
    with patch.object(language.urllib.request, "urlopen", side_effect=error):
        client = language.LanguageClient("ollama", cache=False)
        with pytest.raises(RuntimeError, match="model missing"):
            client.complete("s", "u")
        assert client.usage["errors"] == 1


def test_routing_enforced_by_ollama_json_schema():
    reply = response({"message": {"content": '{"intent":"both"}'}})
    with patch.object(
        language.urllib.request, "urlopen", return_value=reply
    ) as request:
        result = language.LanguageClient("ollama", cache=False).structured(
            "Choose intent", {"question": "Đánh giá và giải thích"}, Routing
        )
    assert result == {"intent": "both"}
    body = json.loads(request.call_args.args[0].data)
    assert body["format"]["properties"]["intent"]["enum"] == ["ask", "assess", "both"]


def test_structured_repairs_invalid_enum_once():
    client = language.LanguageClient("ollama", cache=False)
    with patch.object(
        client,
        "complete",
        side_effect=['{"intent":"assess|both"}', '{"intent":"both"}'],
    ) as complete:
        assert client.structured("Choose intent", {}, Routing) == {"intent": "both"}
        assert complete.call_count == 2
        assert "failed validation" in complete.call_args.args[0]


def test_truncated_critic_gets_one_longer_validated_retry():
    from diabetes_lab.agents.workflow import CriticDecision

    client = language.LanguageClient("ollama", cache=False)
    with patch.object(
        client,
        "complete",
        side_effect=[
            '{"supported":true,"reason":"Unfinished',
            '{"supported":false,"reason":"Mismatch"}',
        ],
    ) as complete:
        assert client.structured("Check", {}, CriticDecision, max_tokens=80) == {
            "supported": False,
            "reason": "Mismatch",
        }
        assert [call.args[2] for call in complete.call_args_list] == [80, 160]
        assert all(
            call.kwargs["response_format"] == CriticDecision.model_json_schema()
            for call in complete.call_args_list
        )


def test_structured_retry_is_bounded():
    client = language.LanguageClient("ollama", cache=False)
    with patch.object(
        client, "complete", return_value='{"intent":"assess|both"}'
    ) as complete:
        with pytest.raises(ValueError):
            client.structured("Choose intent", {}, Routing)
        assert complete.call_count == 2


def test_schema_request_does_not_reuse_unconstrained_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(language, "OUT", tmp_path)
    client = language.LanguageClient("ollama")
    replies = [
        response({"message": {"content": text}})
        for text in ['{"intent":"assess|both"}', '{"intent":"both"}']
    ]
    with patch.object(
        language.urllib.request, "urlopen", side_effect=replies
    ) as request:
        assert "assess|both" in client.complete("s", "u")
        assert (
            client.complete("s", "u", response_format=Routing.model_json_schema())
            == '{"intent":"both"}'
        )
        assert request.call_count == 2
