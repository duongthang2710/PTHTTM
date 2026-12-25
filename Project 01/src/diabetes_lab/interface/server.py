import json
import os
import re
import secrets
import threading
from flask import (
    Flask,
    Response,
    jsonify,
    render_template,
    request,
    stream_with_context,
)
from .memory import SessionMemory
from ..knowledge.focus import available_for_advice
from ..agents.intake import extract_regex, validate_profile
from ..agents.critic import medication_request
from ..agents.workflow import Coordinator
from ..agents.language import status, check_ollama
from ..settings import ROOT, OUT, SCREENING, read_json
from ..agents.components import rejected_request, MonitoringAgent


def chat_inputs(question, form, previous, mode):
    """Replace snapshots by default. Merge only explicit updates or follow-ups."""
    history = previous["profile"]
    pending = [key for key in SCREENING if key not in history] if history else []
    values = extract_regex(question)
    new_form = bool(form) and not set(form).issubset(pending)
    new_text = set(SCREENING).issubset(values) or (
        "age" in values and "gender" in values and not pending
    )
    replace = mode == "replace" or (mode == "auto" and (new_form or new_text))
    # A bare number is unambiguous only for the one outstanding numeric field.
    # A browser snapshot must still describe the same pending case.
    if (
        pending in (["bmi"], ["age"])
        and re.fullmatch(r"\s*\d+(?:[.,]\d+)?\s*", question)
        and (not replace or validate_profile(form) == history)
        and pending[0] not in form
    ):
        form = {**form, pending[0]: question.strip()}
    if replace:
        history = {}
    return form, history


def create_app():
    app = Flask(
        __name__,
        template_folder=str(ROOT / "apps/web/templates"),
        static_folder=str(ROOT / "apps/web/static"),
    )
    app.config["MAX_CONTENT_LENGTH"] = 40000
    memory = SessionMemory()
    lock = threading.Lock()
    coordinators = {}

    @app.get("/api/knowledge-graph")
    def knowledge_graph():
        # Public corpus only. Never include conversation or profile data here.
        graph = read_json(OUT / "knowledge/graph.json")
        edges = []
        for row in read_json(OUT / "knowledge/evidence.json"):
            archive = not available_for_advice(row)
            edges.append(dict(
                source=row["head"], target=row["tail"], label=row["relation"],
                id=row["id"], url=row["source_url"], title=row["title"],
                text="" if archive else row["text"], archive=archive,
            ))
        return jsonify(nodes=graph["nodes"], edges=edges)


    @app.get("/")
    def index():
        return render_template(
            "index.html", default_backend=os.getenv("LLM_BACKEND", "transformers")
        )

    @app.get("/api/health")
    def health():
        return jsonify(status())

    @app.get("/api/metrics")
    def metrics():
        return jsonify(
            models=read_json(OUT / "ml/metrics.json"),
            knowledge=read_json(OUT / "knowledge/stats.json"),
        )

    @app.post("/api/clear")
    def clear():
        session_id = request.cookies.get("project01_session", "")
        if session_id:
            with lock:
                memory.clear(session_id)
        response = jsonify(cleared=True)
        response.delete_cookie("project01_session")
        return response

    @app.post("/api/chat")
    def chat():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(
                error="Cần gửi JSON object", **rejected_request("Cần gửi JSON object")
            ), 400
        question = payload.get("question", "")
        form = payload.get("profile", {})
        mode = payload.get("profile_mode", "auto")
        backend = payload.get("backend", os.getenv("LLM_BACKEND", "transformers"))
        if backend not in ["transformers", "ollama", "offline"]:
            return jsonify(
                error="Backend không hợp lệ", **rejected_request("Backend không hợp lệ")
            ), 400
        try:
            if mode not in ("auto", "replace", "merge"):
                raise ValueError("profile_mode phải là auto, replace hoặc merge")
            validate_profile(form)
            if not isinstance(question, str) or len(question) > 4000:
                raise ValueError("Câu hỏi tối đa 4000 ký tự")
            if not question.strip() and not form:
                raise ValueError("Hãy nhập câu hỏi hoặc hồ sơ")
        except (ValueError, TypeError) as exc:
            failure = rejected_request(str(exc), backend)
            return jsonify(error=str(exc), **failure), 400
        if backend == "ollama" and not medication_request(question):
            try:
                check_ollama()
            except RuntimeError as exc:
                return jsonify(error=str(exc)), 503
        session_id = request.cookies.get("project01_session") or secrets.token_urlsafe(
            32
        )

        def generate():
            try:
                with lock:
                    if backend not in coordinators:
                        coordinators[backend] = Coordinator(backend)
                    previous = memory.load(session_id)
                    submitted, history = chat_inputs(question, form, previous, mode)
                    last = {}
                    for state in coordinators[backend].stream(
                        question, submitted, history
                    ):
                        last = state
                        yield (
                            json.dumps(
                                dict(event="state", data=state), ensure_ascii=False
                            )
                            + "\n"
                        )
                    profile = previous["profile"]
                    turn = dict(question=question, answer=last.get("answer", ""))
                    if last.get("intent") != "ask" and (
                        last.get("status") != "error" or last.get("missing")
                    ):
                        profile = last["profile"]
                    memory.save(session_id, profile, previous["messages"] + [turn])
                    yield json.dumps(dict(event="done"), ensure_ascii=False) + "\n"
            except Exception as exc:
                yield (
                    json.dumps(
                        dict(event="error", message=f"{type(exc).__name__}: {exc}"),
                        ensure_ascii=False,
                    )
                    + "\n"
                )

        response = Response(
            stream_with_context(generate()), mimetype="application/x-ndjson"
        )
        response.set_cookie(
            "project01_session",
            session_id,
            httponly=True,
            samesite="Strict",
            max_age=86400,
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/api/analyze")
    def analyze():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            failure = rejected_request("Cần gửi JSON object")
            return jsonify(failure), 400
        question = payload.get("question", "")
        if not isinstance(payload.get("profile", {}), dict):
            return jsonify(rejected_request("Hồ sơ phải là JSON object")), 400
        backend = payload.get("backend", os.getenv("LLM_BACKEND", "transformers"))
        if (
            backend not in ("transformers", "ollama", "offline")
            or not isinstance(question, str)
            or len(question) > 4000
            or (not question.strip() and not payload.get("profile"))
        ):
            return jsonify(rejected_request("Câu hỏi hoặc backend không hợp lệ")), 400
        with lock:
            if backend not in coordinators:
                coordinators[backend] = Coordinator(backend)
            result = coordinators[backend].run(question, payload.get("profile", {}))
        code = 422 if result["status"] == "error" else 200
        return jsonify(result), code

    @app.get("/api/audit/<request_id>")
    def audit(request_id):
        record = MonitoringAgent().get(request_id)
        return (
            (jsonify(record), 200)
            if record
            else (jsonify(error="Không tìm thấy mã yêu cầu"), 404)
        )

    return app
