import hashlib
import json
from collections import Counter
import joblib
import networkx as nx
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .schema import entity_key, normalized, validate_record
from ..settings import DATA, OUT, REPORT, MODELS, SEED, folders, save_json, read_json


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
    for row in rows:
        try:
            validate_record(row)
        except Exception as exc:
            rejected.append(dict(record=row, reason=str(exc)))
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
        for name, kind in [
            (row["head"], row["head_type"]),
            (row["tail"], row["tail_type"]),
        ]:
            node = entity_key(name, kind)
            if node not in graph:
                graph.add_node(node, name=name, type=kind, aliases=[])
            if name not in graph.nodes[node]["aliases"]:
                graph.nodes[node]["aliases"].append(name)
        head, tail = (
            entity_key(row["head"], row["head_type"]),
            entity_key(row["tail"], row["tail_type"]),
        )
        record = dict(
            id=eid,
            head=head,
            tail=tail,
            head_name=row["head"],
            tail_name=row["tail"],
            relation=row["relation"],
            text=row["evidence"],
            title=row.get("heading", ""),
            source_url=row["source_url"],
            origin=row.get("origin", "reference_machine_extraction"),
            props=row.get("props", {}),
        )
        evidence.append(record)
        graph.add_edge(head, tail, key=eid, relation=row["relation"], evidence_id=eid)
        if record["props"]:
            thresholds.append(record)
    payload = dict(
        nodes=[dict(id=n, **d) for n, d in graph.nodes(data=True)],
        edges=[
            dict(source=u, target=v, id=k, **d)
            for u, v, k, d in graph.edges(keys=True, data=True)
        ],
    )
    save_json(OUT / "knowledge/graph.json", payload)
    save_json(OUT / "knowledge/evidence.json", evidence)
    save_json(OUT / "knowledge/thresholds.json", thresholds)
    save_json(OUT / "knowledge/rejected.json", rejected)
    corpus = [
        normalized(" ".join([d["title"], d["head_name"], d["tail_name"], d["text"]]))
        for d in evidence
    ]
    word = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2)
    bundle = dict(
        word=word,
        char=char,
        word_matrix=word.fit_transform(corpus),
        char_matrix=char.fit_transform(corpus),
    )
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
                    dict(
                        left=nodes[i][0],
                        right=nodes[j][0],
                        similarity=float(sim[i, j]),
                        merge="",
                        reason="",
                    )
                )
    if not (REPORT / "entity_merge_review.csv").exists():
        pd.DataFrame(
            candidates, columns=["left", "right", "similarity", "merge", "reason"]
        ).to_csv(REPORT / "entity_merge_review.csv", index=False)
    stats = dict(
        entities=graph.number_of_nodes(),
        relations=graph.number_of_edges(),
        evidence=len(evidence),
        source_urls=len(set(d["source_url"] for d in evidence)),
        thresholds=len(thresholds),
        rejected=len(rejected),
        relation_types=dict(Counter(d["relation"] for d in evidence)),
        embedding=embedding,
        note="Rebuilt from attributed extracted evidence; original full-page chunks unavailable in reference",
    )
    save_json(OUT / "knowledge/stats.json", stats)
    return stats
