"""Evaluate agent contracts and the integrated MAS without replacing old runs."""

from collections import Counter
from .scenarios import scenarios
from .benchmark import metrics
from ..agents.workflow import Coordinator
from ..agents.contracts import AgentMessage, MAS_VERSION, utc_now
from ..settings import OUT, save_json


def evaluate_mas(backend="offline", limit=None):
    cases = scenarios()[:limit] if limit else scenarios()
    destination = OUT / "evaluation" / "mas_v3" / backend
    engine = Coordinator(backend)
    rows = []
    agent_counts = Counter()
    for case in cases:
        result = engine.run(case["question"], case["profile"])
        for message in result["agent_messages"]:
            AgentMessage.model_validate(message)
            agent_counts[message["status"]] += 1
        row = dict(
            case=case["id"],
            request_id=result["request_id"],
            status=result["status"],
            answer_mode=result.get("answer_mode", "validation"),
            messages=len(result["agent_messages"]),
            cypher_queries=len(result.get("retrieval", {}).get("cypher_queries", [])),
            rules=len(result.get("rule_results", {}).get("flags", [])),
            audit_recorded=bool(result.get("audit", {}).get("recorded")),
            **metrics(case, result),
        )
        rows.append(row)
        save_json(
            destination / (case["id"] + ".json"),
            dict(scenario=case, result=result, metrics=row),
        )
        print(
            case["id"],
            row["status"],
            row["cypher_queries"],
            "Cypher queries",
            flush=True,
        )
    summary = dict(
        system_version=MAS_VERSION,
        created_utc=utc_now(),
        backend=backend,
        graph_store=engine.kg.store,
        cases=len(rows),
        statuses=dict(Counter(row["status"] for row in rows)),
        all_audited=all(row["audit_recorded"] for row in rows),
        agent_statuses=dict(agent_counts),
        cases_results=rows,
    )
    save_json(destination / "summary.json", summary)
    return summary
