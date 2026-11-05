import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, CalibrationDisplay
from sklearn.frozen import FrozenEstimator
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
    f1_score,
    precision_score,
    recall_score,
    brier_score_loss,
    confusion_matrix,
    PrecisionRecallDisplay,
)
from xgboost import XGBClassifier
from .data import load_data, splits, preprocessor
from .neural import TabularMLP
from ..settings import OUT, REPORT, FEATURES, SCREENING, SEED, folders, save_json


def score(y, p, t):
    return dict(
        pr_auc=float(average_precision_score(y, p)),
        roc_auc=float(roc_auc_score(y, p)),
        f1=float(f1_score(y, p >= t, zero_division=0)),
        precision=float(precision_score(y, p >= t, zero_division=0)),
        recall=float(recall_score(y, p >= t, zero_division=0)),
        brier=float(brier_score_loss(y, p)),
        confusion=confusion_matrix(y, p >= t).tolist(),
    )


def train_all():
    folders()
    df, stats = load_data()
    parts = splits(df)
    stats.update(
        seed=SEED,
        split={k: len(v) for k, v in parts.items()},
        selection="Calibrate on calibration split; choose model and F1 threshold on validation; report test once",
    )
    save_json(OUT / "ml/data_summary.json", stats)
    rows = []
    manifest = {}
    for mode, features in [("full", FEATURES), ("screening", SCREENING)]:
        candidates = {
            "logistic": LogisticRegression(max_iter=400, random_state=SEED),
            "forest": RandomForestClassifier(
                n_estimators=120, min_samples_leaf=4, n_jobs=4, random_state=SEED
            ),
            "xgboost": XGBClassifier(
                n_estimators=180,
                max_depth=4,
                learning_rate=0.07,
                subsample=0.9,
                colsample_bytree=0.9,
                n_jobs=4,
                random_state=SEED,
                eval_metric="logloss",
            ),
            "mlp": TabularMLP(),
        }
        fig, ax = plt.subplots(figsize=(7, 5))
        calfig, calax = plt.subplots(figsize=(6, 5))
        trained = {}
        for name, estimator in candidates.items():
            model = Pipeline(
                [("preprocess", preprocessor(features)), ("classifier", estimator)]
            )
            model.fit(
                df.iloc[parts["train"]][features], df.iloc[parts["train"]].diabetes
            )
            calibrated = CalibratedClassifierCV(
                FrozenEstimator(model), method="sigmoid"
            )
            calibrated.fit(
                df.iloc[parts["calibration"]][features],
                df.iloc[parts["calibration"]].diabetes,
            )
            p = calibrated.predict_proba(df.iloc[parts["validation"]][features])[:, 1]
            t = float(
                max(
                    np.linspace(0.02, 0.7, 137),
                    key=lambda t: f1_score(
                        df.iloc[parts["validation"]].diabetes, p >= t
                    ),
                )
            )
            val = score(df.iloc[parts["validation"]].diabetes, p, t)
            test_x = df.iloc[parts["test"]][features]
            test_y = df.iloc[parts["test"]].diabetes
            prob = calibrated.predict_proba(test_x)[:, 1]
            result = dict(
                mode=mode,
                name=name,
                threshold=t,
                validation=val,
                test=score(test_y, prob, t),
                raw_brier=float(
                    brier_score_loss(test_y, model.predict_proba(test_x)[:, 1])
                ),
            )
            rows.append(result)
            bundle = dict(
                raw=model,
                calibrated=calibrated,
                features=features,
                threshold=t,
                name=name,
                mode=mode,
                train_ranges={
                    f: [
                        float(df.iloc[parts["train"]][f].min()),
                        float(df.iloc[parts["train"]][f].max()),
                    ]
                    for f in features
                    if f not in ["gender", "smoking_history"]
                },
            )
            joblib.dump(bundle, OUT / f"ml/{mode}_{name}.joblib")
            trained[name] = bundle
            if name == "mlp":
                save_json(OUT / f"ml/{mode}_mlp_history.json", estimator.history_)
            PrecisionRecallDisplay.from_predictions(test_y, prob, name=name, ax=ax)
            CalibrationDisplay.from_predictions(
                test_y, prob, n_bins=10, name=name, ax=calax
            )
            print(mode, name, result["test"], flush=True)
        best = max(
            [r for r in rows if r["mode"] == mode],
            key=lambda r: r["validation"]["pr_auc"],
        )
        manifest[mode] = dict(
            model=best["name"],
            path=f"{mode}_{best['name']}.joblib",
            threshold=best["threshold"],
        )
        for f, a, title, stem in [
            (fig, ax, "Precision-recall", "pr"),
            (calfig, calax, "Reliability", "calibration"),
        ]:
            a.set_title(f"{title} / {mode} / test")
            f.tight_layout()
            f.savefig(REPORT / f"figures/{stem}_{mode}.png", dpi=150)
            plt.close(f)
    save_json(OUT / "ml/metrics.json", rows)
    save_json(OUT / "ml/registry.json", manifest)
    pd.DataFrame(
        [
            dict(
                mode=r["mode"],
                model=r["name"],
                threshold=r["threshold"],
                **{k: v for k, v in r["test"].items() if k != "confusion"},
            )
            for r in rows
        ]
    ).to_csv(REPORT / "model_comparison.csv", index=False)
    return rows


def eda():
    folders()
    df, stats = load_data()
    save_json(OUT / "ml/data_summary_eda.json", stats)
    df.describe(include="all").to_csv(REPORT / "data_description.csv")
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for col, ax in zip(
        [
            "age",
            "bmi",
            "HbA1c_level",
            "blood_glucose_level",
            "hypertension",
            "heart_disease",
        ],
        axes.ravel(),
    ):
        for label, color in [(0, "#286b8b"), (1, "#bd5c31")]:
            ax.hist(
                df.loc[df.diabetes == label, col],
                bins=25,
                density=True,
                alpha=0.5,
                label=str(label),
                color=color,
            )
        ax.set_title(col)
        ax.legend(title="diabetes")
    fig.tight_layout()
    fig.savefig(REPORT / "figures/eda_distributions.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 6))
    numeric = df.select_dtypes("number").corr()
    im = ax.imshow(numeric, cmap="RdBu", vmin=-1, vmax=1)
    ax.set_xticks(range(len(numeric)), numeric.columns, rotation=75)
    ax.set_yticks(range(len(numeric)), numeric.columns)
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(REPORT / "figures/eda_correlations.png", dpi=150)
    plt.close(fig)
    lab = (
        df.assign(hba_group=pd.cut(df.HbA1c_level, [0, 5.7, 6.5, 7, 20], right=False))
        .groupby("hba_group", observed=True)
        .diabetes.agg(["count", "mean"])
    )
    lab.to_csv(REPORT / "label_vs_hba1c.csv")
    return stats
