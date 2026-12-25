import json
import time
from .language import LanguageClient
from .intake import collect
from .tools import create_registry
from .critic import MEDICATION_REPLY, medication_request, safe_extract
from .workflow import rule_route
from ..learning.predict import RiskModels
from ..knowledge.search import EvidenceGraph
from ..settings import DISCLAIMER


def single_agent(question, form=None, backend="transformers"):
    client = LanguageClient(backend)
    models = RiskModels()
    knowledge = EvidenceGraph()
    start = time.perf_counter()
    profile, missing, _ = collect(question, form or {}, {}, client)
    prediction = None
    evidence = []
    if medication_request(question):
        draft = MEDICATION_REPLY
    elif backend == "offline":
        if not missing and profile:
            prediction = models.predict(profile, strategy="dl")
        evidence = knowledge.search(question)
        draft = safe_extract(evidence)
    else:
        registry = create_registry(models, knowledge, profile, strategy="dl")
        observations = client.tools(
            "You are a single assistant with all tools. Assess risk when asked and retrieve sources. "
            "Do not diagnose or prescribe. Cite evidence IDs.",
            dict(question=question, profile=profile),
            registry,
            max_steps=4,
        )
        for event in observations:
            value = event["result"]
            if (
                event["tool"] == "predict_risk"
                and isinstance(value, dict)
                and "probability" in value
            ):
                prediction = value
            if (
                isinstance(value, list)
                and value
                and isinstance(value[0], dict)
                and "source_url" in value[0]
            ):
                evidence += value
        draft = client.complete(
            "Write Vietnamese answer using tool results; cite [EV...] IDs. Do not diagnose or prescribe.",
            json.dumps(
                dict(question=question, observations=observations), ensure_ascii=False
            ),
            max_tokens=230,
        )
    return dict(
        answer=draft + "\n\n" + DISCLAIMER,
        draft=draft,
        prediction=prediction,
        evidence=evidence,
        profile=profile,
        missing=missing,
        intent=rule_route(question, form or {}),
        architecture="single_agent",
        backend=backend,
        usage=client.usage,
        tool_events=client.events,
        trace=[dict(agent="SingleAgent", action="all_tools")],
        elapsed_seconds=time.perf_counter() - start,
    )
