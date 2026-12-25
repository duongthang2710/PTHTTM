CALL db.index.vector.queryNodes('project01_evidence_vector', $limit, $embedding)
YIELD node, score
RETURN node.id AS id, score ORDER BY score DESC, id;
