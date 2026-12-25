"""Same tool registry used by collaborating roles and single-agent baseline."""


def create_registry(models, knowledge, profile, strategy="selected"):
    return {
        "predict_risk": dict(
            description="Predict diabetes label for the current validated profile. arguments={}",
            call=lambda: models.predict(profile, strategy=strategy),
        ),
        "explain_risk": dict(
            description="SHAP feature contributions for raw XGBoost. arguments={}",
            call=lambda: models.explain(profile),
        ),
        "what_if": dict(
            description='Sensitivity test. arguments={"changes":{"bmi":25}}; not causal.',
            call=lambda changes: models.what_if(profile, changes, strategy=strategy),
        ),
        "search_evidence": dict(
            description='Search evidence. arguments={"query":"Vietnamese question","graph":true}',
            call=lambda query, graph=True: knowledge.search(query, graph=graph),
        ),
        "link_entities": dict(
            description='Resolve entity IDs. arguments={"query":"text"}',
            call=lambda query: knowledge.link(query),
        ),
        "graph_neighbors": dict(
            description='Get graph neighbors. arguments={"entity":"name or ID","relation":null}',
            call=lambda entity, relation=None: knowledge.neighbors(entity, relation),
        ),
        "compare_tests": dict(
            description="Compare explicit lab context to sourced thresholds. arguments={}",
            call=lambda: knowledge.thresholds(profile),
        ),
        "drug_info": dict(
            description='Look up sourced drug information, not dosage. arguments={"name":"metformin"}',
            call=lambda name: knowledge.neighbors(name, limit=12),
        ),
        "explain_feature": dict(
            description='Retrieve knowledge related to dataset feature. arguments={"feature":"bmi"}',
            call=lambda feature: knowledge.explain_feature(feature),
        ),
    }
