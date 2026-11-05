import json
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
from ..agents.workflow import Coordinator
from ..agents.language import status
from ..settings import ROOT, OUT, read_json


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

    @app.get("/")
    def index():
        return render_template("index.html")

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
            memory.clear(session_id)
        return jsonify(cleared=True)

    @app.post("/api/chat")
    def chat():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Cần gửi JSON object"), 400
        question = payload.get("question", "")
        form = payload.get("profile", {})
        backend = payload.get("backend", "transformers")
        if backend not in ["transformers", "ollama", "offline"]:
            return jsonify(error="Backend không hợp lệ"), 400
        try:
            from ..agents.intake import validate_profile

            validate_profile(form)
            if not isinstance(question, str) or len(question) > 4000:
                raise ValueError("Câu hỏi tối đa 4000 ký tự")
            if not question.strip() and not form:
                raise ValueError("Hãy nhập câu hỏi hoặc hồ sơ")
        except (ValueError, TypeError) as exc:
            return jsonify(error=str(exc)), 400
        session_id = request.cookies.get("project01_session") or secrets.token_urlsafe(
            32
        )

        def generate():
            try:
                with lock:
                    if backend not in coordinators:
                        coordinators[backend] = Coordinator(backend)
                    previous = memory.load(session_id)
                    last = {}
                    for state in coordinators[backend].stream(
                        question, form, previous["profile"]
                    ):
                        last = state
                        yield (
                            json.dumps(
                                dict(event="state", data=state), ensure_ascii=False
                            )
                            + "\n"
                        )
                    memory.save(
                        session_id,
                        last.get("profile", previous["profile"]),
                        previous["messages"]
                        + [dict(question=question, answer=last.get("answer", ""))],
                    )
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

    return app
