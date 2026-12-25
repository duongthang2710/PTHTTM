import os
from collections import Counter
from functools import lru_cache

import joblib
import networkx as nx
import numpy as np

from ..settings import MODELS, OUT, read_json
from .focus import available_for_advice, canonical, mentions, product_name, query_focus
from .schema import normalized
from .specificity import PhraseIndex


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(str(MODELS / "embedding"), local_files_only=True)


class EvidenceGraph:
    def __init__(self, store=None):
        self.store = store or os.getenv("GRAPH_STORE", "neo4j")
        if self.store not in {"neo4j", "local"}:
            raise ValueError("GRAPH_STORE must be neo4j or local")
        self.query_log = []
        self.evidence = read_json(OUT / "knowledge/evidence.json")
        self.by_id = {d["id"]: d for d in self.evidence}
        self.phrases = PhraseIndex(self.evidence)
        self.drugs = {
            canonical(d["head_name"])
            for d in self.evidence
            if d["head"].startswith("Drug:")
        }
        self.terms = {
            normalized(d[k])
            for d in self.evidence
            for k in ("head_name", "tail_name")
            if len(d[k]) > 4
        }
        self.terms.update(product_name(d) for d in self.drugs)
        self.payload = read_json(OUT / "knowledge/graph.json")
        self.graph = nx.MultiDiGraph()
        for n in self.payload["nodes"]:
            self.graph.add_node(n["id"], **n)
        for e in self.payload["edges"]:
            self.graph.add_edge(e["source"], e["target"], key=e["id"], **e)
        self.index = joblib.load(OUT / "knowledge/search_index.joblib")

    def link(self, query, limit=6):
        q = canonical(query)
        hits = []
        for node, data in self.graph.nodes(data=True):
            aliases = [canonical(data["name"])] + [
                canonical(n) for n in data["aliases"]
            ]
            if data["type"] == "Drug":
                aliases.append(product_name(data["name"]))
            score = max(
                (len(a.split()) for a in aliases if len(a) > 3 and mentions(a, q)),
                default=0,
            )
            if score:
                hits.append((score, node))
        return [n for _, n in sorted(hits, reverse=True)[:limit]]

    def neighbors(self, entity, relation=None, limit=12):
        entity = self.payload.get("redirects", {}).get(entity, entity)
        if entity not in self.graph:
            matches = self.link(entity, limit=1)
            entity = matches[0] if matches else ""
        if entity not in self.graph:
            return []
        if self.store == "neo4j":
            from .neo4j_store import search_neighbors

            records = search_neighbors(entity, relation, limit, self.query_log)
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
        # Stop before embedding or graph traversal when the question has no
        # known entity or domain term. Unknown drugs must not be substituted.
        focus = query_focus(query, self.drugs)
        specificity, products = self.phrases.match(query)
        if "troglitazone" in q or (focus.topic == "drug" and not focus.subject):
            return []
        if focus.topic == "neuropathy":
            q += " benh than kinh dai thao duong ton thuong than kinh"
        if (
            not any(f" {term} " in f" {q} " for term in self.terms)
            and not any(
                mentions(term, q)
                for term in (
                    "mri",
                    "ct tim",
                    "xet nghiem",
                    "chup ct",
                    "sieu am",
                    "dien tam do",
                )
            )
            and not any(
                term in q
                for term in (
                    "tieu duong",
                    "dai thao duong",
                    "duong huyet",
                    "hba1c",
                    "glucose",
                    "bmi",
                    "insulin",
                    "huyet ap",
                    "ogtt",
                    "tut duong huyet",
                )
            )
        ):
            return []
        b = self.index
        word_scores = (b["word_matrix"] @ b["word"].transform([q]).T).toarray().ravel()
        scores = (
            0.6 * word_scores
            + 0.4 * (b["char_matrix"] @ b["char"].transform([q]).T).toarray().ravel()
        )
        # If there is no lexical support, dense similarity alone must not fabricate relevance.
        lexical_support = (
            scores.max(initial=0) >= 0.065 and word_scores.max(initial=0) >= 0.02
        )
        dense = None
        if "dense" in b:
            dense = encoder().encode([query], normalize_embeddings=True)[0]
            scores = 0.6 * scores + 0.4 * np.maximum(0, b["dense"] @ dense)
        paths = {}
        wanted = focus.relation
        allowed_ids = None
        linked = self.link(q)
        if self.store == "neo4j":
            from .neo4j_store import search_candidates

            allowed_ids, paths = search_candidates(
                q,
                linked,
                dense.tolist() if dense is not None else None,
                wanted,
                graph,
                trace=self.query_log,
            )
            # Fetch shortlisted phrase matches from Neo4j as well. A rare
            # term may fall outside the dense and full-text candidate limits.
            allowed_ids.update(eid for eid, w in specificity.items() if w >= 0.85)
        if not lexical_support:
            return []
        if graph and self.store == "local":
            frontier = [(n, [n]) for n in linked]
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
        exact = set()
        matched = {}
        for i, d in enumerate(self.evidence):
            if allowed_ids is not None and d["id"] not in allowed_ids:
                continue
            if not available_for_advice(d):
                scores[i] = -1
                continue
            weight = specificity.get(d["id"], 0.0)
            if scores[i] < 0.08 and d["id"] not in paths and not weight:
                scores[i] = -1
                continue
            if products and not focus.subject and focus.topic != "interaction":
                if self.phrases.head[d["id"]] not in products and not any(
                    mentions(p, canonical(d["text"])) for p in products
                ):
                    scores[i] = -1
                    continue
            bonus = focus.bonus(d)
            if bonus is None:
                scores[i] = -1
                continue
            scores[i] += bonus + weight
            if weight >= 0.88:
                matched[d["id"]] = weight
            if focus.query and bonus >= 1.0:
                exact.add(d["id"])
            if d["id"] in paths:
                scores[i] += 0.12 / max(1, len(paths[d["id"]]) - 1)
        hits = []
        if matched and focus.topic not in {
            "neuropathy",
            "a1c_meaning",
            "ogtt",
            "hypoglycemia",
        }:
            best = max(matched.values())
            focused = {eid for eid, w in matched.items() if w >= best - 0.36}
            # Keep compatible strong matches, not every item from a long
            # list that happens to have a high graph or embedding score.
            exact = (exact & focused) or exact or focused
        sources = Counter()
        texts = set()
        for i in np.argsort(-scores):
            d = self.evidence[i]
            if exact and d["id"] not in exact:
                continue
            if allowed_ids is not None and d["id"] not in allowed_ids:
                continue
            if not any(t in q for t in ("thai", "san phu")) and any(
                mentions(t, normalized(d["title"] + " " + d["text"]))
                for t in ("thai ky", "mang thai", "san phu", "co thai")
            ):
                continue
            if scores[i] < 0.08 or d["text"] in texts or sources[d["source_url"]] >= 3:
                continue
            hits.append(
                dict(
                    d,
                    phrase_score=round(specificity.get(d["id"], 0), 4),
                    score=round(float(scores[i]), 5),
                    graph_path=paths.get(d["id"], []),
                )
            )
            texts.add(d["text"])
            sources[d["source_url"]] += 1
            if len(hits) >= k:
                break
        if self.store == "neo4j":
            stored = {d["id"]: d for d in self.get_evidence([d["id"] for d in hits])}
            hits = [
                dict(d, **stored[d["id"]])
                for d in hits
                if d["id"] in stored
                and all(
                    stored[d["id"]][key] == d[key]
                    for key in ("text", "relation", "source_url")
                )
            ]
        return hits

    def get_evidence(self, ids):
        if self.store == "neo4j":
            from .neo4j_store import fetch_evidence

            return fetch_evidence(ids, self.query_log) if ids else []
        return [self.by_id[eid] for eid in ids if eid in self.by_id]

    def thresholds(self, profile):
        results = []
        for row in read_json(OUT / "knowledge/thresholds.json"):
            test = normalized(row["tail_name"])
            props = row["props"]
            value = None
            context = ""
            if row["relation"] != "DIAGNOSED_BY":
                continue
            if "hba1c" in test or "a1c" in test:
                value = profile.get("HbA1c_level")
            elif "doi" in test and profile.get("glucose_context") == "fasting":
                value = profile.get("blood_glucose_level")
            elif ("bat ky" in test or "ngau nhien" in test) and profile.get(
                "glucose_context"
            ) == "random":
                value = profile.get("blood_glucose_level")
                context = "Chưa xác minh triệu chứng hoặc xét nghiệm lặp lại. Chỉ đối chiếu trị số."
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
                {
                    "id": row["id"],
                    "test": row["tail_name"],
                    "condition": row["head_name"],
                    "condition_id": row["head"],
                    "value": value,
                    "threshold": props,
                    "numeric_match": bool(meets),
                    "requires_clinical_context": bool(context),
                    "meets": bool(meets) and not context,
                    "context": context,
                    "source_url": row["source_url"],
                }
            )
        return results

    def subgraph(self, ids):
        selected = [d for d in self.evidence if d["id"] in ids]
        nodes = {d["head"] for d in selected} | {d["tail"] for d in selected}
        return {
            "nodes": [dict(self.graph.nodes[n]) for n in sorted(nodes)],
            "edges": [
                {
                    "source": d["head"],
                    "target": d["tail"],
                    "label": d["relation"],
                    "id": d["id"],
                }
                for d in selected
            ],
        }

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
