"""Shared modelling functions for the AS7343 four-juice experiment.

The module deliberately keeps the two tasks separate:
1. juice-type classification; and
2. concentration regression in percent v/v.

It uses the five common absorbance features specified in AGENTS.md and
aggregates technical readings into one specimen before model fitting.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


FEATURES = [
    "absorbance_F4",
    "absorbance_FY",
    "absorbance_FXL",
    "absorbance_F6",
    "absorbance_VIS",
]

JUICES = ["apple", "orange", "pineapple", "blackcurrant"]
MODEL_SEED = 42


def canonical_juice(value: object) -> str:
    text = str(value).strip().lower()
    aliases = {
        "black currant": "blackcurrant",
        "black-current": "blackcurrant",
        "blackcurrant juice": "blackcurrant",
        "pine apple": "pineapple",
    }
    return aliases.get(text, text)


def _safe_number(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def load_measurements_workbook(
    path: str | Path,
    *,
    baseline_only: bool = False,
    canonical_override: Optional[str] = None,
) -> pd.DataFrame:
    """Read sample rows from one Measurements sheet.

    The original workbook is never written to. Rows that are not sample
    records are retained only in the audit information returned by the
    caller, not in the modelling table.
    """
    path = Path(path)
    data = pd.read_excel(path, sheet_name="Measurements")
    if "record_type" not in data.columns:
        raise ValueError(f"{path.name} has no record_type column.")

    samples = data.loc[data["record_type"].astype(str).str.lower().eq("sample")].copy()
    if samples.empty:
        raise ValueError(f"{path.name} contains no sample rows.")

    samples["source_file"] = path.name
    samples["canonical_juice"] = (
        canonical_override
        if canonical_override is not None
        else samples.get("juice_type", pd.Series(index=samples.index, dtype=str)).map(canonical_juice)
    )

    for column in ["concentration_pct_vv", "storage_time_h", "storage_temp_c"]:
        if column in samples.columns:
            samples[column] = _safe_number(samples[column])
        else:
            samples[column] = np.nan

    if baseline_only and samples["storage_time_h"].notna().any():
        samples = samples.loc[samples["storage_time_h"].eq(0)].copy()

    missing = [feature for feature in FEATURES if feature not in samples.columns]
    if missing:
        raise ValueError(f"{path.name} is missing model features: {missing}")

    for feature in FEATURES:
        samples[feature] = _safe_number(samples[feature])

    return samples.reset_index(drop=True)


def load_workbooks(
    paths: Sequence[str | Path],
    *,
    baseline_only: bool = False,
    overrides: Optional[Mapping[str, str]] = None,
) -> pd.DataFrame:
    frames: List[pd.DataFrame] = []
    overrides = overrides or {}
    for path in paths:
        path = Path(path)
        frame = load_measurements_workbook(
            path,
            baseline_only=baseline_only,
            canonical_override=overrides.get(path.name),
        )
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def add_quality_columns(samples: pd.DataFrame) -> pd.DataFrame:
    result = samples.copy()
    result["finite_feature_count"] = result[FEATURES].notna().sum(axis=1)
    result["floor_flag"] = result[FEATURES].le(0.0).any(axis=1)
    return result


def aggregate_specimens(rows: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Aggregate technical readings and return (specimens, audit_rows)."""
    rows = add_quality_columns(rows)
    rows = rows.loc[rows["canonical_juice"].isin(JUICES)].copy()

    if "prep_id" not in rows.columns:
        rows["prep_id"] = ""
    if "group_id" not in rows.columns:
        rows["group_id"] = ""

    rows["prep_id"] = rows["prep_id"].fillna("").astype(str).str.strip()
    rows["group_id"] = rows["group_id"].fillna("").astype(str).str.strip()
    rows["prep_key"] = np.where(
        rows["prep_id"].ne(""), rows["prep_id"], rows["group_id"]
    )
    rows["prep_key"] = np.where(
        pd.Series(rows["prep_key"]).eq(""),
        "row_" + rows.index.astype(str),
        rows["prep_key"],
    )

    group_columns = [
        "source_file",
        "canonical_juice",
        "concentration_pct_vv",
        "prep_key",
        "storage_time_h",
        "storage_temp_c",
    ]
    grouped = rows.groupby(group_columns, dropna=False, sort=True)
    means = grouped[FEATURES].mean().reset_index()
    counts = grouped.size().reset_index(name="technical_reading_count")
    within_sd = grouped[FEATURES].std(ddof=0).add_suffix("_within_sd").reset_index()
    floor = grouped["floor_flag"].max().reset_index(name="floor_flag")
    finite = grouped["finite_feature_count"].min().reset_index(name="minimum_finite_feature_count")

    specimens = means.merge(counts, on=group_columns)
    specimens = specimens.merge(within_sd, on=group_columns)
    specimens = specimens.merge(floor, on=group_columns)
    specimens = specimens.merge(finite, on=group_columns)
    specimens["specimen_id"] = (
        specimens["source_file"].astype(str)
        + "::"
        + specimens["canonical_juice"].astype(str)
        + "::"
        + specimens["concentration_pct_vv"].astype(str)
        + "::"
        + specimens["prep_key"].astype(str)
    )
    specimens = specimens.rename(
        columns={
            "canonical_juice": "juice_type",
            "concentration_pct_vv": "concentration_pct",
        }
    )
    specimens = specimens.sort_values("specimen_id").reset_index(drop=True)
    return specimens, rows


def concentration_band(value: float) -> str:
    if value <= 30:
        return "10-30%"
    if value <= 70:
        return "40-70%"
    return "80-100%"


def make_split(specimens: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """Make the reproducible 80:20 baseline split used by the notebook."""
    labels = specimens["juice_type"].astype(str) + "|" + specimens["concentration_pct"].map(concentration_band)
    try:
        train_idx, validation_idx = train_test_split(
            np.arange(len(specimens)),
            test_size=0.20,
            random_state=MODEL_SEED,
            stratify=labels,
        )
    except ValueError:
        labels = specimens["juice_type"].astype(str)
        train_idx, validation_idx = train_test_split(
            np.arange(len(specimens)),
            test_size=0.20,
            random_state=MODEL_SEED,
            stratify=labels,
        )
    return np.asarray(train_idx), np.asarray(validation_idx)


def make_models() -> Dict[str, object]:
    forest_kwargs = dict(
        n_estimators=300,
        max_depth=4,
        min_samples_leaf=3,
        random_state=MODEL_SEED,
    )
    return {
        "classification": {
            "Dummy classifier": DummyClassifier(strategy="most_frequent"),
            "Logistic regression": Pipeline(
                [
                    ("scale", StandardScaler()),
                    ("model", LogisticRegression(max_iter=3000, random_state=MODEL_SEED)),
                ]
            ),
            "Random forest classifier": RandomForestClassifier(**forest_kwargs),
        },
        "concentration": {
            "Dummy regressor": DummyRegressor(strategy="mean"),
            "Linear regression": LinearRegression(),
            "Random forest regressor": RandomForestRegressor(**forest_kwargs),
        },
    }


def fit_models(
    specimens: pd.DataFrame,
    train_idx: Sequence[int],
    validation_idx: Sequence[int],
) -> Dict[str, object]:
    models = make_models()
    X = specimens[FEATURES].to_numpy(dtype=float)
    y_type = specimens["juice_type"].astype(str).to_numpy()
    y_concentration = specimens["concentration_pct"].to_numpy(dtype=float)

    fitted = {"train_idx": np.asarray(train_idx), "validation_idx": np.asarray(validation_idx), "models": models}
    for model in models["classification"].values():
        model.fit(X[train_idx], y_type[train_idx])
    for model in models["concentration"].values():
        model.fit(X[train_idx], y_concentration[train_idx])
    fitted["features"] = FEATURES
    fitted["seed"] = MODEL_SEED
    return fitted


def fit_full_models(specimens: pd.DataFrame) -> Dict[str, object]:
    """Fit every comparison model on all labelled baseline specimens.

    This is used only after the notebook comparison has been reviewed. The
    live interface uses the random forest models by default because they were
    the strongest current candidates in the validation results.
    """
    models = make_models()
    X = specimens[FEATURES].to_numpy(dtype=float)
    y_type = specimens["juice_type"].astype(str).to_numpy()
    y_concentration = specimens["concentration_pct"].to_numpy(dtype=float)
    for model in models["classification"].values():
        model.fit(X, y_type)
    for model in models["concentration"].values():
        model.fit(X, y_concentration)
    return {
        "train_idx": np.arange(len(specimens)),
        "validation_idx": np.array([], dtype=int),
        "models": models,
        "features": FEATURES,
        "seed": MODEL_SEED,
        "fit_scope": "all baseline specimens",
    }


def compare_models(specimens: pd.DataFrame, fitted: Dict[str, object]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    X = specimens[FEATURES].to_numpy(dtype=float)
    y_type = specimens["juice_type"].astype(str).to_numpy()
    y_concentration = specimens["concentration_pct"].to_numpy(dtype=float)
    outputs_type: List[Dict[str, object]] = []
    outputs_concentration: List[Dict[str, object]] = []

    for split_name, indices in [("Training", fitted["train_idx"]), ("Validation", fitted["validation_idx"])]:
        for name, model in fitted["models"]["classification"].items():
            pred = model.predict(X[indices])
            outputs_type.append(
                {
                    "split": split_name,
                    "model": name,
                    "n": len(indices),
                    "accuracy": accuracy_score(y_type[indices], pred),
                    "balanced_accuracy": balanced_accuracy_score(y_type[indices], pred),
                    "macro_F1": f1_score(y_type[indices], pred, average="macro", zero_division=0),
                }
            )
        for name, model in fitted["models"]["concentration"].items():
            pred = np.asarray(model.predict(X[indices])).reshape(-1)
            outputs_concentration.append(
                {
                    "split": split_name,
                    "model": name,
                    "n": len(indices),
                    "MAE_pp": mean_absolute_error(y_concentration[indices], pred),
                    "RMSE_pp": np.sqrt(mean_squared_error(y_concentration[indices], pred)),
                    "R2": r2_score(y_concentration[indices], pred),
                    "within_5pp": int(np.sum(np.abs(y_concentration[indices] - pred) <= 5)),
                }
            )
    return pd.DataFrame(outputs_type), pd.DataFrame(outputs_concentration)


def predict_unknown(specimens: pd.DataFrame, fitted: Dict[str, object], *, type_model: str, concentration_model: str) -> pd.DataFrame:
    X = specimens[FEATURES].to_numpy(dtype=float)
    type_prediction = fitted["models"]["classification"][type_model].predict(X)
    concentration_prediction = fitted["models"]["concentration"][concentration_model].predict(X).reshape(-1)
    result = specimens[["specimen_id", "source_file", "technical_reading_count"]].copy()
    result["predicted_juice_type"] = type_prediction
    result["predicted_concentration_pct"] = concentration_prediction
    return result


def confusion_for_split(specimens: pd.DataFrame, fitted: Dict[str, object], split: str = "validation", model_name: str = "Logistic regression") -> Tuple[np.ndarray, List[str]]:
    indices = fitted["validation_idx"] if split.lower().startswith("v") else fitted["train_idx"]
    classes = sorted(specimens["juice_type"].astype(str).unique())
    pred = fitted["models"]["classification"][model_name].predict(specimens.iloc[indices][FEATURES])
    matrix = confusion_matrix(specimens.iloc[indices]["juice_type"], pred, labels=classes)
    return matrix, classes
