import joblib
import hashlib
import numpy as np
import pandas as pd
from ..settings import OUT, FEATURES, read_json


class RiskModels:
    def __init__(self):
        registry = read_json(OUT / "ml/registry.json")
        self.registry = registry
        self.models = {}
        self.dl_models = {}
        self.metadata = {}

    def predict(self, profile, strategy="selected"):
        mode = "full" if all(k in profile for k in FEATURES) else "screening"
        if strategy == "dl":
            if mode not in self.dl_models:
                self.dl_models[mode] = joblib.load(OUT / f"ml/{mode}_mlp.joblib")
            b = self.dl_models[mode]
        elif strategy == "selected":
            if mode not in self.models:
                self.models[mode] = joblib.load(
                    OUT / "ml" / self.registry[mode]["path"]
                )
            b = self.models[mode]
        else:
            raise ValueError("Unknown prediction strategy")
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
            model_metadata=self.describe(mode, b) if strategy == "dl" else None,
            out_of_distribution=ood,
            out_of_distribution_details={
                k: dict(
                    value=float(profile[k]),
                    min=b["train_ranges"][k][0],
                    max=b["train_ranges"][k][1],
                )
                for k in ood
            },
        )

    def describe(self, mode, bundle):
        if mode not in self.metadata:
            path = OUT / f"ml/{mode}_mlp.joblib"
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            prep = bundle["raw"].named_steps["preprocess"]
            estimator = bundle["raw"].named_steps["classifier"]
            metrics = next(
                row
                for row in read_json(OUT / "ml/metrics.json")
                if row["mode"] == mode and row["name"] == "mlp"
            )
            self.metadata[mode] = dict(
                version=f"mlp-{mode}-{digest[:12]}",
                sha256=digest,
                artifact=str(path),
                architecture="MLP: input → 48 ReLU → dropout 0.15 → 24 ReLU → 1 logit",
                dataset="data/raw/diabetes.csv",
                dataset_provenance="data/provenance.json",
                feature_order=bundle["features"],
                transformed_feature_order=prep.get_feature_names_out().tolist(),
                preprocessing="median imputation, StandardScaler, OneHotEncoder(handle_unknown=ignore)",
                calibration="sigmoid, fitted on the separate calibration split",
                output="Probability of diabetes=1 in this dataset, with validation-selected threshold",
                epochs_run=len(estimator.history_),
                evaluation=metrics["test"],
            )
        return self.metadata[mode]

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

    def what_if(self, profile, changes, strategy="selected"):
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
        before = self.predict(profile, strategy)
        after = self.predict(altered, strategy)
        return dict(
            before=before,
            after=after,
            delta=after["probability"] - before["probability"],
            caveat="Sensitivity analysis only; not a causal effect or treatment recommendation",
        )
