import joblib
import numpy as np
import pandas as pd
from ..settings import OUT, FEATURES, read_json


class RiskModels:
    def __init__(self):
        registry = read_json(OUT / "ml/registry.json")
        self.models = {
            k: joblib.load(OUT / "ml" / v["path"]) for k, v in registry.items()
        }

    def predict(self, profile):
        mode = "full" if all(k in profile for k in FEATURES) else "screening"
        b = self.models[mode]
        x = pd.DataFrame([{k: profile[k] for k in b["features"]}])
        p = float(b["calibrated"].predict_proba(x)[0, 1])
        ood = [
            k for k, (lo, hi) in b["train_ranges"].items() if not lo <= profile[k] <= hi
        ]
        return dict(
            probability=p,
            label=int(p >= b["threshold"]),
            threshold=b["threshold"],
            mode=mode,
            model=b["name"],
            out_of_distribution=ood,
        )

    def explain(self, profile, top=7):
        import shap

        result = self.predict(profile)
        b = self.models[result["mode"]]
        # Explain a separately trained XGBoost pipeline even if a different calibrated model wins.
        tree = joblib.load(OUT / f"ml/{result['mode']}_xgboost.joblib")["raw"]
        x = pd.DataFrame([{k: profile[k] for k in b["features"]}])
        prep = tree.named_steps["preprocess"]
        z = prep.transform(x)
        explanation = shap.TreeExplainer(tree.named_steps["classifier"])(z)
        values = np.asarray(explanation.values)[0]
        names = prep.get_feature_names_out()
        order = np.argsort(-np.abs(values))[:top]
        return dict(
            explained_model="xgboost (raw log-odds, not calibrated selected-model probability)",
            base_value=float(np.asarray(explanation.base_values).ravel()[0]),
            contributions=[
                dict(feature=str(names[i]), value=float(z[0, i]), shap=float(values[i]))
                for i in order
            ],
        )

    def what_if(self, profile, changes):
        from ..agents.intake import validate_profile

        allowed = {
            "bmi",
            "smoking_history",
            "hypertension",
            "heart_disease",
            "HbA1c_level",
            "blood_glucose_level",
        }
        if set(changes) - allowed:
            raise ValueError("Unsupported what-if feature")
        altered = validate_profile({**profile, **changes})
        before = self.predict(profile)
        after = self.predict(altered)
        return dict(
            before=before,
            after=after,
            delta=after["probability"] - before["probability"],
            caveat="Sensitivity analysis only; not a causal effect or treatment recommendation",
        )
