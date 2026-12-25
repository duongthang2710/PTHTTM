"""Corpus-derived phrase matches for the existing hybrid retriever."""

import re
from collections import Counter, defaultdict

from .focus import canonical, mentions, product_name

# Ignore question scaffolding and concepts already handled by the topic filter.
_GENERIC = re.compile(
    r"\b(?:tai lieu|bai viet|muc nao|thong tin|theo nguon|cho biet|nhac den|"
    r"tac dung phu|tac dung khong mong muon|phan ung phu|trieu chung|bieu hien|"
    r"dau hieu|bien chung|phong ngua|nguy co|yeu to|che do an|dinh duong|"
    r"dai thao duong|tuyp [12]|tim mach|chan doan|suc khoe|nguoi benh|"
    r"benh nhan|tac dong|anh huong|lien quan|the nao|nhu the|su dung|"
    r"truong hop|duoc ghi nhan|cua|bao gom|nhung|nhung gi|duoc|nao|gi|"
    r"cung cap|giup|xuat hien|chi tiet|tim hieu|cho vi du|hay ke|tac dung|"
    r"dung de|vi sao|co the|can luu y|giai thich|nguyen nhan)\b"
)
_SKIP = {
    "co",
    "la",
    "va",
    "hay",
    "hoac",
    "tai",
    "tu",
    "cua",
    "khi",
    "voi",
    "mot",
    "cac",
    "bi",
    "o",
    "tren",
    "ve",
    "den",
    "trong",
    "sau",
    "cho",
    "khong",
    "benh",
    "thuoc",
    "nay",
}


def phrases(value):
    for part in _GENERIC.split(value):
        words = part.split()
        for n in (1, 2, 3, 4):
            for i in range(len(words) - n + 1):
                tokens = words[i : i + n]
                if tokens[0] in _SKIP or tokens[-1] in _SKIP:
                    continue
                if n == 1 and (len(tokens[0]) < 3 or tokens[0].isdigit()):
                    continue
                yield " ".join(tokens)


class PhraseIndex:
    def __init__(self, evidence):
        self.postings = defaultdict(list)
        self.tail = {}
        self.head = {}
        self.products = set()
        for row in evidence:
            eid = row["id"]
            text = canonical(row["text"])
            tail = self.tail[eid] = canonical(row["tail_name"])
            head = self.head[eid] = product_name(row["head_name"])
            if row["head"].startswith("Drug:"):
                self.products.add(head)
            for phrase in set(phrases(text)) | set(phrases(tail)):
                self.postings[phrase].append(eid)

    def match(self, query):
        q = canonical(query)
        # Normalize concept families, independently of the question wording.
        if "mo mau" in q or "lipid mau" in q:
            q += " hdl triglyceride"
        if "sau bua an" in q:
            q += " sau an"
        if "mri" in q:
            q += " cong huong tu"
        products = {p for p in self.products if mentions(p, q)}
        strengths = Counter()
        covered = Counter()
        for phrase in set(phrases(q)) - products:
            ids = self.postings.get(phrase, ())
            if not ids or len(ids) > 65:
                continue
            words = len(phrase.split())
            if words == 1 and (
                len(ids) > 12
                or len(phrase) < 4
                and phrase not in {"mri", "hdl", "ldl", "ast", "alt", "bmi"}
            ):
                continue
            weight = min(1.65, 0.30 * words + 0.78 / (1 + len(ids) / 10))
            if words == 1 and phrase in {"mri", "hdl", "ldl", "ast", "alt", "bmi"}:
                weight += 0.7
            for eid in ids:
                score = weight + 0.18 * mentions(phrase, self.tail[eid])
                strengths[eid] = max(strengths[eid], score)
                covered[eid] += weight
        scores = {
            eid: val + min(0.6, 0.12 * covered[eid]) for eid, val in strengths.items()
        }
        return scores, products
