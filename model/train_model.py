from __future__ import annotations

import argparse
import json
import logging
import os
import pickle
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline

try:
    from .evaluate_model import (
        compute_regression_metrics,
        location_error_report,
        save_actual_vs_predicted_plot,
        save_coefficients_report,
        save_feature_importance_report,
        save_model_comparison,
        save_residual_plot,
        write_json_report,
    )
    from .preprocessing import build_preprocessor, prepare_training_dataset
except ImportError:
    from evaluate_model import (
        compute_regression_metrics,
        location_error_report,
        save_actual_vs_predicted_plot,
        save_coefficients_report,
        save_feature_importance_report,
        save_model_comparison,
        save_residual_plot,
        write_json_report,
    )
    from preprocessing import build_preprocessor, prepare_training_dataset

try:
    from xgboost import XGBRegressor

    HAS_XGBOOST = True
except Exception:
    HAS_XGBOOST = False

try:
    import mlflow
    import mlflow.sklearn

    HAS_MLFLOW = True
except Exception:
    HAS_MLFLOW = False

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "bengaluru_house_prices.csv"
MODEL_DIR = PROJECT_ROOT / "model"
ARTIFACT_ROOT = MODEL_DIR / "artifacts"
MODEL_PATH = MODEL_DIR / "bangalore_home_prices_model.pickle"
MODEL_PATH_NOTEBOOK_NAME = MODEL_DIR / "banglore_home_prices_model.pickle"
COLUMNS_PATH = MODEL_DIR / "columns.json"
PIPELINE_PATH = ARTIFACT_ROOT / "latest" / "model_pipeline.joblib"
MODEL_INFO_PATH = ARTIFACT_ROOT / "latest" / "model_info.json"
SCHEMA_PATH = ARTIFACT_ROOT / "latest" / "feature_schema.json"
METRICS_PATH = ARTIFACT_ROOT / "latest" / "metrics.json"
REPORTS_DIR = ARTIFACT_ROOT / "latest" / "reports"

LOGGER = logging.getLogger("estateiq.train")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train and evaluate EstateIQ models")
    parser.add_argument("--random-seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--test-size", type=float, default=0.2, help="Holdout test fraction")
    parser.add_argument("--cv-folds", type=int, default=5, help="Cross-validation folds")
    parser.add_argument("--mlflow-experiment", type=str, default="EstateIQ-Housing-Models")
    return parser.parse_args()


def get_git_commit_hash() -> str | None:
    try:
        output = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, text=True)
        return output.strip()
    except Exception:
        return None


def build_model_registry(random_seed: int) -> Dict[str, object]:
    models: Dict[str, object] = {
        "linear_regression": LinearRegression(),
        "ridge": Ridge(alpha=1.0, random_state=random_seed),
        "lasso": Lasso(alpha=0.0005, random_state=random_seed, max_iter=10000),
        "elastic_net": ElasticNet(alpha=0.001, l1_ratio=0.5, random_state=random_seed, max_iter=10000),
        "random_forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=14,
            min_samples_split=8,
            min_samples_leaf=2,
            random_state=random_seed,
            n_jobs=-1,
        ),
    }
    if HAS_XGBOOST:
        models["xgboost"] = XGBRegressor(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            objective="reg:squarederror",
            random_state=random_seed,
            n_jobs=4,
        )
    return models


def build_pipeline(model) -> Pipeline:
    return Pipeline([("preprocessor", build_preprocessor()), ("model", model)])


def evaluate_candidates(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    random_seed: int,
    cv_folds: int,
):
    candidate_models = build_model_registry(random_seed=random_seed)
    cv = KFold(n_splits=cv_folds, shuffle=True, random_state=random_seed)

    summary_rows = []
    best_name = None
    best_selection_score = float("inf")
    best_pipeline = None
    best_predictions = None

    for model_name, model in candidate_models.items():
        pipeline = build_pipeline(model)
        scoring = {
            "r2": "r2",
            "neg_mae": "neg_mean_absolute_error",
            "neg_mse": "neg_mean_squared_error",
        }
        try:
            cv_results = cross_validate(pipeline, x_train, y_train, cv=cv, scoring=scoring, n_jobs=-1)
            pipeline.fit(x_train, y_train)
            y_pred = pipeline.predict(x_test)
            holdout_metrics = compute_regression_metrics(y_test, y_pred)
            cv_rmse = float(np.sqrt(-np.mean(cv_results["test_neg_mse"])))
        except Exception as exc:
            # Some optional estimators can be incompatible with specific runtime versions.
            # Skip the failing candidate but keep evaluating the remaining registry entries.
            LOGGER.warning("Skipping model '%s' due to evaluation failure: %s", model_name, exc)
            continue

        row = {
            "model_name": model_name,
            "cv_r2": float(np.mean(cv_results["test_r2"])),
            "cv_mae": float(-np.mean(cv_results["test_neg_mae"])),
            "cv_rmse": cv_rmse,
            "test_r2": holdout_metrics["r2"],
            "test_mae": holdout_metrics["mae"],
            "test_rmse": holdout_metrics["rmse"],
        }
        summary_rows.append(row)

        # Blend holdout and CV behavior to avoid choosing a model that overfits one split.
        selection_score = (0.6 * holdout_metrics["rmse"]) + (0.4 * cv_rmse)
        if selection_score < best_selection_score:
            best_selection_score = selection_score
            best_name = model_name
            best_pipeline = pipeline
            best_predictions = y_pred

    return summary_rows, best_name, best_pipeline, best_predictions


def maybe_log_mlflow(
    *,
    experiment_name: str,
    model_name: str,
    best_metrics: Dict[str, float],
    params: Dict[str, object],
    run_artifact_dir: Path,
    pipeline: Pipeline,
) -> str | None:
    if not HAS_MLFLOW:
        LOGGER.warning("MLflow not installed. Skipping experiment tracking.")
        return None
    mlflow.set_experiment(experiment_name)
    with mlflow.start_run() as run:
        mlflow.log_params(params)
        mlflow.log_metrics(best_metrics)
        mlflow.sklearn.log_model(pipeline, artifact_path="model")
        mlflow.log_artifacts(str(run_artifact_dir))
        return run.info.run_id


def train_and_export(random_seed: int = 42, test_size: float = 0.2, cv_folds: int = 5, mlflow_experiment: str = "EstateIQ-Housing-Models"):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at: {DATA_PATH}")

    LOGGER.info("Loading dataset from %s", DATA_PATH)
    raw_df = pd.read_csv(DATA_PATH)
    dataset, dataset_meta = prepare_training_dataset(raw_df)
    feature_stats = {
        "total_sqft": {
            "mean": float(dataset.features["total_sqft"].mean()),
            "std": float(dataset.features["total_sqft"].std()),
            "min": float(dataset.features["total_sqft"].min()),
            "max": float(dataset.features["total_sqft"].max()),
        },
        "bhk": {
            "mean": float(dataset.features["bhk"].mean()),
            "std": float(dataset.features["bhk"].std()),
            "min": float(dataset.features["bhk"].min()),
            "max": float(dataset.features["bhk"].max()),
        },
        "bath": {
            "mean": float(dataset.features["bath"].mean()),
            "std": float(dataset.features["bath"].std()),
            "min": float(dataset.features["bath"].min()),
            "max": float(dataset.features["bath"].max()),
        },
    }
    location_distribution = (
        dataset.features["location"].value_counts(normalize=True).head(30).to_dict()
    )

    x_train, x_test, y_train, y_test = train_test_split(
        dataset.features,
        dataset.target,
        test_size=test_size,
        random_state=random_seed,
    )

    LOGGER.info("Evaluating candidate models")
    summary_rows, best_model_name, best_pipeline, best_predictions = evaluate_candidates(
        x_train=x_train,
        y_train=y_train,
        x_test=x_test,
        y_test=y_test,
        random_seed=random_seed,
        cv_folds=cv_folds,
    )
    if best_pipeline is None or best_predictions is None or best_model_name is None:
        raise RuntimeError("Model evaluation did not produce a valid best candidate")

    best_metrics = compute_regression_metrics(y_test, best_predictions)
    best_model = best_pipeline.named_steps["model"]
    preprocessor = best_pipeline.named_steps["preprocessor"]
    feature_names = list(preprocessor.get_feature_names_out())

    run_timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ARTIFACT_ROOT / f"run_{run_timestamp}"
    latest_dir = ARTIFACT_ROOT / "latest"
    run_reports_dir = run_dir / "reports"
    latest_reports_dir = latest_dir / "reports"
    run_dir.mkdir(parents=True, exist_ok=True)
    run_reports_dir.mkdir(parents=True, exist_ok=True)
    latest_dir.mkdir(parents=True, exist_ok=True)
    latest_reports_dir.mkdir(parents=True, exist_ok=True)

    model_comparison_path = run_reports_dir / "model_comparison.csv"
    save_model_comparison(summary_rows, model_comparison_path)

    location_errors = location_error_report(x_test=x_test, y_test=y_test, y_pred=best_predictions)
    location_errors.to_csv(run_reports_dir / "per_location_error.csv", index=False)

    save_residual_plot(y_test.values, best_predictions, run_reports_dir / "residuals.png")
    save_actual_vs_predicted_plot(y_test.values, best_predictions, run_reports_dir / "actual_vs_predicted.png")

    if hasattr(best_model, "coef_"):
        save_coefficients_report(feature_names, np.array(best_model.coef_), run_reports_dir / "coefficients.csv")
    if hasattr(best_model, "feature_importances_"):
        save_feature_importance_report(
            feature_names, np.array(best_model.feature_importances_), run_reports_dir / "feature_importance.csv"
        )

    model_info = {
        "project": "EstateIQ",
        "model_name": best_model_name,
        "model_version": f"estateiq-{run_timestamp}",
        "target": "price_lakhs",
        "currency": "INR",
        "unit": "lakhs",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": random_seed,
        "test_size": test_size,
        "cv_folds": cv_folds,
        "metrics": best_metrics,
        "dataset": dataset_meta,
        "feature_stats": feature_stats,
        "location_distribution_top30": location_distribution,
        "git_commit_hash": get_git_commit_hash(),
    }
    schema_payload = {
        "input_features": dataset.feature_columns,
        "transformed_features": feature_names,
        "target": "price",
        "notes": "Inference must send total_sqft, bath, bhk, and location. Location is lower-cased and one-hot encoded.",
    }

    write_json_report(model_info, run_dir / "model_info.json")
    write_json_report(schema_payload, run_dir / "feature_schema.json")
    write_json_report(best_metrics, run_dir / "metrics.json")

    joblib.dump(best_pipeline, run_dir / "model_pipeline.joblib")
    with MODEL_PATH.open("wb") as fp:
        pickle.dump(best_pipeline, fp)
    with MODEL_PATH_NOTEBOOK_NAME.open("wb") as fp:
        pickle.dump(best_pipeline, fp)

    location_categories = []
    try:
        onehot = preprocessor.named_transformers_["cat"].named_steps["onehot"]
        location_categories = [str(item).lower() for item in onehot.categories_[0] if str(item).lower() != "other"]
    except Exception:
        location_categories = []

    columns_payload = {
        "data_columns": ["total_sqft", "bath", "bhk", *location_categories],
        "model_version": model_info["model_version"],
    }
    with COLUMNS_PATH.open("w", encoding="utf-8") as fp:
        json.dump(columns_payload, fp, indent=2)

    # Keep easy-to-load latest aliases for backend inference.
    joblib.dump(best_pipeline, PIPELINE_PATH)
    write_json_report(model_info, MODEL_INFO_PATH)
    write_json_report(schema_payload, SCHEMA_PATH)
    write_json_report(best_metrics, METRICS_PATH)

    for src_name in ["model_comparison.csv", "per_location_error.csv", "residuals.png", "actual_vs_predicted.png"]:
        src = run_reports_dir / src_name
        if src.exists():
            (latest_reports_dir / src_name).write_bytes(src.read_bytes())

    params = {
        "random_seed": random_seed,
        "test_size": test_size,
        "cv_folds": cv_folds,
        "best_model_name": best_model_name,
        "dataset_fingerprint": dataset_meta["dataset_fingerprint"],
        "dataset_rows_cleaned": dataset_meta["cleaned_row_count"],
        "xgboost_available": HAS_XGBOOST,
    }
    mlflow_run_id = maybe_log_mlflow(
        experiment_name=mlflow_experiment,
        model_name=best_model_name,
        best_metrics=best_metrics,
        params=params,
        run_artifact_dir=run_dir,
        pipeline=best_pipeline,
    )
    if mlflow_run_id:
        model_info["mlflow_run_id"] = mlflow_run_id
        write_json_report(model_info, MODEL_INFO_PATH)
        write_json_report(model_info, run_dir / "model_info.json")

    LOGGER.info("Training complete")
    LOGGER.info("Best model: %s", best_model_name)
    LOGGER.info("Metrics: %s", best_metrics)
    LOGGER.info("Artifacts saved under: %s", latest_dir)
    return model_info


if __name__ == "__main__":
    args = parse_args()
    train_and_export(
        random_seed=args.random_seed,
        test_size=args.test_size,
        cv_folds=args.cv_folds,
        mlflow_experiment=args.mlflow_experiment,
    )
