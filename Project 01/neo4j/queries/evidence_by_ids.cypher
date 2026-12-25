UNWIND $ids AS evidence_id
MATCH (e:Project01Evidence {id: evidence_id})
RETURN e.id AS id, e.head AS head, e.tail AS tail, e.head_name AS head_name,
       e.tail_name AS tail_name, e.relation AS relation, e.text AS text,
       e.title AS title, e.url AS source_url, e.origin AS origin,
       e.props_json AS props_json;
