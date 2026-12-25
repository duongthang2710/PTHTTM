MATCH (root:Project01Entity {id: $entity_id})-[r]-(other:Project01Entity)
WHERE r.evidence_id IS NOT NULL AND ($relation IS NULL OR type(r) = $relation)
MATCH (e:Project01Evidence {id: r.evidence_id})
RETURN DISTINCT e.id AS id, e.head_name AS head, e.relation AS relation,
       e.tail_name AS tail, e.text AS evidence, e.url AS source
ORDER BY id LIMIT $limit;
