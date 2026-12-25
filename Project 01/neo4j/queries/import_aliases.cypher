LOAD CSV WITH HEADERS FROM 'file:///project01_aliases.csv' AS row
MATCH (n:Project01Entity {id: row.id})
SET n.aliases = CASE WHEN row.alias IN coalesce(n.aliases, [])
                    THEN n.aliases ELSE coalesce(n.aliases, []) + row.alias END;
