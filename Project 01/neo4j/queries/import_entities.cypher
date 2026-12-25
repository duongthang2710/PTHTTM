LOAD CSV WITH HEADERS FROM 'file:///project01_entities.csv' AS row
MERGE (n:Project01Entity {id: row.id})
ON CREATE SET n.aliases = []
SET n.name = row.name, n.kind = row.kind;
