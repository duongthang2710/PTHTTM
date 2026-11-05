"""Optional Neo4j projection; isolated Project01 labels, no broad deletion."""

import os
from neo4j import GraphDatabase
from ..settings import OUT, read_json


def publish():
    graph = read_json(OUT / "knowledge/graph.json")
    evidence = read_json(OUT / "knowledge/evidence.json")
    password = os.getenv("NEO4J_PASSWORD")
    local_demo = os.getenv("NEO4J_LOCAL_DEMO") == "1"
    if not password and not local_demo:
        raise RuntimeError(
            "Set NEO4J_PASSWORD, or NEO4J_LOCAL_DEMO=1 for the isolated portable demo"
        )
    with GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://127.0.0.1:17687"),
        auth=None if local_demo else (os.getenv("NEO4J_USER", "neo4j"), password),
    ) as driver:
        driver.verify_connectivity()
        driver.execute_query(
            "CREATE CONSTRAINT project01_entity_id IF NOT EXISTS FOR (e:Project01Entity) REQUIRE e.id IS UNIQUE"
        )
        driver.execute_query(
            "CREATE CONSTRAINT project01_evidence_id IF NOT EXISTS FOR (e:Project01Evidence) REQUIRE e.id IS UNIQUE"
        )
        for start in range(0, len(graph["nodes"]), 200):
            driver.execute_query(
                "UNWIND $rows AS n MERGE (e:Project01Entity {id:n.id}) SET e.name=n.name,e.kind=n.type,e.aliases=n.aliases",
                rows=graph["nodes"][start : start + 200],
            )
        for start in range(0, len(evidence), 100):
            driver.execute_query(
                "UNWIND $rows AS n MERGE (e:Project01Evidence {id:n.id}) SET e.text=n.text,e.url=n.source_url,e.relation=n.relation WITH e,n MATCH (h:Project01Entity {id:n.head}),(t:Project01Entity {id:n.tail}) MERGE (h)-[:PROJECT01_HEAD]->(e) MERGE (e)-[:PROJECT01_TAIL]->(t)",
                rows=evidence[start : start + 100],
            )
        driver.execute_query(
            "CREATE FULLTEXT INDEX project01_evidence_text IF NOT EXISTS FOR (n:Project01Evidence) ON EACH [n.text]"
        )
        import joblib

        index = joblib.load(OUT / "knowledge/search_index.joblib")
        if "dense" in index:
            for start in range(0, len(evidence), 100):
                rows = [
                    dict(id=evidence[i]["id"], vector=index["dense"][i].tolist())
                    for i in range(start, min(start + 100, len(evidence)))
                ]
                driver.execute_query(
                    "UNWIND $rows AS row MATCH (e:Project01Evidence {id:row.id}) SET e.embedding=row.vector",
                    rows=rows,
                )
            dimension = int(index["dense"].shape[1])
            driver.execute_query(
                'CREATE VECTOR INDEX project01_evidence_vector IF NOT EXISTS FOR (n:Project01Evidence) ON n.embedding OPTIONS {indexConfig: {`vector.dimensions`: $dimension, `vector.similarity_function`: "cosine"}}',
                dimension=dimension,
            )
        records, _, _ = driver.execute_query(
            "MATCH (n:Project01Entity) RETURN count(n) AS entities"
        )
    return dict(
        entities=records[0]["entities"],
        evidence=len(evidence),
        note="Idempotent merge; no deletes; unrelated databases untouched",
    )


def search_neighbors(entity_id):
    with GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://127.0.0.1:17687"),
        auth=None
        if os.getenv("NEO4J_LOCAL_DEMO") == "1"
        else (os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "")),
    ) as driver:
        records, _, _ = driver.execute_query(
            "MATCH (h:Project01Entity {id:$id})-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity) RETURN e.id AS id,h.name AS head,e.relation AS relation,t.name AS tail,e.text AS evidence,e.url AS source LIMIT 30",
            id=entity_id,
        )
        return [r.data() for r in records]
