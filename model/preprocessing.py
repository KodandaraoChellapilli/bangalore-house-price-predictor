import hashlib
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import pandera as pa
from pandera import Check
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


REQUIRED_COLUMNS = [
    "area_type",
    "availability",
    "location",
    "size",
    "society",
    "total_sqft",
    "bath",
    "balcony",
    "price",
]


TRAINING_SCHEMA = pa.DataFrameSchema(
    {
        "area_type": pa.Column(str, nullable=True),
        "availability": pa.Column(str, nullable=True),
        "location": pa.Column(str, nullable=True),
        "size": pa.Column(str, nullable=True, checks=Check.str_matches(r".*(BHK|Bedroom|RK).*")),
        "society": pa.Column(str, nullable=True),
        "total_sqft": pa.Column(object, nullable=True),
        "bath": pa.Column(float, nullable=True, checks=Check.gt(0)),
        "balcony": pa.Column(float, nullable=True),
        "price": pa.Column(float, nullable=True, checks=Check.gt(0)),
    },
    coerce=True,
    strict=False,
)


@dataclass
class PreparedDataset:
    features: pd.DataFrame
    target: pd.Series
    feature_columns: List[str]
    raw_row_count: int
    cleaned_row_count: int


def convert_sqft_to_num(value) -> float | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    if not text:
        return None
    tokens = text.split("-")
    if len(tokens) == 2:
        try:
            return (float(tokens[0]) + float(tokens[1])) / 2
        except ValueError:
            return None
    try:
        return float(text)
    except ValueError:
        return None


def fingerprint_dataframe(df: pd.DataFrame) -> str:
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    return hashlib.sha256(csv_bytes).hexdigest()


def validate_training_frame(df: pd.DataFrame) -> pd.DataFrame:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Dataset missing required columns: {', '.join(missing)}")
    try:
        return TRAINING_SCHEMA.validate(df, lazy=True)
    except pa.errors.SchemaErrors as exc:
        details = exc.failure_cases[["column", "failure_case", "check"]].head(10).to_dict("records")
        raise ValueError(f"Training dataset validation failed. Sample issues: {details}") from exc


def remove_pps_outliers(df: pd.DataFrame) -> pd.DataFrame:
    frames: List[pd.DataFrame] = []
    for _, sub_df in df.groupby("location"):
        mean = np.mean(sub_df.price_per_sqft)
        std = np.std(sub_df.price_per_sqft)
        reduced = sub_df[
            (sub_df.price_per_sqft > (mean - std)) & (sub_df.price_per_sqft <= (mean + std))
        ]
        frames.append(reduced)
    return pd.concat(frames, ignore_index=True) if frames else df


def remove_bhk_outliers(df: pd.DataFrame) -> pd.DataFrame:
    exclude_indices = np.array([])
    for _, location_df in df.groupby("location"):
        bhk_stats: Dict[int, Dict[str, float]] = {}
        for bhk, bhk_df in location_df.groupby("bhk"):
            bhk_stats[int(bhk)] = {
                "mean": float(np.mean(bhk_df.price_per_sqft)),
                "count": float(bhk_df.shape[0]),
            }
        for bhk, bhk_df in location_df.groupby("bhk"):
            stats = bhk_stats.get(int(bhk) - 1)
            if stats and stats["count"] > 5:
                exclude_indices = np.append(
                    exclude_indices, bhk_df[bhk_df.price_per_sqft < stats["mean"]].index.values
                )
    return df.drop(exclude_indices, axis="index")


def build_modeling_frame(df: pd.DataFrame, rare_location_threshold: int = 10) -> pd.DataFrame:
    df = df.copy()
    df = df.dropna(subset=["size", "location", "bath", "price", "total_sqft"])
    df["bhk"] = df["size"].apply(lambda x: int(str(x).split(" ")[0]))
    df["total_sqft"] = df["total_sqft"].apply(convert_sqft_to_num)
    df = df.dropna(subset=["total_sqft", "location", "bath", "price", "bhk"])
    df["location"] = df["location"].astype(str).str.strip().str.lower()
    df["price_per_sqft"] = (df["price"] * 100000) / df["total_sqft"]

    location_stats = df.groupby("location")["location"].count().sort_values(ascending=False)
    rare_locations = set(location_stats[location_stats <= rare_location_threshold].index)
    df["location"] = df["location"].apply(lambda x: "other" if x in rare_locations else x)

    df = df[~(df.total_sqft / df.bhk < 300)]
    df = remove_pps_outliers(df)
    df = remove_bhk_outliers(df)
    df = df[df.bath < df.bhk + 2]

    return df[["total_sqft", "bath", "bhk", "location", "price"]].reset_index(drop=True)


def prepare_training_dataset(raw_df: pd.DataFrame) -> Tuple[PreparedDataset, Dict[str, object]]:
    validated = validate_training_frame(raw_df)
    modeling = build_modeling_frame(validated)

    features = modeling.drop(columns=["price"])
    target = modeling["price"].astype(float)
    feature_columns = list(features.columns)

    metadata = {
        "raw_row_count": int(len(raw_df)),
        "cleaned_row_count": int(len(modeling)),
        "dataset_fingerprint": fingerprint_dataframe(validated[REQUIRED_COLUMNS]),
        "location_cardinality": int(features["location"].nunique()),
    }
    dataset = PreparedDataset(
        features=features,
        target=target,
        feature_columns=feature_columns,
        raw_row_count=int(len(raw_df)),
        cleaned_row_count=int(len(modeling)),
    )
    return dataset, metadata


def build_preprocessor() -> ColumnTransformer:
    numeric_features = ["total_sqft", "bath", "bhk"]
    categorical_features = ["location"]

    numeric_pipeline = Pipeline(steps=[("imputer", SimpleImputer(strategy="median"))])
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, numeric_features),
            ("cat", categorical_pipeline, categorical_features),
        ]
    )
