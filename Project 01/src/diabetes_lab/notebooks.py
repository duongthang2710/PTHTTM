"""Build reproducible, executable notebooks from the public project modules."""

import nbformat as nbf
from .settings import ROOT


def build_notebooks():
    directory = ROOT / "notebooks"
    directory.mkdir(exist_ok=True)
    intro = """from pathlib import Path
import sys, json
ROOT = Path.cwd() if (Path.cwd() / 'src').exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))
from diabetes_lab.settings import OUT, REPORT, read_json
from IPython.display import display, Image
import pandas as pd
"""
    specs = [
        (
            "01_Exploration",
            "Khảo sát dữ liệu và rò rỉ",
            [
                (
                    "markdown",
                    "Kiểm tra phân bố, trùng lặp, mất cân bằng nhãn và khác biệt giữa dữ liệu nhãn với tri thức. Không suy diễn bộ CSV thành dữ liệu lâm sàng đã xác minh.",
                ),
                (
                    "code",
                    "from diabetes_lab.learning.train import eda\nstats = eda()\nstats",
                ),
                (
                    "code",
                    "display(pd.read_csv(REPORT / 'data_description.csv'))\ndisplay(pd.read_csv(REPORT / 'label_vs_hba1c.csv'))",
                ),
                (
                    "code",
                    "display(Image(filename=str(REPORT / 'figures/eda_distributions.png')))\ndisplay(Image(filename=str(REPORT / 'figures/eda_correlations.png')))",
                ),
                (
                    "markdown",
                    "Không có patient ID để kiểm tra chia theo bệnh nhân. Mẫu Other quá nhỏ để có kết luận công bằng theo nhóm. HbA1c/glucose liên hệ mạnh với nhãn không có nghĩa mô hình phát hiện bệnh trong tương lai.",
                ),
            ],
        ),
        (
            "02_Models_and_Calibration",
            "Huấn luyện ML/DL và hiệu chỉnh",
            [
                (
                    "markdown",
                    "Pipeline nằm trong src/diabetes_lab/learning. RETRAIN=True chạy lại đủ tám cấu hình. Calibration và chọn mô hình/ngưỡng dùng hai phần validation không giao nhau; tập test chỉ dùng đánh giá.",
                ),
                (
                    "code",
                    "from diabetes_lab.learning.train import train_all\nRETRAIN = False\nif RETRAIN:\n    train_all()\nsummary = read_json(OUT / 'ml/data_summary.json')\nsummary",
                ),
                (
                    "code",
                    "rows = read_json(OUT / 'ml/metrics.json')\ndisplay(pd.DataFrame([dict(mode=r['mode'], model=r['name'], **{k:v for k,v in r['test'].items() if k!='confusion'}) for r in rows]))\nread_json(OUT / 'ml/registry.json')",
                ),
                (
                    "code",
                    "display(Image(filename=str(REPORT / 'figures/pr_full.png')))\ndisplay(Image(filename=str(REPORT / 'figures/calibration_full.png')))",
                ),
                (
                    "code",
                    "pd.DataFrame(read_json(OUT / 'ml/full_mlp_history.json')).plot(x='epoch', y='validation_bce', title='MLP internal early-stopping validation')",
                ),
                (
                    "markdown",
                    "Sigmoid calibration không mặc nhiên cải thiện Brier trên test. Đối chiếu raw_brier và test.brier, báo cáo cả trường hợp xấu đi. Không chọn phương pháp calibration theo test.",
                ),
            ],
        ),
        (
            "03_Evidence_Graph",
            "Tài liệu, ontology và GraphRAG",
            [
                (
                    "markdown",
                    "Các records gốc được tái sử dụng có ghi nguồn. Không nhận đã crawl lại 20 trang. Có pipeline nhập HTML/PDF/text và LLM extraction cho tài liệu mới. Full page chunks của tác giả tham khảo không có trong repo nên RAG dùng các câu bằng chứng được cung cấp.",
                ),
                (
                    "code",
                    "from diabetes_lab.knowledge.search import EvidenceGraph\nkg = EvidenceGraph()\nread_json(OUT / 'knowledge/stats.json')",
                ),
                (
                    "code",
                    "entities = kg.link('Triệu chứng tiểu đường tuýp 2')\nentities\nhits = kg.search('Triệu chứng tiểu đường tuýp 2')\ndisplay(pd.DataFrame(hits)[['id','head_name','relation','tail_name','text','source_url']])",
                ),
                (
                    "code",
                    "display(pd.DataFrame(kg.thresholds(read_json(ROOT / 'examples/full.json'))))",
                ),
                (
                    "code",
                    "from diabetes_lab.knowledge.review import precision_report\nprecision_report()",
                ),
                (
                    "markdown",
                    "Chấm correct=0/1 và reason trong reports/kg_precision_review.csv rồi chạy lại precision_report. Cột merge trong entity_merge_review.csv phục vụ duyệt gộp. Không báo precision khi chưa chấm. Neo4j: chạy tools/start_neo4j.ps1 và run.py neo4j theo README.",
                ),
            ],
        ),
        (
            "04_Collaborating_Agents",
            "Đồ thị agent, công cụ và vòng phản hồi",
            [
                (
                    "markdown",
                    "Supervisor định tuyến, Intake thu hồ sơ, Risk gọi ML/SHAP/what-if, Knowledge dùng GraphRAG, Advisor soạn và Critic yêu cầu sửa. Offline dưới đây chỉ là regression demo, không được tính là đầu ra LLM.",
                ),
                (
                    "code",
                    "from diabetes_lab.agents.workflow import Coordinator\nengine = Coordinator('offline')\nresult = engine.run('Đánh giá và giải thích HbA1c', read_json(ROOT / 'examples/full.json'))\ndisplay(pd.DataFrame(result['trace'])[['agent','action']])\nprint(result['answer'])",
                ),
                ("code", "result['explanation'], result['what_if']"),
                (
                    "code",
                    "# Bật để chạy LLM thật; dùng đúng model đã tải trong models/download_manifest.json.\nRUN_LIVE = False\nif RUN_LIVE:\n    live = Coordinator('transformers').run('Triệu chứng tiểu đường tuýp 2 là gì?')\n    print(live['answer'])\n    display(live['usage'])",
                ),
                (
                    "markdown",
                    "Ngân sách: tối đa 2 lượt Knowledge, 2 bản nháp Advisor, 24 bước đồ thị. Mỗi vòng tool tối đa số bước cấu hình, tool nằm trong whitelist. Không chạy mã hoặc Cypher do LLM sinh.",
                ),
            ],
        ),
        (
            "05_Ablation_Study",
            "So sánh bốn cấu hình",
            [
                (
                    "markdown",
                    "A đầy đủ; B bỏ Critic; C bỏ duyệt graph nhưng giữ cùng chỉ mục vector; D một agent có toàn bộ tools. Offline và Transformers ghi riêng để không gộp kết quả giả lập với LLM thật.",
                ),
                (
                    "code",
                    "for backend in ['offline','transformers']:\n    folder = OUT / 'evaluation' / backend\n    if (folder/'summary.csv').exists():\n        print(backend, read_json(folder/'run_manifest.json'))\n        display(pd.read_csv(folder/'summary.csv'))",
                ),
                (
                    "code",
                    "for backend in ['offline','transformers']:\n    fig = REPORT / f'figures/ablation_{backend}.png'\n    if fig.exists(): display(Image(filename=str(fig)))",
                ),
                (
                    "markdown",
                    "Đúng ID/URL không đồng nghĩa nguồn chứng minh được phát biểu. Tập 24 tình huống là nhỏ, do tác giả viết, chưa có gold answer lâm sàng. Cache hits và model load làm thời gian khác cold latency; đọc cả calls/cache_hits/backend_errors. Không khẳng định đa agent hoặc GraphRAG luôn tốt hơn chỉ từ số đo cấu trúc.",
                ),
            ],
        ),
        (
            "06_Interpretability_and_Limits",
            "SHAP, độ nhạy và phân tích lỗi",
            [
                (
                    "code",
                    "from diabetes_lab.learning.diagnostics import diagnostics\ndiagnostics()\ndisplay(Image(filename=str(REPORT / 'figures/shap_full.png')))\ndisplay(Image(filename=str(REPORT / 'figures/shap_screening.png')))",
                ),
                (
                    "code",
                    "from diabetes_lab.learning.predict import RiskModels\nmodels = RiskModels()\np = read_json(ROOT / 'examples/full.json')\nmodels.predict(p), models.what_if(p, {'bmi':25})",
                ),
                (
                    "code",
                    "directory=OUT/'evaluation/transformers'\nerrors=[]\nfor file in directory.glob('*.json'):\n    row=read_json(file)\n    if row.get('error') or row.get('metrics',{}).get('extractive_fallback'):\n        errors.append(dict(file=file.name,error=row.get('error'),fallback=row.get('metrics',{}).get('extractive_fallback')))\ndisplay(pd.DataFrame(errors))",
                ),
                (
                    "markdown",
                    "SHAP mô tả mô hình, không chứng minh nguyên nhân. What-if là độ nhạy dự đoán, không phải hiệu quả can thiệp. MLP và model 0.5B được chọn phù hợp CPU để thực nghiệm, không đạt năng lực model 9B trong bài tham khảo. Lưu bản nháp bị bác và không che các fallback trong báo cáo.",
                ),
            ],
        ),
    ]
    created = []
    for name, title, cells in specs:
        nb = nbf.v4.new_notebook()
        nb.metadata.kernelspec = dict(
            display_name="Project 01 (.venv)", language="python", name="project01"
        )
        nb.cells = [
            nbf.v4.new_markdown_cell(
                "# " + title + "\n\nDương Trọng Thắng · B23DCCN752 · Project 01"
            ),
            nbf.v4.new_code_cell(intro),
        ]
        nb.cells += [
            nbf.v4.new_markdown_cell(content)
            if kind == "markdown"
            else nbf.v4.new_code_cell(content)
            for kind, content in cells
        ]
        path = directory / (name + ".ipynb")
        nbf.write(nb, path)
        created.append(str(path))
    return created
