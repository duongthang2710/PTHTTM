import joblib
import numpy as np
import pytest
from diabetes_lab.settings import OUT, read_json


def test_disjoint_splits():
    parts = np.load(OUT / "ml/splits.npz")
    keys = list(parts.keys())
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            assert not set(parts[a]) & set(parts[b])


def test_models_count():
    assert len(read_json(OUT / "ml/metrics.json")) == 8


def test_calibration_separate():
    parts = np.load(OUT / "ml/splits.npz")
    assert len(parts["calibration"]) > 5000 and len(parts["validation"]) > 5000


def test_full_prediction(engine, full):
    p = engine.models.predict(full)
    assert 0 <= p["probability"] <= 1 and p["mode"] == "full"


def test_screening_prediction(engine, full):
    p = {
        k: v for k, v in full.items() if k not in ["HbA1c_level", "blood_glucose_level"]
    }
    assert engine.models.predict(p)["mode"] == "screening"


def test_partial_lab(engine, full):
    p = dict(full)
    p.pop("HbA1c_level")
    assert engine.models.predict(p)["mode"] == "screening"


def test_shap(engine, full):
    assert len(engine.models.explain(full)["contributions"]) > 0


def test_whatif_identity(engine, full):
    assert engine.models.what_if(full, {"bmi": full["bmi"]})["delta"] == pytest.approx(
        0
    )


def test_whatif_invalid(engine, full):
    with pytest.raises(ValueError):
        engine.models.what_if(full, {"age": 10})


def test_ood(engine, full):
    assert "age" in engine.models.predict({**full, "age": 100})["out_of_distribution"]


def test_hba1c_outside_train_retains_actual_value_and_range(engine, full):
    prediction = engine.models.predict({**full, "HbA1c_level": 10})
    detail = prediction["out_of_distribution_details"]["HbA1c_level"]
    assert detail == {"value": 10, "min": 3.5, "max": 9.0}


def test_neural_saved():
    model = joblib.load(OUT / "ml/full_mlp.joblib")
    assert model["raw"].named_steps["classifier"].history_
