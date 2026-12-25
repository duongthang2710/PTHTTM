// Generated from the existing attributed KG. Data CSVs are in neo4j/data.
// Copy those CSVs to the Neo4j import directory for cypher-shell.
// python run.py neo4j uses the same statements with parameterized CSV batches.

// Schema for the existing Project01 knowledge graph.
CREATE CONSTRAINT project01_entity_id IF NOT EXISTS FOR (e:Project01Entity) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT project01_evidence_id IF NOT EXISTS FOR (e:Project01Evidence) REQUIRE e.id IS UNIQUE;
CREATE FULLTEXT INDEX project01_evidence_text IF NOT EXISTS FOR (e:Project01Evidence) ON EACH [e.text];
CREATE FULLTEXT INDEX project01_evidence_search_v3 IF NOT EXISTS FOR (e:Project01Evidence) ON EACH [e.search_text];
CREATE VECTOR INDEX project01_evidence_vector IF NOT EXISTS FOR (e:Project01Evidence) ON e.embedding OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}};

// Remove only the previous triple with matching endpoints, relation and source ID.
LOAD CSV WITH HEADERS FROM 'file:///project01_cleanup.csv' AS row
MATCH (h:Project01Entity {id: row.old_head})-[a:PROJECT01_HEAD]->
      (e:Project01Evidence {id: row.id})-[b:PROJECT01_TAIL]->
      (t:Project01Entity {id: row.old_tail})
MATCH (h)-[r]->(t)
WHERE e.head = row.old_head AND e.tail = row.old_tail AND e.relation = row.old_relation
  AND r.evidence_id = row.id AND type(r) = row.old_relation
DELETE a, b, r, e;

LOAD CSV WITH HEADERS FROM 'file:///project01_entities.csv' AS row
MERGE (n:Project01Entity {id: row.id})
ON CREATE SET n.aliases = []
SET n.name = row.name, n.kind = row.kind;

LOAD CSV WITH HEADERS FROM 'file:///project01_aliases.csv' AS row
MATCH (n:Project01Entity {id: row.id})
SET n.aliases = CASE WHEN row.alias IN coalesce(n.aliases, [])
                    THEN n.aliases ELSE coalesce(n.aliases, []) + row.alias END;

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

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_POSSIBLE_CAUSE'
MERGE (h)-[r:HAS_POSSIBLE_CAUSE {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_LABEL_RESTRICTION'
MERGE (h)-[r:HAS_LABEL_RESTRICTION {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'OBSERVED_AT'
MERGE (h)-[r:OBSERVED_AT {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_MONITORING_THRESHOLD'
MERGE (h)-[r:HAS_MONITORING_THRESHOLD {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'IS_A'
MERGE (h)-[r:IS_A {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'AFFECTS_RECEPTOR'
MERGE (h)-[r:AFFECTS_RECEPTOR {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_SYMPTOM'
MERGE (h)-[r:HAS_SYMPTOM {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_RISK_FACTOR'
MERGE (h)-[r:HAS_RISK_FACTOR {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_COMPLICATION'
MERGE (h)-[r:HAS_COMPLICATION {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'DIAGNOSED_BY'
MERGE (h)-[r:DIAGNOSED_BY {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'TREATED_BY'
MERGE (h)-[r:TREATED_BY {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'PREVENTED_BY'
MERGE (h)-[r:PREVENTED_BY {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_SIDE_EFFECT'
MERGE (h)-[r:HAS_SIDE_EFFECT {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'CONTRAINDICATED_IN'
MERGE (h)-[r:CONTRAINDICATED_IN {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'BELONGS_TO'
MERGE (h)-[r:BELONGS_TO {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_DIETARY_CONTEXT'
MERGE (h)-[r:HAS_DIETARY_CONTEXT {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_DIETARY_GOAL'
MERGE (h)-[r:HAS_DIETARY_GOAL {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'MONITORED_BY'
MERGE (h)-[r:MONITORED_BY {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'SCREENED_BY'
MERGE (h)-[r:SCREENED_BY {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'AFFECTS_TEST_RESULT'
MERGE (h)-[r:AFFECTS_TEST_RESULT {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_PRECAUTION'
MERGE (h)-[r:HAS_PRECAUTION {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'INTERACTS_WITH'
MERGE (h)-[r:INTERACTS_WITH {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'INCREASES_RISK_OF'
MERGE (h)-[r:INCREASES_RISK_OF {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'ASSOCIATED_WITH'
MERGE (h)-[r:ASSOCIATED_WITH {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'HAS_ACTIVE_INGREDIENT'
MERGE (h)-[r:HAS_ACTIVE_INGREDIENT {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

MATCH (h:Project01Entity)-[:PROJECT01_HEAD]->(e:Project01Evidence)-[:PROJECT01_TAIL]->(t:Project01Entity)
WHERE e.relation = 'INHIBITS'
MERGE (h)-[r:INHIBITS {evidence_id: e.id}]->(t) SET r.url=e.url, r.text=e.text;

UNWIND ["Disease:bat thuong hap thu glucose galactose", "Disease:benh amyloidosis tim", "Disease:benh co tim han che", "Disease:benh co tim phi dai", "Disease:benh dai thao duong type 2", "Disease:benh dong mach vanh", "Disease:benh ly ve tim mach nhu nhoi mau co tim benh mach vanh tai bien mach mau nao", "Disease:benh ly vong mac", "Disease:benh nhan dang loc mau", "Disease:benh than man tinh", "Disease:benh tieu duong tuyp 2", "Disease:benh tieu duong type 2", "Disease:benh vong mac tieu duong", "Disease:bien chung cua benh", "Disease:bien chung lien quan den benh tieu duong", "Disease:bien chung lien quan den tieu duong", "Disease:cac benh ly noi khoa", "Disease:cac benh ly vong mac", "Disease:cac tinh trang lam hong cau song ngan hon binh thuong", "Disease:cao huyet ap", "Disease:cat cut chi duoi", "Disease:cat lach", "Disease:con dau tim", "Disease:dai thao duong thai ky", "Disease:dai thao duong tip 2", "Disease:dai thao duong typ 1", "Disease:dai thao duong typ 2", "Disease:dai thao duong type 1", "Disease:dai thao duong type 2", "Disease:duong huyet luc doi", "Disease:glucose", "Disease:ha glucose mau", "Disease:hba1c", "Disease:hon me nhiem toan lactic", "Disease:hong cau hinh liem", "Disease:huyet ap", "Disease:huyet ap cao", "Disease:mach mau khac", "Disease:mot so thuoc dieu tri", "Disease:nhiem acid ceton do dai thao duong", "Disease:nhiem trung tim", "Disease:phau thuat thu thuat", "Disease:roi loan chuc nang than", "Disease:roi loan chuyen hoa lipid mau", "Disease:roi loan dung nap galactose", "Disease:sau truyen mau", "Disease:su dung lieu cao vitamin c", "Disease:su dung lieu cao vitamin e", "Disease:suy gan nang", "Disease:suy than man tinh", "Disease:suy than nang", "Disease:suy tuyen thuong than", "Disease:thai ky", "Disease:thalassemia", "Disease:thieu lapp lactase", "Disease:thieu mau", "Disease:thieu mau tan mau", "Disease:thieu sat", "Disease:tieu duong tuyp 1", "Disease:tieu duong type 1", "Disease:viem noi tam mac", "Drug:ca", "Drug:dau ca", "Drug:dau do", "Drug:dau oliu", "Drug:gliclazid", "Drug:lac", "Drug:ruou", "Drug:sglt2i", "Drug:thit bo", "Drug:thit gia cam", "Drug:thit lon", "Drug:thuoc dong van glp1", "Drug:thuy hai san", "Drug:vung", "DrugClass:cay ghep te bao beta", "DrugClass:forxiga", "DrugClass:gliclazid", "DrugClass:lieu phap te bao goc", "DrugClass:thuoc", "Lifestyle:bo thuoc la", "Lifestyle:boi loi", "Lifestyle:chat beo lanh manh", "Lifestyle:che do an uong", "Lifestyle:che do an uong hang ngay", "Lifestyle:che do an uong nen bao gom nhieu loai thuc pham co chat beo khong bao hoa", "Lifestyle:chia bua an hop ly", "Lifestyle:chia nho bua an", "Lifestyle:dau oliu", "Lifestyle:dau olive", "Lifestyle:di bo 10 15 phut sau bua an dac biet sau bua trua", "Lifestyle:dieu chinh loi song", "Lifestyle:dieu chinh luong protein", "Lifestyle:giu can nang ly tuong", "Lifestyle:han che do ngot", "Lifestyle:han che toi da cac chat beo khong bao hoa", "Lifestyle:hoat dong the chat", "Lifestyle:hut thuoc", "Lifestyle:it nhat 150 phut moi tuan", "Lifestyle:khong hut la chu dong va thu dong", "Lifestyle:khong hut thuoc", "Lifestyle:kiem soat cang thang", "Lifestyle:kiem soat luong carbohydrate", "Lifestyle:kiem tra dinh ky", "Lifestyle:kiem tra suc khoe dinh ky", "Lifestyle:lac", "Lifestyle:loi song", "Lifestyle:luong con vua phai", "Lifestyle:luyen tap the duc", "Lifestyle:moi 30 phut", "Lifestyle:phac do dieu tri", "Lifestyle:phuong phap dieu tri", "Lifestyle:qua oc cho", "Lifestyle:sinh hoat", "Lifestyle:tam soat dinh ky", "Lifestyle:tap luyen the duc", "Lifestyle:tap the duc deu dan", "Lifestyle:theo doi chat che duong huyet", "Lifestyle:thoi quen an uong", "Lifestyle:thuc pham giau chat xo", "Lifestyle:uong nhieu ruou bia", "Lifestyle:uong nuoc", "Precaution:suy gan nang", "RiskFactor:ca hai gioi", "RiskFactor:che do an uong", "RiskFactor:chi so duong huyet cao", "RiskFactor:de khang insulin", "RiskFactor:do tuoi tren 40", "RiskFactor:duong huyet", "RiskFactor:duong huyet cao", "RiskFactor:duong huyet kho kiem soat", "RiskFactor:hba1c anh huong den ket qua", "RiskFactor:hba1c sai lech ket qua", "RiskFactor:hba1c tang gia", "RiskFactor:hba1c tang hoac giam khong phan anh dung duong huyet", "RiskFactor:hba1c thap hon so voi thuc te", "RiskFactor:he mien dich cua co the", "RiskFactor:he thong mien dich", "RiskFactor:hormone estrogen progesterone", "RiskFactor:hut thuoc", "RiskFactor:huyet ap cao", "RiskFactor:it van dong", "RiskFactor:loi song it van dong", "RiskFactor:moi dieu chinh phac do dieu tri", "RiskFactor:nguoi truong thanh", "RiskFactor:protein nieu", "RiskFactor:roi loan chuyen hoa duong mo va tinh trang viem man tinh", "RiskFactor:roi loan chuyen hoa lam tang duong huyet", "RiskFactor:sinh hoat", "RiskFactor:suy than", "RiskFactor:tang duong huyet", "RiskFactor:tang glucose huyet", "RiskFactor:tang lipid mau", "RiskFactor:thua can hay beo phi", "RiskFactor:thua can hoac beo phi", "RiskFactor:tien su gia dinh co nguoi mac benh tieu duong", "RiskFactor:tien su gia dinh mac tieu duong", "RiskFactor:tuyen tuy", "RiskFactor:virus", "RiskFactor:yeu to nguy co", "SideEffect:giam luong glucose bai tiet", "SideEffect:giam nong do lithi trong mau", "SideEffect:noi may day", "SideEffect:tang bai tiet lithi o than", "SideEffect:tang nong do va thoi gian tiep xuc", "Symptom:boi nhiem", "Symptom:dau tim", "Symptom:de lai seo xau", "Symptom:di tieu nhieu", "Symptom:di tieu nhieu lan", "Symptom:khat nuoc nhieu", "Symptom:khong co du duong glucose trong mau", "Symptom:lau lanh vet thuong", "Symptom:luong glucose trong mau cao qua muc", "Symptom:mac cac benh ly tim mach", "Symptom:mat ngu", "Symptom:met", "Symptom:mo mat", "Symptom:ngung tiet insulin", "Symptom:sung tay", "Symptom:tang tiet adrenalin", "Symptom:tang tiet cac hormone dieu hoa khac nhu glucagon adrenalin cortison acth va gh", "Symptom:thi luc mo", "Symptom:ton thuong cau than", "Symptom:trieu chung tieu duong giai doan dau", "Symptom:vet thuong kho lanh", "Test:chi so duong huyet tien tieu duong", "Test:dinh luong hba1c", "Test:duong huyet doi", "Test:duong huyet luc doi fpg", "Test:duong huyet o thoi diem bat ky", "Test:glucose luc doi", "Test:glucose ngau nhien", "Test:xet nghiem dung nap glucose duong uong", "Test:xet nghiem duong huyet luc doi", "Test:xet nghiem duong huyet o thoi diem bat ky", "Test:xet nghiem glucose huyet tuong o thoi diem sau 2 gio lam nghiem phap dung nap glucose duong uong", "Test:xet nghiem glucose huyet tuong o thoi diem sau 2 gio lam nghiem phap dung nap glucose duong uong ogtt", "Test:xet nghiem hba1c"] AS retired_id
MATCH (n:Project01Entity {id: retired_id}) WHERE NOT (n)--() DELETE n;

CALL db.awaitIndexes(60);
