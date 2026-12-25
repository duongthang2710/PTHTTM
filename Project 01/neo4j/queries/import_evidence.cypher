LOAD CSV WITH HEADERS FROM 'file:///project01_evidence.csv' AS row
MATCH (h:Project01Entity {id: row.head}), (t:Project01Entity {id: row.tail})
MERGE (e:Project01Evidence {id: row.id})
SET e.head = row.head, e.tail = row.tail, e.head_name = row.head_name,
    e.tail_name = row.tail_name, e.relation = row.relation, e.text = row.text,
    e.title = row.title, e.url = row.url, e.origin = row.origin,
    e.props_json = row.props_json, e.search_text = row.search_text,
    e.embedding = CASE WHEN coalesce(row.embedding, '') = '' THEN []
                       ELSE [v IN split(row.embedding, '|') | toFloat(v)] END
MERGE (h)-[:PROJECT01_HEAD]->(e)
MERGE (e)-[:PROJECT01_TAIL]->(t);
