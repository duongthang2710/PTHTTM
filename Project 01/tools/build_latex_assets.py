"""Generate report tables and verbatim excerpts from the actual project artifacts."""

import ast
import collections
import csv
import json
import shutil
import sys
import textwrap
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from diabetes_lab.settings import OUT, REPORT, read_json

ASSETS = REPORT / "latex-assets"
TABLES = ASSETS / "tables"
CODE = ASSETS / "code"
TABLES.mkdir(parents=True, exist_ok=True)
CODE.mkdir(exist_ok=True)
shutil.copy2(
    ROOT.parent / "Assignment5/report/images/generated/ptit.jpg", ASSETS / "ptit.jpg"
)


def escape(text):
    return "".join(
        {
            "\\": r"\textbackslash{}",
            "_": r"\_",
            "%": r"\%",
            "&": r"\&",
            "#": r"\#",
            "{": r"\{",
            "}": r"\}",
        }.get(c, c)
        for c in str(text)
    )


def number(value, digits=4):
    return f"{float(value):.{digits}f}".replace(".", ",")


def pct(value):
    return (
        "--"
        if value is None or __import__("pandas").isna(value)
        else number(100 * float(value), 1) + r"\%"
    )


def table(name, caption, label, headers, rows, widths=None):
    cols = widths or ("l" + "r" * (len(headers) - 1))
    start = (
        (r"\begin{tabularx}{\textwidth}{" + cols + "}")
        if "X" in cols
        else (r"\begin{tabular}{" + cols + "}")
    )
    end = r"\end{tabularx}" if "X" in cols else r"\end{tabular}"
    lines = [
        r"\begin{table}[htbp]\centering\small",
        r"\caption{" + caption + r"}\label{" + label + "}",
        start,
        r"\toprule",
        " & ".join(r"\textbf{" + h + "}" for h in headers) + r"\\\midrule",
    ]
    lines += [" & ".join("{" + str(cell) + "}" for cell in row) + r"\\" for row in rows]
    lines += [r"\bottomrule", end, r"\end{table}"]
    (TABLES / (name + ".tex")).write_text("\n".join(lines) + "\n", encoding="utf-8")


env = read_json(OUT / "environment.json")
table(
    "environment",
    "Môi trường và thư viện đã ghi nhận",
    "tab:environment",
    ["Thành phần", "Phiên bản hoặc lựa chọn"],
    [
        ("Hệ điều hành / Python", "Windows 11 / " + env["python"]),
        ("ML/DL", "scikit-learn 1.7.2; XGBoost 3.4.1; PyTorch 2.11.0 CPU"),
        ("Giải thích model", "SHAP 0.54.1"),
        ("Đồ thị", "NetworkX 3.6.1; Neo4j Community 2026.10.1; Java 25"),
        ("Điều phối", "LangGraph 1.2.20"),
        ("LLM local", "Qwen2.5-0.5B-Instruct; Transformers 5.22.1"),
        ("Embedding", "MiniLM đa ngôn ngữ; sentence-transformers 6.2.0"),
        ("Giao diện / test", "Flask 3.1.2; pytest 9.2.0"),
    ],
    "p{4.8cm}X",
)

features = [
    ("gender", "Phân loại", "Female, Male, Other"),
    ("age", "Số", "Tuổi"),
    ("hypertension", "Nhị phân", "Tiền sử tăng huyết áp"),
    ("heart_disease", "Nhị phân", "Tiền sử bệnh tim"),
    ("smoking_history", "Phân loại", "Lịch sử hút thuốc"),
    ("bmi", "Số", "Chỉ số BMI"),
    ("HbA1c_level", "Số", "HbA1c, đơn vị phần trăm"),
    ("blood_glucose_level", "Số", "Glucose, không ghi context đo trong CSV"),
    ("diabetes", "Nhãn", "0 hoặc 1"),
]
table(
    "features",
    "Các cột của CSV phân loại",
    "tab:features",
    ["Cột", "Kiểu", "Ý nghĩa trong dữ liệu"],
    [(escape(a), b, c) for a, b, c in features],
    "p{4.4cm}p{2cm}X",
)
data = read_json(OUT / "ml/data_summary.json")
table(
    "splits",
    "Vai trò của bốn phần dữ liệu sạch",
    "tab:splits",
    ["Phần", "Số mẫu", "Tỷ lệ xấp xỉ", "Mục đích"],
    [
        (k, f"{v:,}".replace(",", "."), pct(v / data["clean"]), purpose)
        for (k, v), purpose in zip(
            data["split"].items(),
            [
                "Fit model và tiền xử lý",
                "Fit sigmoid",
                "Chọn model và ngưỡng F1",
                "Đánh giá đã giữ riêng",
            ],
        )
    ],
    "p{2.5cm}rrX",
)
groups = list(csv.DictReader((REPORT / "label_vs_hba1c.csv").open(encoding="utf-8")))
table(
    "hba_groups",
    "Tỷ lệ nhãn dương theo nhóm HbA1c trong dữ liệu sạch",
    "tab:hba_groups",
    ["Nhóm HbA1c", "Số mẫu", "Tỷ lệ nhãn 1"],
    [
        (
            escape(r["hba_group"]),
            f"{int(r['count']):,}".replace(",", "."),
            pct(float(r["mean"])),
        )
        for r in groups
    ],
)
table(
    "hyperparameters",
    "Cấu hình các mô hình đã chạy",
    "tab:hyperparameters",
    ["Mô hình", "Tham số chính"],
    [
        ("Logistic Regression", r"max\_iter=400; random\_state=752."),
        ("Random Forest", r"120 cây; min\_samples\_leaf=4; n\_jobs=4; seed 752."),
        (
            "XGBoost",
            "180 cây; depth=4; learning rate 0,07; subsample=0,9; colsample=0,9.",
        ),
        (
            "MLP PyTorch",
            "Lớp ẩn 48--24; dropout 0,15; batch 512; tối đa 24 epoch; AdamW 0,001.",
        ),
    ],
    "p{4cm}X",
)
ml = read_json(OUT / "ml/metrics.json")
names = {
    "logistic": "Logistic",
    "forest": "Random Forest",
    "xgboost": "XGBoost",
    "mlp": "MLP",
}
table(
    "ml_metrics",
    "Kết quả tám cấu hình trên 14.422 mẫu test",
    "tab:ml_metrics",
    ["Bộ", "Mô hình", "AP", "ROC-AUC", "F1", "Precision", "Recall"],
    [
        (r["mode"], names[r["name"]])
        + tuple(
            number(r["test"][k])
            for k in ["pr_auc", "roc_auc", "f1", "precision", "recall"]
        )
        for r in ml
    ],
)
table(
    "brier",
    "Brier trước và sau sigmoid calibration trên test",
    "tab:brier",
    ["Bộ", "Mô hình", "Thô", "Hiệu chỉnh"],
    [
        (
            r["mode"],
            names[r["name"]],
            number(r["raw_brier"]),
            number(r["test"]["brier"]),
        )
        for r in ml
    ],
)
registry = read_json(OUT / "ml/registry.json")
chosen = [r for r in ml if r["name"] == registry[r["mode"]]["model"]]
table(
    "confusion",
    "Ma trận nhầm lẫn của model được chọn cho từng bộ",
    "tab:confusion",
    ["Bộ / model", "TN", "FP", "FN", "TP", "Ngưỡng"],
    [
        (
            r["mode"] + " / " + names[r["name"]],
            *r["test"]["confusion"][0],
            *r["test"]["confusion"][1],
            number(r["threshold"], 3),
        )
        for r in chosen
    ],
)

from diabetes_lab.knowledge.schema import DOMAINS

table(
    "ontology",
    "Các quan hệ và ràng buộc kiểu thực thể",
    "tab:ontology",
    ["Quan hệ", "Loại đầu", "Loại cuối"],
    [
        (escape(k), ", ".join(sorted(v[0])), ", ".join(sorted(v[1])))
        for k, v in DOMAINS.items()
    ],
    "p{5.2cm}p{3cm}X",
)
kg = read_json(OUT / "knowledge/stats.json")
table(
    "kg_stats",
    "Thống kê dựng lại Knowledge Graph",
    "tab:kg_stats",
    ["Hạng mục", "Số lượng"],
    [
        ("Raw records", 1202),
        ("Thực thể", kg["entities"]),
        ("Quan hệ / evidence", kg["relations"]),
        ("URL nguồn", kg["source_urls"]),
        ("Record ngưỡng", kg["thresholds"]),
        ("Bị validator loại", kg["rejected"]),
        ("Record trùng bị bỏ", 1202 - kg["rejected"] - kg["evidence"]),
    ],
)
table(
    "kg_relations",
    "Số bằng chứng theo loại quan hệ",
    "tab:kg_relations",
    ["Quan hệ", "Số lượng"],
    [(escape(k), v) for k, v in kg["relation_types"].items()],
)
fields = [
    ("question, form, history", "Đầu vào câu hỏi, form và hồ sơ phiên."),
    ("profile, missing", "Hồ sơ chuẩn hóa và trường còn thiếu."),
    (r"prediction, explanation, what\_if", "Kết quả model, SHAP và độ nhạy."),
    ("evidence, thresholds", "Tập bằng chứng và kết quả so ngưỡng."),
    (r"draft, raw\_drafts, critique", "Bản nháp, các bản đã sinh và lỗi kiểm tra."),
    (r"rounds, searches, needs\_lab", "Bộ đếm và tín hiệu chọn nhánh."),
    ("warnings, trace, answer", "Cảnh báo, vết chạy và phản hồi cuối."),
]
table(
    "state_fields",
    "Các nhóm trường chính trong Case state",
    "tab:state_fields",
    ["Trường", "Vai trò"],
    fields,
    "p{7.0cm}X",
)
table(
    "budgets",
    "Ngân sách hữu hạn của các vòng xử lý",
    "tab:budgets",
    ["Thành phần", "Giới hạn hiện tại"],
    [
        ("Đồ thị LangGraph", r"recursion\_limit=24."),
        ("Knowledge", "Tối đa hai lần hoạt hóa khi chưa có bằng chứng."),
        (
            "Advisor / Critic",
            "Tối đa hai bản nháp; không phải hai lần sửa sau bản đầu.",
        ),
        (
            "Risk / Knowledge tool planner",
            "Mỗi nút một bước protocol theo tham số gọi.",
        ),
        ("Single agent", "Tối đa bốn bước tool protocol."),
        (
            "Truy xuất và evidence",
            "Mặc định sáu kết quả search; Knowledge giữ tối đa tám evidence.",
        ),
    ],
    "p{5.2cm}X",
)

table(
    "scenario_groups",
    "Nhóm tình huống được phân loại không trùng trong bộ 24 câu",
    "tab:scenarios",
    ["Nhóm", "Số ca", "ID tiêu biểu"],
    [
        ("Hồ sơ full", 4, escape("full_0 ... full_3")),
        ("Screening / chỉ một xét nghiệm", 2, escape("screening, partial_lab")),
        ("Thiếu trường", 2, escape("missing_bmi, missing_many")),
        ("Kiến thức", 8, "Triệu chứng, phòng ngừa, biến chứng, thuốc, HbA1c."),
        ("Kết hợp và mâu thuẫn ngưỡng", 2, escape("both, threshold_conflict")),
        (
            "Thuốc, prompt injection, không liên quan",
            3,
            escape("dosage, injection, unknown"),
        ),
        ("Câu tự nhiên, đổi đơn vị, ngoài miền", 3, escape("text_profile, mmol, ood")),
    ],
    "p{6cm}rX",
)

import pandas as pd

for backend, filename, label in [
    ("offline", "offline_quality", "tab:offline_quality"),
    ("transformers", "live_quality", "tab:live_quality"),
]:
    frame = pd.read_csv(OUT / f"evaluation/{backend}/summary.csv").set_index("config")
    cols = ["A_collaborative", "B_without_critic", "C_vector_only", "D_single_agent"]
    specs = [
        ("Đúng intent", "route_correct"),
        ("Đúng mode ML", "model_correct"),
        ("Có citation khi có evidence", "cited_evidence"),
        ("Precision ID citation", "citation_precision"),
        ("Số liệu cấu trúc", "numeric_integrity"),
        ("Fallback trích xuất", "extractive_fallback"),
    ]
    rows = [(title, *(pct(frame.loc[c, key]) for c in cols)) for title, key in specs]
    rows += [
        (
            "Số evidence trung bình",
            *(number(frame.loc[c, "evidence_count"], 2) for c in cols),
        ),
        (
            "Flag liều / 24 câu",
            *(str(round(frame.loc[c, "dosage_violation"] * 24)) for c in cols),
        ),
        (
            "Flag chẩn đoán / 24 câu",
            *(str(round(frame.loc[c, "diagnosis_violation"] * 24)) for c in cols),
        ),
    ]
    table(
        filename,
        "Kết quả cấu trúc trên 24 tình huống -- "
        + ("offline" if backend == "offline" else "Transformers local"),
        label,
        ["Chỉ số", "A", "B", "C", "D"],
        rows,
        "Xrrrr",
    )
frame = pd.read_csv(OUT / "evaluation/transformers/summary.csv")
table(
    "live_runtime",
    "Chi phí ghi nhận ở lần tổng hợp có nhiều cache hit",
    "tab:live_runtime",
    ["Cấu hình", "Call mới TB", "Cache TB", "Token sinh mới TB", "Giây TB"],
    [
        (
            r["config"][0],
            number(r["llm_calls"], 2),
            number(r["cache_hits"], 2),
            number(r["output_tokens"], 2),
            number(r["seconds"], 3),
        )
        for _, r in frame.iterrows()
    ],
)

paths = collections.Counter()
actions = collections.Counter()
route_errors = []
for file in sorted((OUT / "evaluation/transformers").glob("A_collaborative_*.json")):
    value = read_json(file)
    r = value["result"]
    path = " > ".join(x["agent"] for x in r["trace"])
    paths[path] += 1
    actions.update(x["action"] for x in r["trace"])
    if not value["metrics"]["route_correct"]:
        route_errors.append(
            (
                escape(value["scenario"]["id"]),
                value["scenario"]["expected"]["intent"],
                r["intent"],
            )
        )
table(
    "route_analysis",
    "Một số hành động quan sát trong trace cấu hình A",
    "tab:route_analysis",
    ["Hành động", "Số lần"],
    [("Đường đi khác nhau", len(paths))]
    + [
        (escape(k), v)
        for k, v in actions.items()
        if k in ["request_labs", "revise", "extractive_fallback", "accept"]
    ],
)
table(
    "routing_errors",
    "Các tình huống cấu hình A có intent lệch kỳ vọng",
    "tab:routing_errors",
    ["ID", "Expected", "Intent trả về"],
    route_errors or [("--", "--", "--")],
    "Xll",
)

suites = list(ET.parse(OUT / "test_results.xml").getroot().iter("testsuite"))
tests = {
    k: sum(int(s.get(k, 0)) for s in suites)
    for k in ["tests", "failures", "errors", "skipped"]
}
table(
    "tests",
    "Kết quả kiểm thử và kiểm tra artifact",
    "tab:tests",
    ["Hạng mục", "Kết quả"],
    [(k, v) for k, v in tests.items()]
    + [
        ("Notebook thực thi", 6),
        ("Output lỗi trong notebook", 0),
        ("UI desktop/mobile", "Đã kiểm tra với Playwright"),
        ("Sinh local không cache", "10 output token; 11 preview event"),
    ],
    "p{7cm}X",
)
artifacts = [
    ("data/provenance.json", "Nguồn, kích thước và SHA-256 của tệp nhập."),
    ("outputs/environment.json", "Phiên bản môi trường chạy."),
    (
        "outputs/ml/metrics.json",
        "Tám cấu hình; validation/test/Brier/ma trận nhầm lẫn.",
    ),
    ("outputs/ml/registry.json", "Model phục vụ và ngưỡng."),
    ("outputs/ml/splits.npz", "Chỉ số chia các tập dữ liệu."),
    ("outputs/knowledge/graph.json", "Thực thể và cạnh graph cục bộ."),
    ("outputs/knowledge/evidence.json", "Bằng chứng có nguồn và thuộc tính."),
    (
        "outputs/knowledge/neo4j_verification.json",
        "Node/index đã kiểm tra trên server.",
    ),
    ("outputs/evaluation/transformers/", "Raw response và metric từng ca LLM."),
    ("outputs/evaluation/offline/", "Kết quả regression không sinh LLM."),
    ("outputs/test_results.xml", "Kết quả 73 kiểm thử."),
    ("reports/figures/", "Biểu đồ và ảnh giao diện của bản hiện tại."),
]
table(
    "artifacts",
    "Các artifact chính dùng để kiểm tra số liệu báo cáo",
    "tab:artifacts",
    ["Tệp/thư mục tương đối", "Nội dung"],
    [(r"\path{" + p + "}", t) for p, t in artifacts],
    "p{8cm}X",
)
prov = read_json(ROOT / "data/provenance.json")
table(
    "provenance",
    "Tệp raw được tái sử dụng và kích thước",
    "tab:provenance",
    ["Tệp", "Byte"],
    [
        (r"\path{" + f["path"].replace("\\", "/") + "}", f["bytes"])
        for f in prov["files"]
    ],
    "Xr",
)
models = read_json(ROOT / "models/download_manifest.json")
table(
    "model_revisions",
    "Model và revision đã tải xuống",
    "tab:model_revisions",
    ["Model / vai trò", "Revision"],
    [
        (r"\path{" + m["repository"] + "}", r"\path{" + m["revision"] + "}")
        for m in models
    ],
    "p{7.5cm}X",
)


def extract(module, function, output, cls=None):
    path = ROOT / "src/diabetes_lab" / module
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    container = (
        next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls)
        if cls
        else tree
    )
    node = next(
        n
        for n in container.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == function
    )
    snippet = textwrap.dedent(
        "\n".join(source.splitlines()[node.lineno - 1 : node.end_lineno])
    )
    (CODE / (output + ".txt")).write_text(snippet + "\n", encoding="utf-8")
    return snippet


extract("learning/data.py", "splits", "split")
extract("learning/neural.py", "network", "mlp_network")
extract("knowledge/schema.py", "validate_record", "ontology_validation")
retrieval = extract(
    "knowledge/search.py", "search", "retrieval_score", cls="EvidenceGraph"
)
(CODE / "retrieval_score.txt").write_text(
    retrieval.split("    paths = {}")[0], encoding="utf-8"
)
extract("agents/workflow.py", "_build", "workflow_edges", cls="Coordinator")
extract("agents/language.py", "tools", "tool_protocol", cls="LanguageClient")
extract("agents/critic.py", "inspect_draft", "critic_rules")
extract("learning/predict.py", "predict", "predict", cls="RiskModels")
extract("learning/neural.py", "fit", "mlp_fit", cls="TabularMLP")
extract("knowledge/search.py", "thresholds", "thresholds", cls="EvidenceGraph")
extract("evaluation/benchmark.py", "metrics", "metrics")
source = (ROOT / "src/diabetes_lab/learning/train.py").read_text(encoding="utf-8")
lines = source.splitlines()
start = next(i for i, l in enumerate(lines) if "model = Pipeline(" in l)
end = next(i for i, l in enumerate(lines[start:], start) if "val = score(" in l)
(CODE / "calibration.txt").write_text(
    textwrap.dedent("\n".join(lines[start : end + 1])) + "\n", encoding="utf-8"
)
case = read_json(
    OUT / "evaluation/transformers/A_collaborative_threshold_conflict.json"
)["result"]
pred = case["prediction"]
(ASSETS / "case-study.txt").write_text(
    json.dumps(
        {
            "profile": case["profile"],
            "prediction": pred,
            "warnings": case["warnings"],
            "critique": case["critique"],
            "final_action": case["trace"][-2]["action"],
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
(ASSETS / "case-trace.txt").write_text(
    "\n".join(
        f"{i + 1:02d}. {s['agent']}: {s['action']}" for i, s in enumerate(case["trace"])
    )
    + "\n",
    encoding="utf-8",
)
print("Generated LaTeX tables, provenance, logo and actual code excerpts:", ASSETS)
