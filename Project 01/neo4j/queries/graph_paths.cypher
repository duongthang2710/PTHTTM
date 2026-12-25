UNWIND $entity_ids AS entity_id
MATCH (root:Project01Entity {id: entity_id})
CALL (root) {
  MATCH p=(root)-[*1..2]-(other:Project01Entity)
  WHERE all(r IN relationships(p) WHERE r.evidence_id IS NOT NULL
            AND ($relation IS NULL OR type(r) = $relation))
  WITH p ORDER BY length(p) LIMIT 200
  UNWIND relationships(p) AS r
  RETURN r.evidence_id AS id, length(p) AS hops, [n IN nodes(p) | n.id] AS path
}
WITH id, min(hops) AS hops, head(collect(path)) AS path
WHERE id IS NOT NULL
RETURN id, hops, path ORDER BY hops, id LIMIT $limit;
