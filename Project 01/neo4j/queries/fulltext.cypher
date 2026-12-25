CALL db.index.fulltext.queryNodes('project01_evidence_search_v3', $query)
YIELD node, score
RETURN node.id AS id, score ORDER BY score DESC, id LIMIT $limit;
