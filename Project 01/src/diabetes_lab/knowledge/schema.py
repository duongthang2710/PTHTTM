import re
import unicodedata

from pydantic import BaseModel, Field

DOMAINS = {
    "HAS_POSSIBLE_CAUSE": ({"Disease"}, {"Disease"}),
    "HAS_LABEL_RESTRICTION": ({"Drug"}, {"Precaution"}),
    "OBSERVED_AT": ({"Disease"}, {"Test"}),
    "HAS_MONITORING_THRESHOLD": ({"TestContext"}, {"Test"}),
    "IS_A": ({"Disease"}, {"Disease"}),
    "AFFECTS_RECEPTOR": ({"PhysiologicalContext"}, {"Target"}),
    "HAS_SYMPTOM": ({"Disease"}, {"Symptom"}),
    "HAS_RISK_FACTOR": ({"Disease"}, {"RiskFactor", "Disease"}),
    "HAS_COMPLICATION": ({"Disease"}, {"Disease"}),
    "DIAGNOSED_BY": ({"Disease"}, {"Test"}),
    "TREATED_BY": ({"Disease"}, {"Drug", "DrugClass", "Lifestyle"}),
    "PREVENTED_BY": ({"Disease"}, {"Lifestyle"}),
    "HAS_SIDE_EFFECT": ({"Drug", "DrugClass"}, {"SideEffect"}),
    "CONTRAINDICATED_IN": ({"Drug", "DrugClass"}, {"Disease"}),
    "BELONGS_TO": ({"Drug"}, {"DrugClass"}),
    "HAS_DIETARY_CONTEXT": ({"Disease"}, {"Lifestyle"}),
    "HAS_DIETARY_GOAL": ({"Disease"}, {"Lifestyle"}),
    "MONITORED_BY": ({"Disease"}, {"Test"}),
    "SCREENED_BY": ({"Disease"}, {"Test"}),
    "AFFECTS_TEST_RESULT": ({"TestContext"}, {"Test"}),
    "HAS_PRECAUTION": ({"Drug", "DrugClass"}, {"Precaution"}),
    "INTERACTS_WITH": ({"Drug"}, {"Drug", "DrugClass", "Substance"}),
    "INCREASES_RISK_OF": ({"Disease"}, {"Disease"}),
    "ASSOCIATED_WITH": ({"Disease"}, {"Disease"}),
    "HAS_ACTIVE_INGREDIENT": ({"Drug"}, {"Drug"}),
    "INHIBITS": ({"Drug"}, {"Target"}),
}


def normalized(text):
    text = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return re.sub(
        r"[^a-z0-9]+", " ", "".join(c for c in text if unicodedata.category(c) != "Mn")
    ).strip()


ALIASES = {
    "tieu duong": "dai thao duong",
    "benh tieu duong": "dai thao duong",
    "benh dai thao duong": "dai thao duong",
    "tieu duong type 2": "dai thao duong tuyp 2",
    "tieu duong tuyp 2": "dai thao duong tuyp 2",
    "bo hut thuoc": "ngung hut thuoc la",
    "bo hut thuoc la": "ngung hut thuoc la",
}


def entity_key(name, kind):
    key = normalized(name)
    return kind + ":" + ALIASES.get(key, key)


class Triple(BaseModel):
    head: str = Field(min_length=1, max_length=160)
    head_type: str
    relation: str
    tail: str = Field(min_length=1, max_length=160)
    tail_type: str
    evidence: str = Field(min_length=4, max_length=4000)


def validate_record(row):
    t = Triple.model_validate(row)
    if t.relation not in DOMAINS:
        raise ValueError("unknown relation")
    head, tail = DOMAINS[t.relation]
    if t.head_type not in head or t.tail_type not in tail:
        raise ValueError("ontology domain/range mismatch")
    if not str(row.get("source_url", "")).startswith(("https://", "http://", "file:")):
        raise ValueError("missing source")
    return t
