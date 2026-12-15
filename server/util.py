from __future__ import annotations

import json
import logging
import os
import pickle
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Lasso
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

LOGGER = logging.getLogger("estateiq.util")

_locations: List[str] | None = None
_data_columns: List[str] | None = None
_model_info: Dict[str, object] | None = None
_models: Dict[str, object] = {}
_model_infos: Dict[str, Dict[str, object]] = {}

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "model"
DATASET_FILE = BASE_DIR / "data" / "bengaluru_house_prices.csv"
ARTIFACTS_DIR = MODEL_DIR / "artifacts" / "latest"
COLUMNS_FILE = MODEL_DIR / "columns.json"
PIPELINE_FILE = ARTIFACTS_DIR / "model_pipeline.joblib"
MODEL_INFO_FILE = ARTIFACTS_DIR / "model_info.json"
FEATURE_SCHEMA_FILE = ARTIFACTS_DIR / "feature_schema.json"
MODEL_FILE = MODEL_DIR / "bangalore_home_prices_model.pickle"
MODEL_FILE_NOTEBOOK_NAME = MODEL_DIR / "banglore_home_prices_model.pickle"


def _parse_total_sqft(value) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if "-" in text:
        parts = text.split("-", 1)
        try:
            low = float(parts[0].strip())
            high = float(parts[1].strip())
            return (low + high) / 2.0
        except (TypeError, ValueError):
            return None
    normalized = re.sub(r"[^\d.]+", "", text)
    if not normalized:
        return None
    try:
        return float(normalized)
    except ValueError:
        return None


def _train_runtime_fallback_model() -> object:
    if not DATASET_FILE.exists():
        raise FileNotFoundError(f"Fallback training dataset missing at {DATASET_FILE}")
    frame = pd.read_csv(DATASET_FILE)
    if "bhk" not in frame.columns and "size" in frame.columns:
        frame["bhk"] = (
            frame["size"]
            .astype(str)
            .str.extract(r"(\d+)", expand=False)
            .astype(float)
        )
    frame["location"] = frame.get("location", "").astype(str).str.strip().str.lower()
    frame["total_sqft"] = frame.get("total_sqft").map(_parse_total_sqft)
    frame["bath"] = pd.to_numeric(frame.get("bath"), errors="coerce")
    frame["bhk"] = pd.to_numeric(frame.get("bhk"), errors="coerce")
    frame["price"] = pd.to_numeric(frame.get("price"), errors="coerce")
    frame = frame.dropna(subset=["total_sqft", "bath", "bhk", "location", "price"])
    frame = frame[(frame["total_sqft"] > 100) & (frame["bath"] > 0) & (frame["bhk"] > 0)]
    if frame.empty:
        raise ValueError("Fallback training dataset produced no valid rows")

    x = frame[["total_sqft", "bath", "bhk", "location"]]
    y = frame["price"].astype(float)
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), ["total_sqft", "bath", "bhk"]),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["location"]),
        ]
    )
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", Lasso(alpha=0.001, max_iter=10000)),
        ]
    )
    pipeline.fit(x, y)
    _model_infos["primary"] = {
        "model_name": "runtime_fallback_lasso",
        "model_version": f"runtime-fallback-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "target": "price",
        "currency": "INR",
        "unit": "lakhs",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": "Trained at runtime because bundled artifacts were incompatible or unavailable.",
    }
    return pipeline


def _load_columns() -> None:
    global _data_columns
    global _locations
    with COLUMNS_FILE.open("r", encoding="utf-8") as file:
        payload = json.load(file)
    _data_columns = payload["data_columns"]
    _locations = sorted(list({name for name in _data_columns[3:] if name != "location"}))


def _load_model_info() -> None:
    global _model_info
    if "primary" not in _model_infos:
        if MODEL_INFO_FILE.exists():
            with MODEL_INFO_FILE.open("r", encoding="utf-8") as fp:
                _model_infos["primary"] = json.load(fp)
        else:
            _model_infos["primary"] = {
                "model_name": "legacy",
                "model_version": "legacy",
                "target": "price_lakhs",
                "currency": "INR",
                "unit": "lakhs",
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
            }
    _model_info = _model_infos["primary"]


def _load_primary_model() -> None:
    if PIPELINE_FILE.exists():
        try:
            _models["primary"] = joblib.load(PIPELINE_FILE)
            LOGGER.info("Loaded primary model pipeline from %s", PIPELINE_FILE)
            return
        except Exception:
            LOGGER.exception("primary_pipeline_load_failed")
            LOGGER.warning("Falling back to legacy pickle model artifact.")

    # Backward compatibility fallback for legacy pickle artifact.
    model_path = MODEL_FILE if MODEL_FILE.exists() else MODEL_FILE_NOTEBOOK_NAME
    try:
        with model_path.open("rb") as file:
            _models["primary"] = pickle.load(file)
        LOGGER.warning("Loaded primary legacy pickle model from %s", model_path)
        return
    except Exception:
        LOGGER.exception("legacy_pickle_load_failed")

    _models["primary"] = _train_runtime_fallback_model()
    LOGGER.warning("Loaded primary runtime fallback model trained from %s", DATASET_FILE)


def _load_challenger_model_if_configured() -> None:
    challenger_model_path = os.environ.get("CHALLENGER_PIPELINE_PATH", "").strip()
    challenger_info_path = os.environ.get("CHALLENGER_MODEL_INFO_PATH", "").strip()
    if not challenger_model_path:
        return
    path = Path(challenger_model_path)
    if not path.exists():
        LOGGER.warning("Challenger model path configured but missing: %s", path)
        return
    _models["challenger"] = joblib.load(path)
    LOGGER.info("Loaded challenger model pipeline from %s", path)

    if challenger_info_path:
        info_path = Path(challenger_info_path)
        if info_path.exists():
            with info_path.open("r", encoding="utf-8") as fp:
                _model_infos["challenger"] = json.load(fp)
    if "challenger" not in _model_infos:
        _model_infos["challenger"] = {
            "model_name": "challenger",
            "model_version": "challenger-unknown",
            "target": "price_lakhs",
            "currency": "INR",
            "unit": "lakhs",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
        }


def _sync_locations_from_pipeline_if_needed() -> None:
    global _locations
    primary = _models.get("primary")
    if primary is None or not hasattr(primary, "named_steps"):
        return
    preprocessor = primary.named_steps.get("preprocessor")
    if preprocessor is None:
        return
    try:
        onehot = preprocessor.named_transformers_["cat"].named_steps["onehot"]
        categories = list(onehot.categories_[0])
        if categories:
            _locations = sorted([str(item).lower() for item in categories if str(item).lower() != "other"])
    except Exception:
        LOGGER.warning("Unable to derive location categories from pipeline preprocessor")


def load_saved_artifacts() -> None:
    global _data_columns
    global _locations
    if not COLUMNS_FILE.exists():
        raise FileNotFoundError(
            f"Feature schema not found at {COLUMNS_FILE}. Run model/train_model.py to generate artifacts."
        )
    if _data_columns is None or _locations is None:
        _load_columns()
    if "primary" not in _models:
        try:
            _load_primary_model()
        except Exception:
            # Keep API metadata endpoints available even when model deserialization fails
            # due to runtime/library incompatibilities in CI or fresh environments.
            LOGGER.exception("primary_model_load_failed")
            _models["primary"] = None
    _sync_locations_from_pipeline_if_needed()
    if _model_info is None:
        _load_model_info()
    _load_challenger_model_if_configured()


def get_location_names() -> List[str]:
    if _locations is None:
        load_saved_artifacts()
    return _locations or []


def get_model_info() -> Dict[str, object]:
    if _model_info is None:
        load_saved_artifacts()
    assert _model_info is not None
    return _model_info


def get_available_model_variants() -> Dict[str, Dict[str, object]]:
    if not _models:
        load_saved_artifacts()
    variants: Dict[str, Dict[str, object]] = {}
    for variant in _models:
        info = _model_infos.get(variant, {})
        variants[variant] = {
            "model_name": str(info.get("model_name", variant)),
            "model_version": str(info.get("model_version", f"{variant}-unknown")),
        }
    return variants


def _predict_with_pipeline(model, location: str, sqft: float, bhk: int, bath: int) -> float:
    record = pd.DataFrame(
        [
            {
                "total_sqft": float(sqft),
                "bath": int(bath),
                "bhk": int(bhk),
                "location": location.lower().strip(),
            }
        ]
    )
    prediction = model.predict(record)[0]
    return round(float(prediction), 2)


def _predict_with_legacy_matrix(model, location: str, sqft: float, bhk: int, bath: int) -> float:
    import numpy as np

    loc_index = -1
    try:
        loc_index = _data_columns.index(location.lower())
    except ValueError:
        loc_index = -1
    x = np.zeros(len(_data_columns))
    x[0] = sqft
    x[1] = bath
    x[2] = bhk
    if loc_index >= 0:
        x[loc_index] = 1
    prediction = model.predict([x])[0]
    return round(float(prediction), 2)


def predict_price_for_variant(variant: str, location: str, sqft: float, bhk: int, bath: int) -> float:
    if not _models or _data_columns is None:
        load_saved_artifacts()
    model = _models.get(variant)
    if model is None:
        raise ValueError(
            f"Model variant '{variant}' is unavailable. Rebuild model artifacts with model/train_model.py."
        )
    if hasattr(model, "named_steps"):
        return _predict_with_pipeline(model=model, location=location, sqft=sqft, bhk=bhk, bath=bath)
    return _predict_with_legacy_matrix(model=model, location=location, sqft=sqft, bhk=bhk, bath=bath)


def get_estimated_price(location: str, sqft: float, bhk: int, bath: int) -> float:
    return predict_price_for_variant("primary", location=location, sqft=sqft, bhk=bhk, bath=bath)


def get_variant_info(variant: str) -> Dict[str, object]:
    if not _model_infos:
        load_saved_artifacts()
    info = _model_infos.get(variant)
    if not info:
        return get_model_info()
    return info


def get_feature_schema() -> Dict[str, object]:
    if FEATURE_SCHEMA_FILE.exists():
        with FEATURE_SCHEMA_FILE.open("r", encoding="utf-8") as fp:
            return json.load(fp)
    return {"input_features": ["total_sqft", "bath", "bhk", "location"]}
