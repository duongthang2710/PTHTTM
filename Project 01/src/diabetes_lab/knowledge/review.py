"""Human-label reports; blank labels remain ungraded, never auto-scored by an LLM."""

import pandas as pd
from ..settings import REPORT, OUT, save_json


def precision_report():
    frame = pd.read_csv(REPORT / "kg_precision_review.csv")
    marked = pd.to_numeric(frame.correct, errors="coerce").dropna()
    if not marked.isin([0, 1]).all():
        raise ValueError("correct must be 0 or 1")
    result = dict(
        reviewed=len(marked),
        total=len(frame),
        precision=float(marked.mean()) if len(marked) else None,
        note="Only human-labeled rows counted; no claim when all labels blank",
    )
    save_json(OUT / "knowledge/human_precision.json", result)
    return result


def apply_reviewed_merges():
    """Apply only explicitly approved rows; never infer acceptance from similarity."""
    from ..settings import read_json

    graph = read_json(OUT / "knowledge/graph.json")
    evidence = read_json(OUT / "knowledge/evidence.json")
    frame = pd.read_csv(REPORT / "entity_merge_review.csv")
    mapping = {}
    nodes = {n["id"]: n for n in graph["nodes"]}
    for _, row in frame.iterrows():
        if str(row["merge"]).lower() not in ["1", "1.0", "true", "yes"]:
            continue
        left, right = row["left"], row["right"]
        if left not in nodes or right not in nodes:
            raise ValueError("Unknown entity in review")
        if nodes[left]["type"] != nodes[right]["type"]:
            raise ValueError("Cannot merge different ontology types")
        mapping[right] = left

    def target(key):
        visited = set()
        while key in mapping:
            if key in visited:
                raise ValueError("Cycle in reviewed entity merges")
            visited.add(key)
            key = mapping[key]
        return key

    merged = {}
    for node in graph["nodes"]:
        key = target(node["id"])
        if key not in merged:
            merged[key] = dict(nodes[key], aliases=[])
        merged[key]["aliases"] = sorted(set(merged[key]["aliases"] + node["aliases"]))
    for edge in graph["edges"]:
        edge["source"] = target(edge["source"])
        edge["target"] = target(edge["target"])
    for row in evidence:
        row["head"] = target(row["head"])
        row["tail"] = target(row["tail"])
    graph["nodes"] = list(merged.values())
    # Preserve a recoverable pre-merge snapshot the first time this explicit tool is used.
    backup = OUT / "knowledge/pre_review_merge_graph.json"
    if not backup.exists():
        save_json(backup, read_json(OUT / "knowledge/graph.json"))
    save_json(OUT / "knowledge/graph.json", graph)
    save_json(OUT / "knowledge/evidence.json", evidence)
    stats = read_json(OUT / "knowledge/stats.json")
    stats["entities"] = len(merged)
    stats["reviewed_merges"] = len(mapping)
    save_json(OUT / "knowledge/stats.json", stats)
    return dict(approved_merges=len(mapping), entities=len(merged))
