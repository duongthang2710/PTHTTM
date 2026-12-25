"""Run the checked-in Cypher scripts against the configured Neo4j database."""

import csv
import json
import os
import re
import time

from neo4j import GraphDatabase, Query

from .cypher import CYPHER_ROOT, export_cypher, split_statements


def connection():
    password = os.getenv("NEO4J_PASSWORD")
    local_demo = os.getenv("NEO4J_LOCAL_DEMO") == "1"
    if not password and not local_demo:
        raise RuntimeError(
            "Set NEO4J_PASSWORD or NEO4J_LOCAL_DEMO=1 for the portable local database"
        )
    return GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://127.0.0.1:17687"),
        auth=None if local_demo else (os.getenv("NEO4J_USER", "neo4j"), password),
        connection_timeout=5,
        max_transaction_retry_time=5,
    )


def execute_read(name, parameters, trace=None):
    path = CYPHER_ROOT / "queries" / (name + ".cypher")
    statements = split_statements(path.read_text(encoding="utf-8"))
    if len(statements) != 1:
        raise ValueError("Read query must contain exactly one statement")
    started = time.perf_counter()
    with connection() as driver:
        records, _, _ = driver.execute_query(
            Query(statements[0], timeout=15),
            parameters_=parameters,
            database_=os.getenv("NEO4J_DATABASE", "neo4j"),
            routing_="r",
        )
    rows = [record.data() for record in records]
    if trace is not None:
        trace.append(
            {
                "file": str(path.relative_to(CYPHER_ROOT)),
                "cypher": statements[0],
                "parameters": parameters,
                "rows": len(rows),
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
    return rows


def publish():
    exported = export_cypher()
    statements = split_statements(
        (CYPHER_ROOT / "DB_diabet.cypher").read_text(encoding="utf-8")
    )
    with connection() as driver:
        driver.verify_connectivity()
        with driver.session(database=os.getenv("NEO4J_DATABASE", "neo4j")) as session:
            # Neo4j DDL must run separately. Cleanup and replacement data commit together.
            data = []
            for statement in statements:
                if statement.startswith("CREATE "):
                    session.run(Query(statement, timeout=90)).consume()
                elif not statement.startswith("CALL db.awaitIndexes"):
                    data.append(statement)
            session.run("CALL db.awaitIndexes(60)").consume()
            with session.begin_transaction(timeout=180) as tx:
                _import_data(tx, data)
                tx.commit()
    return dict(
        **execute_read("verify", {})[0], script=exported, statements=len(statements)
    )


def _import_data(tx, statements):
    for position, statement in enumerate(statements):
        load = re.match(
            r"LOAD CSV WITH HEADERS FROM 'file:///([a-z0-9_]+\.csv)' AS row",
            statement,
        )
        if load:
            with (CYPHER_ROOT / "data" / load.group(1)).open(
                encoding="utf-8", newline=""
            ) as file:
                rows = list(csv.DictReader(file))
            parameterized = "UNWIND $rows AS row" + statement[load.end() :]
            for start in range(0, len(rows), 50):
                tx.run(
                    parameterized,
                    rows=rows[start : start + 50],
                ).consume()
        else:
            try:
                tx.run(statement).consume()
            except Exception as exc:
                raise RuntimeError(
                    f"Cypher statement {position + 1} failed: {statement[:120]}"
                ) from exc


def search_neighbors(entity_id, relation=None, limit=12, trace=None):
    return execute_read(
        "neighbors",
        {"entity_id": entity_id, "relation": relation, "limit": limit},
        trace,
    )


def search_candidates(
    query, entity_ids, embedding=None, relation=None, graph=True, limit=100, trace=None
):
    lucene_query = " OR ".join('"' + token + '"' for token in query.split()[:20])
    rows = (
        execute_read("fulltext", {"query": lucene_query, "limit": limit}, trace)
        if lucene_query
        else []
    )
    if embedding is not None:
        rows += execute_read("vector", {"embedding": embedding, "limit": limit}, trace)
    paths = (
        execute_read(
            "graph_paths",
            {"entity_ids": entity_ids, "relation": relation, "limit": limit},
            trace,
        )
        if graph and entity_ids
        else []
    )
    return {row["id"] for row in rows + paths}, {
        row["id"]: row["path"] for row in paths
    }


def fetch_evidence(ids, trace=None):
    rows = execute_read("evidence_by_ids", {"ids": ids}, trace)
    for row in rows:
        row["props"] = json.loads(row.pop("props_json") or "{}")
    return rows
