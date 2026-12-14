from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from preprocessing import build_modeling_frame, validate_training_frame

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "bengaluru_house_prices.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DUCKDB_PATH = PROJECT_ROOT / "data" / "analytics.duckdb"


def run_etl() -> None:
    if not RAW_DATA_PATH.exists():
        raise FileNotFoundError(f"Raw dataset not found: {RAW_DATA_PATH}")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(RAW_DATA_PATH)
    validated = validate_training_frame(raw_df)
    cleaned = build_modeling_frame(validated)
    transformed = cleaned.copy()
    transformed["price_per_sqft"] = (transformed["price"] * 100000) / transformed["total_sqft"]

    raw_parquet = PROCESSED_DIR / "raw.parquet"
    cleaned_parquet = PROCESSED_DIR / "cleaned.parquet"
    transformed_parquet = PROCESSED_DIR / "transformed.parquet"

    raw_df.to_parquet(raw_parquet, index=False)
    cleaned.to_parquet(cleaned_parquet, index=False)
    transformed.to_parquet(transformed_parquet, index=False)

    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute("CREATE OR REPLACE TABLE raw_housing AS SELECT * FROM read_parquet(?)", [str(raw_parquet)])
    con.execute("CREATE OR REPLACE TABLE cleaned_housing AS SELECT * FROM read_parquet(?)", [str(cleaned_parquet)])
    con.execute(
        "CREATE OR REPLACE TABLE transformed_housing AS SELECT * FROM read_parquet(?)", [str(transformed_parquet)]
    )
    con.close()

    print("ETL complete.")
    print(f"Raw parquet: {raw_parquet}")
    print(f"Cleaned parquet: {cleaned_parquet}")
    print(f"Transformed parquet: {transformed_parquet}")
    print(f"DuckDB: {DUCKDB_PATH}")


if __name__ == "__main__":
    run_etl()
