import os
from collections import Counter
from functools import lru_cache
import joblib
import numpy as np
import networkx as nx
from .schema import normalized
from ..settings import OUT, MODELS, read_json


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(str(MODELS / "embedding"), local_files_only=True)


class EvidenceGraph:
    def __init__(self):
        self.evidence = read_json(OUT / "knowledge/evidence.json")
        self.by_id = {d["id"]: d for d in self.evidence}
        self.payload = read_json(OUT / "knowledge/graph.json")
        self.graph = nx.MultiDiGraph()
        for n in self.payload["nodes"]:
            self.graph.add_node(n["id"], **n)
        for e in self.payload["edges"]:
            self.graph.add_edge(e["source"], e["target"], key=e["id"], **e)
        self.index = joblib.load(OUT / "knowledge/search_index.joblib")

    def link(self, query, limit=6):
        q = normalized(query).replace("tieu duong", "dai thao duong")
        hits = []
        for node, data in self.graph.nodes(data=True):
            aliases = [normalized(data["name"])] + [
                normalized(n) for n in data["aliases"]
            ]
            score = max(
                (len(a.split()) for a in aliases if len(a) > 3 and a in q), default=0
            )
            if score:
                hits.append((score, node))
        return [n for _, n in sorted(hits, reverse=True)[:limit]]

    def neighbors(self, entity, relation=None, limit=12):
        if entity not in self.graph:
            matches = self.link(entity, limit=1)
            entity = matches[0] if matches else ""
        if entity not in self.graph:
            return []
        if os.getenv("GRAPH_STORE") == "neo4j":
            from .neo4j_store import search_neighbors

            records = search_neighbors(entity)
            return [
                self.by_id[r["id"]]
                for r in records
                if r["id"] in self.by_id
                and (relation is None or r["relation"] == relation)
            ][:limit]
        edges = list(self.graph.out_edges(entity, keys=True, data=True)) + list(
            self.graph.in_edges(entity, keys=True, data=True)
        )
        ids = [
            d["evidence_id"]
            for _, _, _, d in edges
            if relation is None or d["relation"] == relation
        ]
        return [self.by_id[i] for i in dict.fromkeys(ids)][:limit]

    def search(self, query, k=6, graph=True):
        q = normalized(query)
        b = self.index
        word_scores = (b["word_matrix"] @ b["word"].transform([q]).T).toarray().ravel()
        scores = (
            0.6 * word_scores
            + 0.4 * (b["char_matrix"] @ b["char"].transform([q]).T).toarray().ravel()
        )
        # If there is no lexical support, dense similarity alone must not fabricate relevance.
        if scores.max(initial=0) < 0.065 or word_scores.max(initial=0) < 0.02:
            return []
        if "dense" in b:
            dense = encoder().encode([query], normalize_embeddings=True)[0]
            scores = 0.6 * scores + 0.4 * np.maximum(0, b["dense"] @ dense)
        paths = {}
        if graph:
            wanted = None
            for phrase, rel in [
                ("trieu chung", "HAS_SYMPTOM"),
                ("bien chung", "HAS_COMPLICATION"),
                ("phong ngua", "PREVENTED_BY"),
                ("tac dung phu", "HAS_SIDE_EFFECT"),
                ("hba1c", "DIAGNOSED_BY"),
            ]:
                if phrase in q:
                    wanted = rel
            frontier = [(n, [n]) for n in self.link(query)]
            visited = set()
            for depth in range(2):
                next_frontier = []
                for node, path in frontier:
                    if node in visited:
                        continue
                    visited.add(node)
                    for u, v, key, d in list(
                        self.graph.out_edges(node, keys=True, data=True)
                    ) + list(self.graph.in_edges(node, keys=True, data=True)):
                        if wanted and d["relation"] != wanted:
                            continue
                        paths[key] = path + [v if u == node else u]
                        next_frontier.append((v if u == node else u, paths[key]))
                frontier = next_frontier[:40]
            for i, d in enumerate(self.evidence):
                if d["id"] in paths:
                    scores[i] += 0.12 / (len(paths[d["id"]]) - 1)
        hits = []
        sources = Counter()
        texts = set()
        for i in np.argsort(-scores):
            d = self.evidence[i]
            if "thai" not in q and "thai" in normalized(d["title"] + " " + d["text"]):
                continue
            if scores[i] < 0.08 or d["text"] in texts or sources[d["source_url"]] >= 3:
                continue
            hits.append(
                dict(
                    d,
                    score=round(float(scores[i]), 5),
                    graph_path=paths.get(d["id"], []),
                )
            )
            texts.add(d["text"])
            sources[d["source_url"]] += 1
            if len(hits) >= k:
                break
        return hits

    def thresholds(self, profile):
        results = []
        for row in read_json(OUT / "knowledge/thresholds.json"):
            test = normalized(row["tail_name"])
            props = row["props"]
            value = None
            context = ""
            if "hba1c" in test or "a1c" in test:
                value = profile.get("HbA1c_level")
            elif "doi" in test and profile.get("glucose_context") == "fasting":
                value = profile.get("blood_glucose_level")
            elif "bat ky" in test and profile.get("glucose_context") == "random":
                value = profile.get("blood_glucose_level")
                context = "Chẩn đoán còn phụ thuộc triệu chứng và bác sĩ đánh giá."
            if value is None:
                continue
            if props.get("unit") == "mmol/L":
                value /= 18.0182
            bound = props.get("value")
            upper = props.get("value_max")
            op = props.get("op")
            if bound is None:
                continue
            meets = {
                ">=": value >= bound,
                ">": value > bound,
                "<=": value <= bound,
                "<": value < bound,
                "range": value >= bound
                and upper is not None
                and (
                    value < upper
                    if props.get("max_exclusive")
                    else value <= upper
                    if upper is not None
                    else False
                ),
            }.get(op, False)
            results.append(
                dict(
                    id=row["id"],
                    test=row["tail_name"],
                    condition=row["head_name"],
                    value=value,
                    threshold=props,
                    meets=bool(meets),
                    context=context,
                    source_url=row["source_url"],
                )
            )
        return results

    def subgraph(self, ids):
        selected = [d for d in self.evidence if d["id"] in ids]
        nodes = {d["head"] for d in selected} | {d["tail"] for d in selected}
        return dict(
            nodes=[dict(self.graph.nodes[n]) for n in nodes],
            edges=[
                dict(
                    source=d["head"], target=d["tail"], label=d["relation"], id=d["id"]
                )
                for d in selected
            ],
        )

    def explain_feature(self, feature):
        mapping = {
            "HbA1c_level": "HbA1c",
            "blood_glucose_level": "đường huyết",
            "bmi": "béo phì",
            "hypertension": "tăng huyết áp",
            "heart_disease": "bệnh tim mạch",
            "smoking_history": "hút thuốc",
            "age": "tuổi",
            "gender": "giới tính",
        }
        if feature not in mapping:
            raise ValueError("Unknown dataset feature")
        return self.search(mapping[feature] + " đái tháo đường", k=5)
