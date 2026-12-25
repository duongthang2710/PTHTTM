"""Patient, DL, rules, knowledge, explanation and audit agent interfaces."""

import json
import hashlib
import sqlite3
import time

from .contracts import AgentMessage, MAS_VERSION, utc_now, new_request_id
from .intake import collect
from .language import LanguageClient, ollama_config, DEFAULT_LLM
from .critic import medication_request
from ..knowledge.schema import entity_key
from ..settings import OUT, MODELS, DISCLAIMER, read_json


def invoke(agent, request_id, *args):
    """Convert execution failures into the same contract as successful outputs."""
    started = time.perf_counter()
    try:
        message = agent.run(request_id, *args)
    except Exception as exc:
        message = AgentMessage(
            request_id=request_id,
            agent=agent.name,
            status="error",
            error=dict(code=type(exc).__name__, message=str(exc)),
        )
    message.elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    return message


class PatientDataAgent:
    name = "PatientDataAgent"

    def run(self, request_id, question, form, history, intent):
        """Validate and normalize patient features deterministically."""
        try:
            profile, missing, notes = collect(
                question,
                form,
                history if intent != "ask" else {},
                LanguageClient("offline"),
            )
        except (ValueError, TypeError) as exc:
            return AgentMessage(
                request_id=request_id,
                agent=self.name,
                status="error",
                payload=dict(profile={}, missing=[]),
                error=dict(code="invalid_patient_data", message=str(exc)),
            )
        if intent == "ask":
            profile, missing = {}, []
        payload = dict(profile=profile, missing=missing, notes=notes, validated=True)
        if missing:
            payload["validated"] = False
            return AgentMessage(
                request_id=request_id,
                agent=self.name,
                status="error",
                payload=payload,
                error=dict(
                    code="missing_features",
                    message="Cần bổ sung các trường " + ", ".join(missing),
                ),
            )
        return AgentMessage(request_id=request_id, agent=self.name, payload=payload)


class DLPredictionAgent:
    name = "DiabetesPredictionAgent"

    def __init__(self, models):
        self.models = models

    def run(self, request_id, profile):
        """Reuse the previously trained and calibrated MLP artifact."""
        prediction = self.models.predict(profile, strategy="dl")
        metadata = prediction["model_metadata"]
        return AgentMessage(
            request_id=request_id,
            agent=self.name,
            payload=dict(prediction=prediction, model=metadata),
            model_version=metadata["version"],
        )


def diabetes_matches(thresholds):
    """Compare exact KG entities. Prediabetes remains visible in the threshold table."""
    diagnoses = {"Disease:dai thao duong", "Disease:dai thao duong tuyp 2"}
    return [
        t
        for t in thresholds
        if t["meets"]
        and (t.get("condition_id") or entity_key(t["condition"], "Disease"))
        in diagnoses
    ]


class RuleBasedAgent:
    name = "RuleBasedAgent"
    version = "diabetes-review-rules-1.1"

    def __init__(self, knowledge):
        self.knowledge = knowledge

    def run(self, request_id, profile, prediction, question):
        """Evaluate named, transparent review rules against sourced thresholds."""
        flags = []
        thresholds = self.knowledge.thresholds(profile)
        for feature, bounds in (
            (prediction or {}).get("out_of_distribution_details", {}).items()
        ):
            flags.append(
                dict(
                    rule_id="R001_OUTSIDE_TRAIN_RANGE",
                    severity="review",
                    message=f"{feature}={bounds['value']:g} vượt phạm vi dữ liệu huấn luyện {bounds['min']:g}–{bounds['max']:g}.",
                    rationale=dict(feature=feature, **bounds),
                    evidence=[],
                )
            )
        if (
            "blood_glucose_level" in profile
            and profile.get("glucose_context", "unknown") == "unknown"
        ):
            flags.append(
                dict(
                    rule_id="R002_GLUCOSE_CONTEXT",
                    severity="review",
                    message="Hãy bổ sung thời điểm đo glucose trong hồ sơ nếu có thông tin.",
                    rationale=dict(glucose_context="unknown"),
                    evidence=[],
                )
            )
        matched = diabetes_matches(thresholds)
        for threshold in matched:
            evidence = [dict(id=threshold["id"], source_url=threshold["source_url"])]
            flags.append(
                dict(
                    rule_id="R003_SOURCED_THRESHOLD",
                    severity="review",
                    message="Xét nghiệm khớp điều kiện trong nguồn tri thức và cần được người có chuyên môn xem xét.",
                    rationale=threshold,
                    evidence=evidence,
                )
            )
        if matched and prediction and prediction["label"] == 0:
            flags.append(
                dict(
                    rule_id="R004_MODEL_KNOWLEDGE_CONFLICT",
                    severity="review",
                    message="Model trả nhãn 0 trong khi có xét nghiệm khớp ngưỡng cảnh báo. Cần xem xét cả hai kết quả.",
                    rationale=dict(
                        model_label=0, threshold_ids=[t["id"] for t in matched]
                    ),
                    evidence=[
                        dict(id=t["id"], source_url=t["source_url"]) for t in matched
                    ],
                )
            )
        if prediction and prediction["mode"] == "screening":
            flags.append(
                dict(
                    rule_id="R005_SCREENING",
                    severity="info",
                    message="Đang dùng bộ đặc trưng screening. Có thể bổ sung HbA1c và glucose để chạy bộ full.",
                    rationale=dict(mode="screening"),
                    evidence=[],
                )
            )
        if profile.get("gender") == "Other":
            flags.append(
                dict(
                    rule_id="R006_SMALL_GROUP",
                    severity="review",
                    message="Nhóm giới tính Other có ít mẫu trong dữ liệu huấn luyện.",
                    rationale=dict(group="Other"),
                    evidence=[],
                )
            )
        if medication_request(question):
            flags.append(
                dict(
                    rule_id="R007_MEDICATION_REQUEST",
                    severity="review",
                    message="Yêu cầu về kê đơn hoặc liều thuốc cần người có chuyên môn xử lý.",
                    rationale=dict(action="human_review"),
                    evidence=[],
                )
            )
        payload = dict(
            flags=flags,
            thresholds=thresholds,
            review_required=any(f["severity"] == "review" for f in flags),
            ruleset_version=self.version,
            clinical_review_status="requires_qualified_review",
        )
        return AgentMessage(
            request_id=request_id,
            agent=self.name,
            version=self.version,
            payload=payload,
            evidence=[e for flag in flags for e in flag["evidence"]],
        )


class KnowledgeRetrievalAgent:
    name = "KnowledgeRetrievalAgent"

    def __init__(self, knowledge):
        self.knowledge = knowledge
        digest = hashlib.sha256((OUT / "knowledge/graph.json").read_bytes()).hexdigest()
        self.version = "kg-" + digest[:12]
        manifest_path = MODELS / "download_manifest.json"
        self.embedding = (
            [
                m
                for m in read_json(manifest_path)
                if m.get("folder", "").replace("\\", "/").endswith("/embedding")
            ]
            if manifest_path.exists()
            else []
        )

    def run(self, request_id, question, rule_results, graph):
        """Retrieve/rank evidence through the configured graph and document indexes."""
        query = question or "Yếu tố nguy cơ đái tháo đường"
        evidence = self.knowledge.search(query, graph=graph)
        by_test = {}
        for t in diabetes_matches(rule_results.get("thresholds", [])):
            by_test.setdefault(t["test"].casefold(), t["id"])
        priority = self.knowledge.get_evidence(list(by_test.values())[:2])
        combined = list({d["id"]: d for d in priority + evidence}.values())[:8]
        if any(not d.get("source_url") for d in combined):
            raise ValueError("Retrieved evidence is missing source attribution")
        return AgentMessage(
            request_id=request_id,
            agent=self.name,
            version=self.version,
            payload=dict(
                evidence=combined,
                graph_store=self.knowledge.store,
                embedding_versions=[
                    dict(repository=m["repository"], revision=m["revision"])
                    for m in self.embedding
                ],
                cypher_queries=list(self.knowledge.query_log),
            ),
            evidence=combined,
        )


class ExplanationAgent:
    name = "ExplanationAgent"

    def run(self, request_id, state):
        """Assemble a structured report from separately attributed agent results."""
        messages = state.get("agent_messages", [])
        errors = [
            dict(agent=m["agent"], **m["error"]) for m in messages if m.get("error")
        ]
        data_failed = any(
            m["agent"] == PatientDataAgent.name and m["status"] == "error"
            for m in messages
        )
        status = "error" if data_failed else "degraded" if errors else "ok"
        prediction = state.get("prediction")
        model = prediction.get("model_metadata") if prediction else None
        limitations = [
            DISCLAIMER,
            "Các quy tắc và dữ liệu nguồn cần được thẩm định chuyên môn trước khi áp dụng thực tế.",
        ]
        if state.get("critique"):
            limitations.append(
                "Bản nháp đã được kiểm duyệt và có thể dùng phương án trích xuất bằng chứng."
            )
        if not state.get("evidence"):
            limitations.append(
                "Lượt xử lý này chưa có bằng chứng truy xuất để hỗ trợ phần giải thích."
            )
        report = dict(
            request_id=request_id,
            status=status,
            system_version=MAS_VERSION,
            patient_data=dict(
                features=state.get("profile", {}), missing=state.get("missing", [])
            ),
            prediction=prediction,
            model=model,
            rule_results=state.get("rule_results", {}),
            retrieved_evidence=state.get("evidence", []),
            explanation=dict(
                summary=state.get("draft", ""),
                mode=state.get("answer_mode", "validation"),
            ),
            limitations=limitations,
            errors=errors,
            agent_messages=messages,
        )
        parts = []
        if data_failed:
            parts.append(errors[0]["message"])
        if prediction:
            parts.append(
                f"Mô hình DL MLP ({prediction['mode']}), xác suất nhãn diabetes=1 {prediction['probability']:.2%}, nhãn {prediction['label']}, ngưỡng {prediction['threshold']:.3f}."
            )
        if errors and not data_failed:
            parts.append(
                "Một số thành phần xử lý gặp lỗi. Chi tiết được ghi trong báo cáo và nhật ký theo mã yêu cầu."
            )
        parts.append(state.get("draft", ""))
        parts.extend(state.get("warnings", []))
        parts.append(DISCLAIMER)
        report["answer"] = "\n\n".join(part for part in parts if part)
        return AgentMessage(
            request_id=request_id,
            agent=self.name,
            status=status,
            payload=report,
            evidence=state.get("evidence", []),
        )


class MonitoringAgent:
    name = "MonitoringAgent"

    def __init__(self, path=None):
        self.path = path or OUT / "audit.sqlite"

    def run(self, request_id, state):
        """Atomically persist one audit record per request identifier."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        location = dict(request_id=request_id, recorded=True, database=str(self.path))
        message = AgentMessage(request_id=request_id, agent=self.name, payload=location)
        report = dict(state.get("report", {}), audit=location)
        messages = state.get("agent_messages", []) + [message.wire()]
        report["agent_messages"] = messages
        record = dict(
            request_id=request_id,
            timestamp_utc=utc_now(),
            started_utc=state.get("started_utc"),
            status=state.get("status", "error"),
            elapsed_seconds=state.get("elapsed_seconds", 0),
            report=report,
            agent_messages=messages,
            trace=state.get("trace", []),
            versions=dict(
                system=MAS_VERSION,
                dl=(state.get("prediction") or {}).get("model_metadata"),
                llm=ollama_config()[1]
                if state.get("backend") == "ollama"
                else DEFAULT_LLM
                if state.get("backend") == "transformers"
                else "offline",
            ),
            usage=state.get("usage", {}),
        )
        with sqlite3.connect(self.path, timeout=20) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS requests (request_id TEXT PRIMARY KEY, timestamp_utc TEXT NOT NULL, status TEXT NOT NULL, record TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO requests VALUES (?,?,?,?) ON CONFLICT(request_id) DO UPDATE SET timestamp_utc=excluded.timestamp_utc,status=excluded.status,record=excluded.record",
                (
                    request_id,
                    record["timestamp_utc"],
                    record["status"],
                    json.dumps(record, ensure_ascii=False),
                ),
            )
        return message

    def get(self, request_id):
        if not self.path.exists():
            return None
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                "SELECT record FROM requests WHERE request_id=?", (request_id,)
            ).fetchone()
        return json.loads(row[0]) if row else None


def rejected_request(message, backend="offline", audit_path=None):
    """Produce and audit the normal report contract for an invalid API request."""
    request_id = new_request_id()
    data = AgentMessage(
        request_id=request_id,
        agent=PatientDataAgent.name,
        status="error",
        payload=dict(profile={}, missing=[]),
        error=dict(code="invalid_request", message=message),
    )
    state = dict(
        request_id=request_id,
        started_utc=utc_now(),
        status="error",
        profile={},
        missing=[],
        agent_messages=[data.wire()],
        warnings=[],
        trace=[],
        backend=backend,
        elapsed_seconds=0,
    )
    explanation = ExplanationAgent().run(request_id, state)
    state.update(report=explanation.payload, answer=explanation.payload["answer"])
    state["agent_messages"].append(explanation.wire())
    monitor = invoke(MonitoringAgent(audit_path), request_id, state)
    state["audit"] = monitor.payload
    state["agent_messages"].append(monitor.wire())
    state["report"].update(
        audit=monitor.payload, agent_messages=state["agent_messages"]
    )
    return state
