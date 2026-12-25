import hashlib
import platform
import shutil
from datetime import datetime, timezone
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from .settings import ROOT, DATA, OUT, folders, save_json


def prepare(reference=None):
    folders()
    ref = Path(reference) if reference else ROOT.parent / "Reference/PTHTTM/src/Project"
    sources = {
        "data/diabetes_prediction_dataset.csv": "diabetes.csv",
        "kb/processed/records.jsonl": "evidence_records.jsonl",
        "kb/seed_urls.csv": "source_urls.csv",
    }
    manifest = {
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "project_author": "Dương Trọng Thắng, B23DCCN752",
        "reuse": "data only; code, models, graphs, metrics and evaluation outputs are independently rebuilt",
        "catalog_url": "https://www.kaggle.com/datasets/iammustafatz/diabetes-prediction-dataset",
        "license_status": "Original CSV provenance and redistribution license not independently verified",
        "files": [],
    }
    for source, name in sources.items():
        dest = DATA / "raw" / name
        shutil.copy2(ref / source, dest)
        manifest["files"].append(
            dict(
                source=str(ref / source),
                path=str(dest.relative_to(ROOT)),
                bytes=dest.stat().st_size,
                sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
            )
        )
    save_json(DATA / "provenance.json", manifest)
    env = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {},
    }
    for name in [
        "numpy",
        "pandas",
        "scikit-learn",
        "xgboost",
        "torch",
        "shap",
        "langgraph",
        "transformers",
        "sentence-transformers",
        "neo4j",
    ]:
        try:
            env["packages"][name] = version(name)
        except PackageNotFoundError:
            env["packages"][name] = "not installed"
    save_json(OUT / "environment.json", env)
    return manifest
