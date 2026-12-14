from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)


def compute_regression_metrics(y_true, y_pred) -> Dict[str, float]:
    mse = mean_squared_error(y_true, y_pred)
    rmse = float(np.sqrt(mse))
    metrics = {
        "r2": float(r2_score(y_true, y_pred)),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": float(mse),
        "rmse": rmse,
    }
    if np.all(np.abs(y_true) > 1e-9):
        metrics["mape"] = float(mean_absolute_percentage_error(y_true, y_pred))
    return metrics


def location_error_report(
    x_test: pd.DataFrame, y_test: pd.Series, y_pred: np.ndarray, min_samples: int = 5
) -> pd.DataFrame:
    frame = pd.DataFrame(
        {
            "location": x_test["location"].values,
            "actual": y_test.values,
            "predicted": y_pred,
        }
    )
    frame["abs_error"] = np.abs(frame["actual"] - frame["predicted"])
    grouped = (
        frame.groupby("location")
        .agg(samples=("location", "size"), mae=("abs_error", "mean"), rmse=("abs_error", lambda x: np.sqrt(np.mean(x**2))))
        .reset_index()
    )
    return grouped[grouped["samples"] >= min_samples].sort_values("mae", ascending=False)


def save_model_comparison(models_summary: List[Dict[str, object]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(models_summary).sort_values("cv_rmse").to_csv(output_path, index=False)


def save_residual_plot(y_true, y_pred, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    residuals = y_true - y_pred
    plt.figure(figsize=(8, 5))
    plt.scatter(y_pred, residuals, alpha=0.35)
    plt.axhline(y=0, color="red", linestyle="--")
    plt.xlabel("Predicted Price (Lakhs)")
    plt.ylabel("Residual (Actual - Predicted)")
    plt.title("Residual Analysis")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def save_actual_vs_predicted_plot(y_true, y_pred, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, 5))
    plt.scatter(y_true, y_pred, alpha=0.35)
    limits = [min(min(y_true), min(y_pred)), max(max(y_true), max(y_pred))]
    plt.plot(limits, limits, color="green", linestyle="--")
    plt.xlabel("Actual Price (Lakhs)")
    plt.ylabel("Predicted Price (Lakhs)")
    plt.title("Actual vs Predicted")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def save_coefficients_report(feature_names: List[str], coefficients: np.ndarray, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({"feature": feature_names, "coefficient": coefficients})
    df["abs_coefficient"] = df["coefficient"].abs()
    df.sort_values("abs_coefficient", ascending=False).to_csv(output_path, index=False)


def save_feature_importance_report(feature_names: List[str], importances: np.ndarray, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({"feature": feature_names, "importance": importances})
    df.sort_values("importance", ascending=False).to_csv(output_path, index=False)


def write_json_report(payload: Dict[str, object], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fp:
        json.dump(payload, fp, indent=2)
