"""Export executable Cypher from the existing, attributed KG artifacts."""

import csv
import hashlib
import json

import joblib

from ..settings import OUT, ROOT, read_json
from .schema import DOMAINS, normalized

CYPHER_ROOT = ROOT / "neo4j"


def split_statements(text):
    """Split semicolons while preserving quoted evidence and line comments."""
    result, current = [], []
    quote = None
    escaped = False
    in_comment = False
    index = 0
    while index < len(text):
        char = text[index]
        if in_comment:
            if char == "\n":
                in_comment = False
                current.append(char)
        elif quote:
            current.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in "'\"`":
            quote = char
            current.append(char)
        elif text[index : index + 2] == "//":
            in_comment = True
            index += 1
        elif char == ";":
            statement = "".join(current).strip()
            if statement:
                result.append(statement)
            current = []
        else:
            current.append(char)
        index += 1
    if quote:
        raise ValueError("Unterminated Cypher string")
    if "".join(current).strip():
        result.append("".join(current).strip())
    return result


def export_cypher():
    """Export importable CSVs and an executable DB_diabet.cypher initializer."""
    graph = read_json(OUT / "knowledge/graph.json")
    evidence = read_json(OUT / "knowledge/evidence.json")
    dense = joblib.load(OUT / "knowledge/search_index.joblib").get("dense")
    if dense is not None and dense.shape != (len(evidence), 384):
        raise ValueError("The current vector index expects 384-dimensional embeddings")
    data_dir = CYPHER_ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    nodes = [
        {"id": n["id"], "name": n["name"], "kind": n["type"]} for n in graph["nodes"]
    ]
    aliases = [
        {"id": n["id"], "alias": a} for n in graph["nodes"] for a in n["aliases"]
    ]
    with (OUT / "knowledge/cleanup_audit.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        audit = list(csv.DictReader(f))
        changes = [
            {k: row[k] for k in ("id", "old_head", "old_relation", "old_tail")}
            for row in audit
            if row["status"] != "kept"
        ]
    # A previously published correction can itself be revised. Retire the
    # intermediate triple as well as the original extraction on upgrades.
    decisions = read_json(ROOT / "data/processed/kg_corrections.json")
    for change in changes.copy():
        eid = change["id"]
        for head, relation, tail in decisions[eid].get("previous", []):
            changes.append(
                dict(id=eid, old_head=head, old_relation=relation, old_tail=tail)
            )
    # Retire the pre-normalization endpoints of previously reviewed records.
    for row in audit:
        if row.get("prior_head") or row.get("prior_tail"):
            changes.append(dict(
                id=row["id"], old_head=row.get("prior_head") or row["head"],
                old_relation=row["relation"], old_tail=row.get("prior_tail") or row["tail"],
            ))
    retired = {change[k] for change in changes for k in ("old_head", "old_tail")} - {
        n["id"] for n in nodes
    }
    records = []
    for index, record in enumerate(evidence):
        if record["relation"] not in DOMAINS:
            raise ValueError("Unsupported relation")
        row = {
            key: record[key]
            for key in [
                "id",
                "head",
                "tail",
                "head_name",
                "tail_name",
                "relation",
                "text",
                "title",
                "origin",
            ]
        }
        row.update(
            url=record["source_url"],
            props_json=json.dumps(record.get("props", {}), ensure_ascii=False),
            search_text=normalized(
                " ".join([record["head_name"], record["tail_name"], record["text"]])
            ),
            embedding="|".join(format(float(v), ".8g") for v in dense[index])
            if dense is not None
            else "",
        )
        records.append(row)
    for filename, rows in [
        ("project01_entities.csv", nodes),
        ("project01_aliases.csv", aliases),
        ("project01_evidence.csv", records),
        ("project01_cleanup.csv", changes),
    ]:
        with (data_dir / filename).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    sections = [
        "// Generated from the existing attributed KG. Data CSVs are in neo4j/data.\n// Copy those CSVs to the Neo4j import directory for cypher-shell.\n// python run.py neo4j uses the same statements with parameterized CSV batches.\n",
        (CYPHER_ROOT / "schema.cypher").read_text(encoding="utf-8"),
    ]
    for name in ["cleanup", "import_entities", "import_aliases", "import_evidence"]:
        sections.append(
            (CYPHER_ROOT / "queries" / (name + ".cypher")).read_text(encoding="utf-8")
        )
    for relation in DOMAINS:
        sections.append(
            f"MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)\nWHERE e.relation = '{relation}'\nMERGE (h)-[r:{relation} {{evidence_id: e.id}}]->(t) SET r.url=e.url, r.text=e.text;\n"
        )
    if retired:
        sections.append(
            f"UNWIND {json.dumps(sorted(retired))} AS retired_id\n"
            "MATCH (n:Project01Entity {id: retired_id}) WHERE NOT (n)--() DELETE n;\n"
        )
    sections.append("CALL db.awaitIndexes(60);\n")
    path = CYPHER_ROOT / "DB_diabet.cypher"
    path.write_text("\n".join(sections), encoding="utf-8")
    return {
        "path": str(path),
        "entities": len(nodes),
        "evidence": len(records),
        "embeddings": dense is not None,
        "data_directory": str(data_dir),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
