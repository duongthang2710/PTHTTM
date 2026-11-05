import json
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATA = ROOT / "data"
OUT = ROOT / "outputs"
REPORT = ROOT / "reports"
MODELS = ROOT / "models"
SEED = 752
FEATURES = [
    "gender",
    "age",
    "hypertension",
    "heart_disease",
    "smoking_history",
    "bmi",
    "HbA1c_level",
    "blood_glucose_level",
]
SCREENING = FEATURES[:-2]
DISCLAIMER = "Đầu ra phục vụ học tập, không thay thế chẩn đoán hoặc chỉ định của bác sĩ. Xác suất là nhãn trong dataset, không phải nguy cơ mắc bệnh tương lai."


def folders():
    for p in [
        DATA / "raw",
        DATA / "processed",
        DATA / "documents",
        OUT / "ml",
        OUT / "knowledge",
        OUT / "evaluation",
        OUT / "llm_cache",
        REPORT / "figures",
        MODELS,
    ]:
        p.mkdir(parents=True, exist_ok=True)


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
