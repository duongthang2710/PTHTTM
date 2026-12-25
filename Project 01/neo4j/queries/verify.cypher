MATCH (n:Project01Entity) WITH count(n) AS entities
MATCH (e:Project01Evidence) WITH entities, count(e) AS evidence
OPTIONAL MATCH (:Project01Entity)-[r]->(:Project01Entity)
WHERE r.evidence_id IS NOT NULL
RETURN entities, evidence, count(r) AS semantic_relations;
