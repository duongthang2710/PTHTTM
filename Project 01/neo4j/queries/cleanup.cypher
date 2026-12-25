// Remove only the previous triple with matching endpoints, relation and source ID.
LOAD CSV WITH HEADERS FROM 'file:///project01_cleanup.csv' AS row
MATCH (h:Project01Entity {id: row.old_head})-[a:PROJECT01_HEAD]->
      (e:Project01Evidence {id: row.id})-[b:PROJECT01_TAIL]->
      (t:Project01Entity {id: row.old_tail})
MATCH (h)-[r]->(t)
WHERE e.head = row.old_head AND e.tail = row.old_tail AND e.relation = row.old_relation
  AND r.evidence_id = row.id AND type(r) = row.old_relation
DELETE a, b, r, e;
