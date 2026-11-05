import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from ..settings import DATA, OUT, SEED


def load_data():
    raw = pd.read_csv(DATA / "raw/diabetes.csv")
    df = raw.drop_duplicates().reset_index(drop=True)
    return df, dict(
        raw=len(raw),
        duplicates=int(raw.duplicated().sum()),
        clean=len(df),
        positive_rate=float(df.diabetes.mean()),
        missing=raw.isna().sum().to_dict(),
        genders=df.gender.value_counts().to_dict(),
    )


def splits(df):
    idx = np.arange(len(df))
    y = df.diabetes
    tr, te = train_test_split(idx, test_size=0.15, stratify=y, random_state=SEED)
    tr, va = train_test_split(
        tr, test_size=0.15 / 0.85, stratify=y.iloc[tr], random_state=SEED
    )
    # Calibration and threshold/model selection use disjoint validation partitions.
    ca, va = train_test_split(va, test_size=0.5, stratify=y.iloc[va], random_state=SEED)
    parts = dict(train=tr, calibration=ca, validation=va, test=te)
    np.savez_compressed(OUT / "ml/splits.npz", **parts)
    return parts


def preprocessor(features):
    cat = ["gender", "smoking_history"]
    num = [f for f in features if f not in cat]
    return ColumnTransformer(
        [
            (
                "numeric",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler()),
                    ]
                ),
                num,
            ),
            (
                "category",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                cat,
            ),
        ],
        verbose_feature_names_out=False,
    )
