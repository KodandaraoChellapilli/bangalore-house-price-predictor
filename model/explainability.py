from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PIPELINE_PATH = PROJECT_ROOT / "model" / "artifacts" / "latest" / "model_pipeline.joblib"
OUT_PATH = PROJECT_ROOT / "model" / "artifacts" / "latest" / "reports" / "shap_summary.json"


def run_shap_summary(sample_size: int = 200) -> dict:
    pipeline = joblib.load(PIPELINE_PATH)
    model = pipeline.named_steps["model"]
    preprocessor = pipeline.named_steps["preprocessor"]

    raw = pd.read_csv(PROJECT_ROOT / "data" / "bengaluru_house_prices.csv")
    frame = raw[["total_sqft", "bath", "size", "location", "price"]].dropna().copy()
    frame["bhk"] = frame["size"].astype(str).str.split().str[0].astype(float)
    frame["total_sqft"] = pd.to_numeric(frame["total_sqft"], errors="coerce")
    frame = frame.dropna(subset=["total_sqft", "bath", "bhk", "location"]).head(sample_size)
    x = frame[["total_sqft", "bath", "bhk", "location"]]

    x_t = preprocessor.transform(x)
    if hasattr(x_t, "toarray"):
        x_t = x_t.toarray()

    try:
        import shap

        explainer = shap.Explainer(model, x_t)
        shap_values = explainer(x_t)
        importances = np.abs(shap_values.values).mean(axis=0)
        feature_names = preprocessor.get_feature_names_out()
        top_idx = np.argsort(importances)[::-1][:20]
        summary = [
            {"feature": str(feature_names[i]), "mean_abs_shap": float(importances[i])}
            for i in top_idx
        ]
    except Exception:
        # Fallback for models without convenient SHAP support in environment.
        if hasattr(model, "coef_"):
            feature_names = preprocessor.get_feature_names_out()
            coef = np.abs(np.array(model.coef_))
            top_idx = np.argsort(coef)[::-1][:20]
            summary = [{"feature": str(feature_names[i]), "importance_proxy": float(coef[i])} for i in top_idx]
        else:
            summary = []

    payload = {"summary": summary, "note": "SHAP-based importances where available, otherwise coefficient proxy."}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fp:
        json.dump(payload, fp, indent=2)
    print(f"Explainability report written to {OUT_PATH}")
    return payload


if __name__ == "__main__":
    run_shap_summary()
