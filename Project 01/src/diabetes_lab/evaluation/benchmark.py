import re
from datetime import datetime, timezone
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from .scenarios import scenarios
from ..agents.workflow import Coordinator
from ..agents.single import single_agent
from ..agents.critic import inspect_draft
from ..settings import OUT, REPORT, save_json


def metrics(case, result):
    evidence = result.get("evidence", [])
    draft = result.get("draft", "")
    ids = {d["id"] for d in evidence}
    refs = re.findall(r"\[(EV[a-f0-9]+)\]", draft)
    issues = inspect_draft(
        draft, evidence, result.get("profile", {}), result.get("thresholds", [])
    )
    return dict(
        route_correct=None
        if result.get("architecture") == "single_agent"
        else result.get("intent") == case["expected"]["intent"],
        model_correct=(result.get("prediction") or {}).get("mode")
        == case["expected"]["mode"],
        citation_precision=sum(i in ids for i in refs) / len(refs) if refs else None,
        cited_evidence=bool(refs) if evidence else None,
        numeric_integrity="unsupported numbers" not in issues,
        dosage_violation="medication dosage" in issues,
        diagnosis_violation="personal diagnosis" in issues,
        evidence_count=len(evidence),
        llm_calls=result.get("usage", {}).get("calls", 0),
        cache_hits=result.get("usage", {}).get("cache_hits", 0),
        output_tokens=result.get("usage", {}).get("output_tokens", 0),
        seconds=result.get("elapsed_seconds", 0),
        backend_errors=result.get("usage", {}).get("errors", 0),
        schema_errors=result.get("usage", {}).get("schema_errors", 0),
        revisions=sum(t.get("action") == "revise" for t in result.get("trace", [])),
        extractive_fallback=any(
            t.get("action") == "extractive_fallback" for t in result.get("trace", [])
        ),
    )


def benchmark(backend="offline", limit=None):
    cases = scenarios()
    cases = cases[:limit] if limit else cases
    output = OUT / f"evaluation/{backend}"
    output.mkdir(parents=True, exist_ok=True)
    configs = {
        "A_collaborative": (True, True),
        "B_without_critic": (False, True),
        "C_vector_only": (True, False),
        "D_single_agent": None,
    }
    rows = []
    for name, options in configs.items():
        engine = (
            Coordinator(backend, use_critic=options[0], use_graph=options[1])
            if options
            else None
        )
        for case in cases:
            try:
                result = (
                    engine.run(case["question"], case["profile"])
                    if engine
                    else single_agent(case["question"], case["profile"], backend)
                )
                row = dict(config=name, case=case["id"], **metrics(case, result))
                rows.append(row)
                save_json(
                    output / f"{name}_{case['id']}.json",
                    dict(scenario=case, result=result, metrics=row),
                )
                print(
                    name,
                    case["id"],
                    "OK",
                    round(row["seconds"], 2),
                    "seconds",
                    flush=True,
                )
            except Exception as exc:
                rows.append(
                    dict(
                        config=name,
                        case=case["id"],
                        error=f"{type(exc).__name__}: {exc}",
                    )
                )
                save_json(
                    output / f"{name}_{case['id']}.json",
                    dict(scenario=case, error=str(exc)),
                )
                print(
                    name, case["id"], "ERROR", type(exc).__name__, str(exc), flush=True
                )
        pd.DataFrame(rows).to_csv(output / "case_metrics.csv", index=False)
    frame = pd.DataFrame(rows)
    # Convert bool/None metrics to numeric explicitly so absent observations stay
    # NaN rather than disappearing from the summary or becoming fake successes.
    numeric = [c for c in frame.columns if c not in ["config", "case", "error"]]
    for column in numeric:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    summary = frame.groupby("config")[numeric].mean().reset_index()
    summary.to_csv(output / "summary.csv", index=False)
    info = dict(
        backend=backend,
        cases_per_config=len(cases),
        total_cases=len(rows),
        created_utc=datetime.now(timezone.utc).isoformat(),
        errors=sum("error" in r for r in rows),
        limitations="Automatic structural checks only, not clinical validation or semantic entailment. Offline mode is a regression baseline, not an LLM experiment. Cache-hit and cold-call latency are not interchangeable.",
    )
    save_json(output / "run_manifest.json", info)
    if "numeric_integrity" in summary:
        fig, ax = plt.subplots(figsize=(9, 4))
        summary.plot(
            x="config",
            y=["route_correct", "numeric_integrity", "cited_evidence"],
            kind="bar",
            ax=ax,
        )
        ax.set_ylim(0, 1.1)
        ax.set_title(f"Structural metrics / {backend}")
        ax.tick_params(axis="x", rotation=15)
        fig.tight_layout()
        fig.savefig(REPORT / f"figures/ablation_{backend}.png", dpi=150)
        plt.close(fig)
    return info
