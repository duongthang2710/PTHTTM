import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from neo4j import GraphDatabase
from diabetes_lab.settings import OUT, read_json, save_json

with GraphDatabase.driver("bolt://127.0.0.1:17687", auth=None) as driver:
    driver.verify_connectivity()
    entities = driver.execute_query("MATCH (e:Project01Entity) RETURN count(e) AS n")[
        0
    ][0]["n"]
    evidence = driver.execute_query("MATCH (e:Project01Evidence) RETURN count(e) AS n")[
        0
    ][0]["n"]
    indexes = [
        r.data()
        for r in driver.execute_query(
            'SHOW INDEXES YIELD name,type,state WHERE name STARTS WITH "project01" RETURN name,type,state'
        )[0]
    ]
    sample = driver.execute_query(
        "MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity) RETURN h.name AS head,e.relation AS relation,t.name AS tail,e.id AS id LIMIT 3"
    )[0]
    value = dict(
        entities=entities,
        evidence=evidence,
        indexes=indexes,
        sample=[r.data() for r in sample],
    )
    save_json(OUT / "knowledge/neo4j_verification.json", value)
    stats = read_json(OUT / "knowledge/stats.json")
    assert entities == stats["entities"] and evidence == stats["evidence"]
    assert entities + stats["merged_ids"] == 842 and evidence == 1105
    assert any(i["type"] == "VECTOR" for i in indexes) and any(
        i["type"] == "FULLTEXT" for i in indexes
    )
    print(
        "Neo4j verified:",
        entities,
        evidence,
        "entities/evidence;",
        len(indexes),
        "indexes",
    )
