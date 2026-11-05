"""Create a factual handoff from persisted run outputs, never hard-code scores."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from diabetes_lab.settings import OUT, REPORT, read_json


def percent(value):
    return "—" if pd.isna(value) else f"{value:.1%}"


rows = read_json(OUT / "ml/metrics.json")
data = read_json(OUT / "ml/data_summary.json")
kg = read_json(OUT / "knowledge/stats.json")
lines = [
    "# Kết quả Project 01 — Dương Trọng Thắng",
    "",
    "Tài liệu được tạo từ artifact của bản triển khai mới. Không sử dụng điểm số của bài tham khảo.",
    "",
    "## Dữ liệu và ML/DL",
    "",
    f"CSV gốc {data['raw']:,} dòng, loại {data['duplicates']:,} trùng; còn {data['clean']:,}. Split: {data['split']}. Seed {data['seed']}.",
    "",
    "| Bộ | Mô hình | PR-AUC | F1 | Brier thô | Brier hiệu chỉnh |",
    "|---|---|---:|---:|---:|---:|",
]
for r in rows:
    lines.append(
        f"| {r['mode']} | {r['name']} | {r['test']['pr_auc']:.4f} | {r['test']['f1']:.4f} | {r['raw_brier']:.4f} | {r['test']['brier']:.4f} |"
    )
lines += [
    "",
    "Mô hình chọn bằng validation: `" + str(read_json(OUT / "ml/registry.json")) + "`.",
    "",
    "Sigmoid không cải thiện Brier của mọi mô hình trên test; không được mô tả hiệu chỉnh luôn tốt hơn.",
    "",
    "## Knowledge Graph",
    "",
    f"{kg['entities']} thực thể, {kg['relations']} quan hệ/bằng chứng, {kg['source_urls']} URL, {kg['thresholds']} ngưỡng. Có {kg['rejected']} records bị ontology validator loại.",
    "",
    "Nguồn là các câu trích xuất từ bài tham khảo, không phải raw full pages tự crawl. Chỉ mục dense dùng model embedding đa ngôn ngữ đã tải thực tế.",
    "",
    "50 mẫu precision có cột chấm để trống. Chưa có precision do người đánh giá, không dùng 0,94 của người tham khảo.",
]
neo = OUT / "knowledge/neo4j_verification.json"
if neo.exists():
    lines += ["", "Neo4j đã chạy kiểm tra: `" + str(read_json(neo)) + "`."]
lines += ["", "## So sánh hệ thống", ""]
for backend in ["offline", "transformers"]:
    folder = OUT / "evaluation" / backend
    if not (folder / "run_manifest.json").exists():
        lines.append(f"- {backend}: chưa có kết quả hoàn tất.")
        continue
    manifest = read_json(folder / "run_manifest.json")
    summary = pd.read_csv(folder / "summary.csv")
    lines += [
        f"### {backend}",
        "",
        f"{manifest['cases_per_config']} tình huống × 4 cấu hình = {manifest['total_cases']} lượt; lỗi chạy {manifest['errors']}.",
        "",
        "| Cấu hình | Đúng tuyến | Đúng chế độ ML | Có trích dẫn khi có nguồn | Số liệu cấu trúc | Extractive fallback | Lượt LLM TB | Cache TB |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in summary.iterrows():
        lines.append(
            f"| {r['config']} | {percent(r.get('route_correct'))} | {percent(r.get('model_correct'))} | {percent(r.get('cited_evidence'))} | {percent(r.get('numeric_integrity'))} | {percent(r.get('extractive_fallback'))} | {r.get('llm_calls', 0):.1f} | {r.get('cache_hits', 0):.1f} |"
        )
    lines += [
        "",
        "Đọc toàn bộ summary.csv/case_metrics.csv và file từng tình huống để xem tỷ lệ fallback, lỗi backend, token, thời gian và các vi phạm.",
        "",
    ]
    if backend == "transformers":
        rate = summary.loc[
            summary.config == "A_collaborative", "extractive_fallback"
        ].iloc[0]
        lines += [
            "",
            f"Ở cấu hình A, {percent(rate)} câu cuối dùng bằng chứng trích xuất sau khi bản nháp LLM bị bác. Vì vậy tỷ lệ trích dẫn hợp lệ cao không chứng minh model nhỏ đã tự sinh được lời giải thích tốt. Đây là hạn chế quan trọng của model CPU 0.5B; không được mô tả như cùng chất lượng model 9B của bài tham khảo.",
            "",
        ]
testfile = OUT / "test_results.xml"
if testfile.exists():
    suites = ET.parse(testfile).getroot()
    nodes = list(suites.iter("testsuite"))
    lines += [
        "",
        "## Kiểm thử",
        "",
        f"Tests: {sum(int(n.get('tests', 0)) for n in nodes)}, failures: {sum(int(n.get('failures', 0)) for n in nodes)}, errors: {sum(int(n.get('errors', 0)) for n in nodes)}.",
    ]
lines += [
    "",
    "## Điều phải nêu khi viết báo cáo",
    "",
    "- Không gộp offline với LLM thật. Offline chỉ là kiểm tra luồng.",
    "- Model local 0.5B nhỏ hơn 9B của tham khảo. Trả JSON sai, không chọn tool hoặc câu chưa đủ nguồn là lỗi thực nghiệm cần báo.",
    "- Mỗi lần chạy có cache. Số giây và số call không đại diện cold latency nếu cache_hits > 0.",
    "- Các chỉ số kiểm tra cấu trúc, không là chứng nhận đúng y khoa hoặc đánh giá semantic entailment.",
    "- Không suy ra GraphRAG/multi-agent luôn tốt hơn; tập 24 câu do tác giả viết là nhỏ.",
    "- Không có patient ID hoặc dữ liệu ngoài nguồn để đánh giá ngoại kiểm.",
    "- Không có chấm người thì precision KG chưa biết. Tên gần nhau không được tự gộp là cùng nghĩa.",
    "- SHAP là log-odds XGBoost thô. Khi MLP được chọn, đó là mô hình giải thích đối chiếu.",
    "- What-if là độ nhạy, không phải hiệu quả thay đổi lối sống hay điều trị.",
    "- Nguồn và model revision được giữ trong data/provenance.json và models/download_manifest.json.",
]
(REPORT / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Generated reports/RESULTS.md from actual artifacts.")
