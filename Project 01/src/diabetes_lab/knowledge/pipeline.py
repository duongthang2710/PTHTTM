import hashlib
import json
from collections import Counter

import joblib
import networkx as nx
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..settings import DATA, MODELS, OUT, REPORT, SEED, folders, read_json, save_json
from .cleanup import review
from .entities import resolve
from .schema import normalized, validate_record


def build_knowledge():
    folders()
    rows = [
        json.loads(line)
        for line in (DATA / "raw/evidence_records.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    if (DATA / "processed/new_records.json").exists():
        rows += read_json(DATA / "processed/new_records.json")
    graph = nx.MultiDiGraph()
    evidence = []
    rejected = []
    seen = set()
    thresholds = []
    decisions = read_json(DATA / "processed/kg_corrections.json")
    redirects = {}
    audit, quarantined = [], []
    active = set()
    for row in rows:
        try:
            validate_record(row)
        except ValueError as exc:
            rejected.append({"record": row, "reason": str(exc)})
            continue
        key = (
            row["source_url"],
            row["head"],
            row["relation"],
            row["tail"],
            row["evidence"],
            json.dumps(row.get("props", {}), sort_keys=True),
        )
        if key in seen:
            continue
        seen.add(key)
        eid = (
            "EV"
            + hashlib.sha256(json.dumps(key, ensure_ascii=False).encode()).hexdigest()[
                :10
            ]
        )
        # The evidence ID still identifies the original extraction in old citations.
        original = row
        row, entry = review(eid, original, decisions)
        audit.append(entry)
        if row is None:
            quarantined.append(
                {"id": eid, "reason": entry["reason"], "record": original}
            )
            continue
        assertion = (entry["head"], entry["relation"], entry["tail"], *key[4:], key[0])
        if assertion in active or entry["head"] == entry["tail"]:
            raise ValueError(f"Duplicate assertion or self-loop at {eid}")
        active.add(assertion)
        for side in ("head", "tail"):
            name, kind = row[side], row[side + "_type"]
            node, preferred = resolve(name, kind)
            if entry[side] != node:
                redirects[entry[side]] = node
                entry["prior_" + side] = entry[side]
                entry[side] = node
            if node not in graph:
                graph.add_node(node, name=preferred, type=kind, aliases=[])
            if name not in graph.nodes[node]["aliases"]:
                graph.nodes[node]["aliases"].append(name)
        head, tail = entry["head"], entry["tail"]
        if head == tail:
            raise ValueError(f"Alias created a self-loop at {eid}")
        record = {
            "id": eid,
            "head": head,
            "tail": tail,
            "head_name": row["head"],
            "tail_name": row["tail"],
            "relation": row["relation"],
            "text": row["evidence"],
            "title": row.get("heading", ""),
            "source_url": row["source_url"],
            "origin": row.get("origin", "reference_machine_extraction"),
            "props": row.get("props", {}),
        }
        evidence.append(record)
        graph.add_edge(head, tail, key=eid, relation=row["relation"], evidence_id=eid)
        if record["props"] and record["relation"] == "DIAGNOSED_BY":
            thresholds.append(record)
    reviewed_ids = {r["id"] for r in audit}
    if decisions.keys() - reviewed_ids or len(reviewed_ids) != len(audit):
        raise ValueError("Unmatched KG correction or non-unique evidence ID")
    payload = {
        "redirects": redirects,
        "nodes": [dict(id=n, **d) for n, d in graph.nodes(data=True)],
        "edges": [
            dict(source=u, target=v, id=k, **d)
            for u, v, k, d in graph.edges(keys=True, data=True)
        ],
    }
    save_json(OUT / "knowledge/graph.json", payload)
    save_json(OUT / "knowledge/evidence.json", evidence)
    save_json(OUT / "knowledge/thresholds.json", thresholds)
    save_json(OUT / "knowledge/rejected.json", rejected)
    save_json(OUT / "knowledge/quarantined.json", quarantined)
    pd.DataFrame(audit).to_csv(
        OUT / "knowledge/cleanup_audit.csv", index=False, encoding="utf-8-sig"
    )
    corpus = [
        normalized(" ".join([d["title"], d["head_name"], d["tail_name"], d["text"]]))
        for d in evidence
    ]
    word = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2)
    bundle = {
        "word": word,
        "char": char,
        "word_matrix": word.fit_transform(corpus),
        "char_matrix": char.fit_transform(corpus),
    }
    embedding = "not downloaded; lexical retrieval only"
    if (MODELS / "embedding/config.json").exists():
        from sentence_transformers import SentenceTransformer

        encoder = SentenceTransformer(str(MODELS / "embedding"), local_files_only=True)
        bundle["dense"] = encoder.encode(
            [d["text"] for d in evidence],
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        embedding = "paraphrase-multilingual-MiniLM-L12-v2 (download manifest contains exact revision)"
    joblib.dump(bundle, OUT / "knowledge/search_index.joblib")
    # Blank human-review labels: never manufacture precision numbers.
    if not (REPORT / "kg_precision_review.csv").exists():
        pd.DataFrame(
            np.random.default_rng(SEED)
            .choice(evidence, size=min(50, len(evidence)), replace=False)
            .tolist()
        ).assign(correct="", reason="").to_csv(
            REPORT / "kg_precision_review.csv", index=False
        )
    nodes = list(graph.nodes(data=True))
    texts = [normalized(d["name"]) for _, d in nodes]
    vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 4)).fit_transform(texts)
    sim = cosine_similarity(vec)
    candidates = []
    for i in range(len(nodes)):
        for j in np.where(sim[i] > 0.88)[0]:
            if j > i and nodes[i][1]["type"] == nodes[j][1]["type"]:
                candidates.append(
                    {
                        "left": nodes[i][0],
                        "right": nodes[j][0],
                        "similarity": float(sim[i, j]),
                        "merge": "",
                        "reason": "",
                    }
                )
    if not (REPORT / "entity_merge_review.csv").exists():
        pd.DataFrame(
            candidates, columns=["left", "right", "similarity", "merge", "reason"]
        ).to_csv(REPORT / "entity_merge_review.csv", index=False)
    stats = {
        "entities": graph.number_of_nodes(),
        "merged_ids": len(redirects),
        "relations": graph.number_of_edges(),
        "evidence": len(evidence),
        "source_urls": len({d["source_url"] for d in evidence}),
        "thresholds": len(thresholds),
        "rejected": len(rejected),
        "reviewed": len(audit),
        "corrected": sum(r["status"] == "corrected" for r in audit),
        "quarantined": len(quarantined),
        "relation_types": dict(Counter(d["relation"] for d in evidence)),
        "embedding": embedding,
        "note": "Rebuilt from attributed extracted evidence; original full-page chunks unavailable in reference",
    }
    save_json(OUT / "knowledge/stats.json", stats)
    return stats
