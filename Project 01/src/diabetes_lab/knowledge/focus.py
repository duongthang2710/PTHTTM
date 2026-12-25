"""Constrain hybrid search by the subject and relation the question asks for."""

import re
from dataclasses import dataclass

from .schema import normalized


def canonical(text):
    text = normalized(text).replace("tieu duong", "dai thao duong")
    text = re.sub(r"\bvitamin b (\d+)\b", r"vitamin b\1", text)
    return re.sub(r"\b(?:type|tip|typ|tuyp) ([12])\b", r"tuyp \1", text)


def product_name(text):
    return re.sub(r" (?:mr |xr )?\d+ ?mg$", "", canonical(text))


def mentions(phrase, query):
    return bool(phrase) and f" {phrase} " in f" {query} "


def available_for_advice(record):
    # Retain these two product excerpts for provenance and manual review only.
    if (
        record.get("relation") == "HAS_LABEL_RESTRICTION"
        or record.get("id") == "EVef01b9d136"
    ):
        return False
    # Includes sibling edges sharing a list with the withdrawn product.
    return (
        "troglitazone"
        not in (record["text"] + " " + record.get("tail_name", "")).casefold()
    )


DRUG_TOPICS = (
    (
        r"nhiem (?:trung|khuan) duong tiet nieu|nhiem trung tiet nieu",
        r"nhiem (trung|khuan) (duong )?tiet nieu",
    ),
    (
        r"nhiem (?:trung|khuan) (?:duong )?sinh duc",
        r"nhiem (trung|khuan) (duong )?sinh duc",
    ),
    (r"nhiem trung|nhiem khuan", r"nhiem trung|nhiem khuan"),
    (r"vitamin b12|b12", r"vitamin b12"),
    (
        r"tren da|di ung|phat ban|noi ban|ngua",
        r"phat ban|ngua|may day|noi ban|do da|bong nuoc|ban may day",
    ),
    (r"thi giac|mat", r"thi giac|thi luc|roi loan mat"),
    (r"tieu hoa|da day", r"tieu hoa|buon non|tieu chay|da day|tao bon|dau bung"),
    (r"ha duong huyet", r"ha duong huyet|ha glucose mau"),
)


@dataclass(frozen=True)
class Focus:
    relation: str | None = None
    subject: str = ""
    topic: str = ""
    subtype: str = ""
    query: str = ""
    detail: str = ""

    def bonus(self, row):
        """None means an incompatible edge, zero means ordinary hybrid ranking."""
        rel = row["relation"]
        head = canonical(row["head_name"]).removeprefix("benh ")
        tail = canonical(row["tail_name"])
        text = canonical(row["text"])
        if self.topic == "neuropathy":
            # Disease-specific symptom evidence explains the complication.
            if (
                rel == "HAS_SYMPTOM"
                and head == "ton thuong than kinh"
                and "dai thao duong" in canonical(row["title"])
            ):
                return 1.7
            if rel == "HAS_SYMPTOM" and head == "than kinh dai thao duong":
                return 1.4 if "cam giac" in text else 0.4
            if rel != "HAS_COMPLICATION" or "than kinh" not in tail:
                return None
        if self.relation and rel != self.relation:
            return None
        if self.topic == "interaction":
            product = product_name(head)
            if not mentions(product, self.query):
                return None
            if mentions(tail, self.query):
                return 1.0
            # A single evidence record may cover several partners. Require
            # the named partner in both the actual text and its entity.
            for partner in re.split(r" (?:va|hoac) ", tail):
                partner = partner.removeprefix("thuoc loi tieu ").removeprefix("thuoc ")
                if mentions(partner, self.query) and mentions(partner, text):
                    return 1.0
            # Never substitute a different partner for a named combination.
            if re.search(
                r"\b(voi|va|cung) (?!thuoc nao|gi\b)", self.query
            ) or re.search(r"\b[a-z]+\d{2,}\b", self.query):
                return None
            return 0.1
        if self.topic == "test_context":
            context = re.sub(r"^(sau |su dung lieu cao |benh )", "", head)
            return 1.0 if f" {context} " in f" {self.query} " else 0.0
        if self.topic == "drug":
            if not self.subject or product_name(head) != self.subject:
                return None
            if rel == "CONTRAINDICATED_IN" and "chong chi dinh" not in normalized(
                row["title"]
            ):
                return None
            if self.detail and not re.search(r"\b(?:" + self.detail + r")\b", text):
                return None
            if len(tail) > 4 and mentions(tail, self.query):
                return 1.5
            if self.detail and re.search(r"\b(?:" + self.detail + r")\b", tail):
                return 1.0
            return 0.32
        if self.subject and self.subject != "dai thao duong" and head != self.subject:
            return None
        if self.topic == "hypoglycemia":
            if "san phu" in text or "thai ky" in text:
                return None
            if "ha duong huyet" in text or "trieu chung khac" in text:
                return 1.2
            return 0.25 if "hoac" in text else 0.1
        if self.topic == "renal" and not re.search(r"\bthan\b(?! kinh)", tail):
            return None
        if self.topic == "ogtt":
            if "dung nap" not in tail + " " + text:
                return None
            if (
                "sau bao lau" in self.query
                or "may gio" in self.query
                or "thoi diem" in self.query
            ):
                if not re.search(r"\b(2 gio|hai gio|120 phut)\b", text):
                    return None
                return 1.3 if "lay mau" in text else 0.35
        if self.topic == "activity" and not re.search(
            r"\b(it van dong|luoi van dong|thieu van dong|khong tap the duc)\b", tail
        ):
            return None
        if self.topic == "heart" and not re.search(
            r"\b(tim mach|co tim|mach vanh|suy tim)\b", tail + " " + text
        ):
            return None
        if self.topic == "monitoring" and "duong huyet" not in tail:
            return None
        if self.topic == "monitoring" and "phong ngua" in self.query and "tuyp" in head:
            return None
        if rel == "HAS_DIETARY_GOAL" and self.query:
            goal = tail.removeprefix("khong lam gia tang nguy co ")
            return 1.0 if goal in self.query else 0
        if self.topic in ("a1c", "a1c_meaning"):
            if "a1c" not in text:
                return None
            if re.search(r"(?:hb)?a1c (?:la cong cu|phan anh|giup|cho biet)", text):
                return 0.8 if self.topic == "a1c_meaning" else 0.15
            if self.topic == "a1c_meaning":
                return None
            return 0.12 if row.get("props") else 0
        if self.subject == "dai thao duong":
            if head not in {
                "dai thao duong",
                "dai thao duong tuyp 1",
                "dai thao duong tuyp 2",
            }:
                return None
            if self.subtype and (
                ("tuyp" in head and self.subtype not in head)
                or any(t in text and t != self.subtype for t in ("tuyp 1", "tuyp 2"))
            ):
                return None
        if self.topic == "heart":
            if text.startswith("tu do ") or "gay la" in text:
                return None
            return 0.65 if "tim mach" in text and "bien chung" in text else 0.1
        if self.topic == "eye" and not re.search(
            r"\b(mat|vong mac|thuy tinh the|thi luc|mu loa)\b", tail
        ):
            return None
        if self.topic == "smoking" and "hut thuoc" not in tail:
            return None
        if self.topic == "neuropathy":
            return 0.15
        if self.topic == "renal" and tail in {
            "suy than man tinh",
            "ton thuong cau than",
            "benh than",
        }:
            return 1.25 if "mach mau" in text else 1.0
        if (
            self.query
            and tail not in {"che do an", "an uong", "dinh duong"}
            and len(tail) >= 3
            and mentions(tail, self.query)
        ):
            return 1.0 + 0.1 * len(tail.split())
        if self.topic == "diet" and rel == "HAS_DIETARY_CONTEXT":
            # Match a food even when the entity also encodes a qualifier such as "bỏ da".
            food = re.sub(r" (?:bo da|it mo)$", "", tail)
            if food != tail and len(food.split()) >= 2 and mentions(food, self.query):
                return 1.2
        if self.topic == "diet" and rel != "HAS_DIETARY_CONTEXT":
            if (
                "phong tranh" in text
                or "thuoc" in text
                or not row["tail"].startswith("Lifestyle:")
                or not re.search(
                    r"\b(che do an|an uong|dinh duong|chat xo|rau|thuc pham|tinh bot)\b",
                    tail + " " + text,
                )
            ):
                return None
            if re.search(r"\b(rau|trai cay|chat xo|can bang)\b", text):
                return 0.35
        if self.relation == "HAS_RISK_FACTOR":
            if (
                "khong lam gia tang" in text
                or (
                    "gay tinh trang khang insulin" in text
                    and "dai thao duong" not in text
                )
                or tail == "duong huyet"
                or "tang nguy co mac cac benh" in text
            ):
                return None
            if (
                self.topic == "smoking"
                and "hut thuoc" in text
                and "dai thao duong" in text
            ):
                return 0.65
            if "nguy co" in text or "nguy co" in normalized(row["title"]):
                return 0.28 + (0.16 if self.subtype and self.subtype in head else 0)
        if self.relation == "HAS_SYMPTOM" and (
            "la tinh trang" in text
            or "khong co cac trieu chung tren" in text
            or (self.subtype and self.subtype not in head)
        ):
            return None
        if self.subtype and self.subtype in head:
            return 0.35
        return 0.10 if self.subject and head == self.subject else 0.0


def query_focus(query, drugs):
    q = canonical(query)
    if "tuong tac" in q:
        return Focus("INTERACTS_WITH", topic="interaction", query=q)
    if "benh van tim" in q and any(
        k in q for k in ("la gi", "thuoc nhom", "loai benh")
    ):
        return Focus("IS_A", subject="van tim")
    if (
        "khang insulin" in q
        and "beo phi" in q
        and any(k in q for k in ("lien he", "lien quan", "quan he"))
    ):
        return Focus("ASSOCIATED_WITH", subject="khang insulin")
    if any(k in q for k in ("estrogen", "progesterone")) and any(
        k in q for k in ("thai ky", "mang thai", "thu the insulin")
    ):
        return Focus("AFFECTS_RECEPTOR")
    for concept, rel in [
        ("chong chi dinh", "CONTRAINDICATED_IN"),
        ("tac dung phu", "HAS_SIDE_EFFECT"),
        ("phan ung phu", "HAS_SIDE_EFFECT"),
        ("tac dung khong mong muon", "HAS_SIDE_EFFECT"),
    ]:
        if concept in q:
            drug = max(
                (product_name(d) for d in drugs if mentions(product_name(d), q)),
                key=len,
                default="",
            )
            detail = (
                next(
                    (
                        pattern
                        for term, pattern in DRUG_TOPICS
                        if re.search(r"\b(?:" + term + r")\b", q)
                    ),
                    "",
                )
                if rel == "HAS_SIDE_EFFECT"
                else ""
            )
            return Focus(rel, drug, "drug", query=q, detail=detail)
    if "a1c" in q:
        if re.search(r"\b(anh huong|sai lech|tang gia|giam gia)\b", q):
            return Focus("AFFECTS_TEST_RESULT", topic="test_context", query=q)
        meaning = any(
            t in q for t in ("y nghia", "la gi", "phan anh", "giai thich", "cho biet")
        ) and not re.search(r"\b\d+(?: \d+)?\b", q)
        return Focus("DIAGNOSED_BY", topic="a1c_meaning" if meaning else "a1c")
    subject = (
        "dai thao duong"
        if "dai thao duong" in q
        and not re.search(r"\b(tien dai thao duong|thai ky)\b", q)
        else ""
    )
    subtype = next((t for t in ("tuyp 1", "tuyp 2") if t in q), "")
    diet = any(t in q for t in ("che do an", "dinh duong", "an uong"))
    if "dung nap glucose" in q or "ogtt" in q:
        return Focus("DIAGNOSED_BY", topic="ogtt", query=q)
    if re.search(r"\b(ha duong huyet|ha glucose mau|tut duong huyet)\b", q) and any(
        w in q for w in ("trieu chung", "bieu hien", "dau hieu", "nhan biet")
    ):
        return Focus("HAS_SYMPTOM", "ha duong huyet", "hypoglycemia", query=q)
    if (
        subject
        and "than kinh" in q
        and ("bien chung" in q or "benh than kinh" in q or "ton thuong" in q)
    ):
        return Focus(subject=subject, topic="neuropathy", subtype=subtype, query=q)
    if subject and "bien chung" in q and re.search(r"\bthan\b(?! kinh)", q):
        return Focus("HAS_COMPLICATION", subject, "renal", subtype, query=q)
    if subject and "bien chung" in q and "tim mach" in q:
        return Focus("HAS_COMPLICATION", subject, "heart", subtype)
    if "tim mach" in q and not subject:
        if diet:
            return Focus("HAS_DIETARY_CONTEXT", "tim mach", query=q)
        if "hut thuoc" in q:
            return Focus("HAS_RISK_FACTOR", "tim mach", "smoking", query=q)
        if re.search(
            r"\b(it van dong|luoi van dong|thieu van dong|khong tap the duc)\b", q
        ):
            return Focus("HAS_RISK_FACTOR", "tim mach", "activity", query=q)
        if "nguy co" in q and "phong ngua" not in q:
            return Focus("HAS_RISK_FACTOR", "tim mach", query=q)
        if "chan doan" in q or "dien tam do" in q:
            return Focus("DIAGNOSED_BY", "tim mach", query=q)
        subject = "tim mach"
    if "tien dai thao duong" in q and diet:
        return Focus("TREATED_BY", "tien dai thao duong", "diet", query=q)
    if subject and diet and ("muc tieu" in q or "khong lam tang" in q):
        return Focus("HAS_DIETARY_GOAL", subject, query=q)
    if "duong huyet" in q and any(t in q for t in ("theo doi", "kiem tra dinh ky")):
        return Focus("MONITORED_BY", subject, "monitoring", query=q)
    if subject and (
        re.search(r"\bmắt\b", query.lower())
        or re.search(r"\b(thi luc|vong mac|bien chung mat)\b", q)
    ):
        return Focus("HAS_COMPLICATION", subject, "eye", subtype)
    if subject and "hut thuoc" in q and "khong hut thuoc" not in q:
        return Focus("HAS_RISK_FACTOR", subject, "smoking", subtype)
    if "xet nghiem" in q and "nuoc tieu" in q:
        return Focus("DIAGNOSED_BY", query=q)
    if "tien dai thao duong" in q and ("tam soat" in q or "sang loc" in q):
        return Focus(subject="tien dai thao duong", query=q)
    if "ha duong huyet" in q and "nguy co" in q:
        return Focus("HAS_RISK_FACTOR", "ha duong huyet", query=q)
    if subject and diet:
        return Focus(subject=subject, topic="diet", subtype=subtype, query=q)
    for phrases, rel in [
        (("trieu chung", "dau hieu", "bieu hien"), "HAS_SYMPTOM"),
        (("bien chung",), "HAS_COMPLICATION"),
        (("phong ngua", "phong tranh", "ngan ngua"), "PREVENTED_BY"),
        (("nguy co",), "HAS_RISK_FACTOR"),
    ]:
        if any(p in q for p in phrases):
            return Focus(rel, subject, subtype=subtype)
    return Focus(subject=subject, subtype=subtype)
