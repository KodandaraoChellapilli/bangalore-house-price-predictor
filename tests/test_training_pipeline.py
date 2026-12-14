import json
from pathlib import Path

from model.train_model import train_and_export


def test_training_pipeline_generates_artifacts():
    model_info = train_and_export(random_seed=42, test_size=0.25, cv_folds=3, mlflow_experiment="EstateIQ-Test")
    assert "model_version" in model_info
    assert "metrics" in model_info
    assert model_info["metrics"]["r2"] > 0

    latest_dir = Path("model/artifacts/latest")
    assert (latest_dir / "model_pipeline.joblib").exists()
    assert (latest_dir / "model_info.json").exists()
    assert (latest_dir / "feature_schema.json").exists()
    assert (latest_dir / "reports" / "model_comparison.csv").exists()

    with (latest_dir / "model_info.json").open("r", encoding="utf-8") as fp:
        payload = json.load(fp)
    assert payload["model_version"].startswith("estateiq-")
