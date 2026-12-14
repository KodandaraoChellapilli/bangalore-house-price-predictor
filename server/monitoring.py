from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import numpy as np
from scipy.stats import ks_2samp


@dataclass
class MonitoringState:
    request_count: int = 0
    error_count: int = 0
    invalid_input_count: int = 0
    total_response_time_ms: float = 0.0
    predictions: List[float] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)
    sqfts: List[float] = field(default_factory=list)
    bhks: List[int] = field(default_factory=list)
    baths: List[int] = field(default_factory=list)
    variants: List[str] = field(default_factory=list)


class MonitoringStore:
    def __init__(self, data_dir: Path) -> None:
        self._state = MonitoringState()
        self._lock = threading.Lock()
        self._data_dir = data_dir
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._predictions_log_path = self._data_dir / "prediction_events.jsonl"

    def record_request(self, *, duration_ms: float, status_code: int, invalid_input: bool = False) -> None:
        with self._lock:
            self._state.request_count += 1
            self._state.total_response_time_ms += duration_ms
            if status_code >= 400:
                self._state.error_count += 1
            if invalid_input:
                self._state.invalid_input_count += 1

    def record_invalid_input(self) -> None:
        with self._lock:
            self._state.invalid_input_count += 1

    def record_prediction(
        self,
        *,
        model_version: str,
        model_variant: str,
        location: str,
        total_sqft: float,
        bhk: int,
        bath: int,
        prediction_lakhs: float,
        request_id: str,
    ) -> None:
        event = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "model_version": model_version,
            "model_variant": model_variant,
            "location": location,
            "total_sqft": total_sqft,
            "bhk": bhk,
            "bath": bath,
            "prediction_lakhs": prediction_lakhs,
        }
        with self._lock:
            self._state.predictions.append(prediction_lakhs)
            self._state.locations.append(location)
            self._state.sqfts.append(total_sqft)
            self._state.bhks.append(bhk)
            self._state.baths.append(bath)
            self._state.variants.append(model_variant)
        with self._predictions_log_path.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(event) + "\n")

    def summary(self) -> Dict[str, object]:
        with self._lock:
            avg_response = (
                self._state.total_response_time_ms / self._state.request_count if self._state.request_count else 0.0
            )
            prediction_distribution = {
                "count": len(self._state.predictions),
                "p50": float(np.percentile(self._state.predictions, 50)) if self._state.predictions else None,
                "p90": float(np.percentile(self._state.predictions, 90)) if self._state.predictions else None,
                "min": float(np.min(self._state.predictions)) if self._state.predictions else None,
                "max": float(np.max(self._state.predictions)) if self._state.predictions else None,
            }
            top_locations = {}
            for loc in self._state.locations:
                top_locations[loc] = top_locations.get(loc, 0) + 1
            variant_distribution = {}
            for variant in self._state.variants:
                variant_distribution[variant] = variant_distribution.get(variant, 0) + 1

            return {
                "total_requests": self._state.request_count,
                "error_count": self._state.error_count,
                "invalid_input_count": self._state.invalid_input_count,
                "error_rate": (self._state.error_count / self._state.request_count) if self._state.request_count else 0,
                "avg_response_time_ms": round(avg_response, 2),
                "prediction_distribution": prediction_distribution,
                "top_locations": dict(sorted(top_locations.items(), key=lambda item: item[1], reverse=True)[:10]),
                "variant_distribution": variant_distribution,
            }

    def drift_report(self, training_feature_stats: Dict[str, Dict[str, float]]) -> Dict[str, object]:
        with self._lock:
            incoming = {
                "total_sqft": np.array(self._state.sqfts, dtype=float),
                "bhk": np.array(self._state.bhks, dtype=float),
                "bath": np.array(self._state.baths, dtype=float),
            }

        drift_metrics = {}
        for feature, stats in training_feature_stats.items():
            current = incoming.get(feature)
            if current is None or len(current) < 30:
                drift_metrics[feature] = {
                    "status": "insufficient_data",
                    "samples": int(0 if current is None else len(current)),
                }
                continue
            baseline = np.random.normal(loc=stats["mean"], scale=max(stats["std"], 1e-6), size=len(current))
            ks_stat, p_value = ks_2samp(baseline, current)
            drift_metrics[feature] = {
                "samples": int(len(current)),
                "ks_statistic": float(ks_stat),
                "p_value": float(p_value),
                "status": "drift_detected" if p_value < 0.05 else "stable",
            }
        return {"generated_at_unix": int(time.time()), "feature_drift": drift_metrics}
