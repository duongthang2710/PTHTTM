import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shap
from .data import load_data
from ..settings import OUT, REPORT, SEED, save_json


def diagnostics():
    df, _ = load_data()
    split = np.load(OUT / "ml/splits.npz")
    test = df.iloc[split["test"]]
    results = {}
    for mode in ["full", "screening"]:
        bundle = joblib.load(OUT / f"ml/{mode}_xgboost.joblib")
        model = bundle["raw"]
        sample = test.sample(min(200, len(test)), random_state=SEED)
        prep = model.named_steps["preprocess"]
        x = prep.transform(sample[bundle["features"]])
        values = shap.TreeExplainer(model.named_steps["classifier"])(x)
        names = prep.get_feature_names_out()
        mean = np.abs(values.values).mean(axis=0)
        order = np.argsort(mean)[-12:]
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.barh(names[order], mean[order], color="#0d706b")
        ax.set_xlabel("Mean |SHAP| / raw XGBoost log-odds")
        ax.set_title(mode)
        fig.tight_layout()
        fig.savefig(REPORT / f"figures/shap_{mode}.png", dpi=150)
        plt.close(fig)
        results[mode] = dict(
            sample_size=len(sample),
            importance=[
                dict(feature=str(n), mean_abs_shap=float(v))
                for n, v in zip(names, mean)
            ],
        )
    save_json(OUT / "ml/shap_summary.json", results)
    return results
