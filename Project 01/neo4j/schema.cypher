// Schema for the existing Project01 knowledge graph.
CREATE CONSTRAINT project01_entity_id IF NOT EXISTS FOR (e:Project01Entity) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT project01_evidence_id IF NOT EXISTS FOR (e:Project01Evidence) REQUIRE e.id IS UNIQUE;
CREATE FULLTEXT INDEX project01_evidence_text IF NOT EXISTS FOR (e:Project01Evidence) ON EACH [e.text];
CREATE FULLTEXT INDEX project01_evidence_search_v3 IF NOT EXISTS FOR (e:Project01Evidence) ON EACH [e.search_text];
CREATE VECTOR INDEX project01_evidence_vector IF NOT EXISTS FOR (e:Project01Evidence) ON e.embedding OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}};
