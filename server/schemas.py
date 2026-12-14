from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field, ValidationError, field_validator


class PredictionRequest(BaseModel):
    total_sqft: float = Field(..., gt=200)
    bhk: int = Field(..., ge=1, le=20)
    bath: int = Field(..., ge=1, le=20)
    location: str = Field(..., min_length=1, max_length=120)

    @field_validator("location")
    @classmethod
    def validate_location(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("location must not be empty")
        return normalized

    @field_validator("bath")
    @classmethod
    def validate_bath(cls, value: int, info) -> int:
        bhk = info.data.get("bhk")
        if bhk is not None and value > bhk + 1:
            raise ValueError("bathrooms cannot exceed bhk by more than 1")
        return value


def parse_prediction_payload(payload: Dict[str, Any]) -> PredictionRequest:
    try:
        return PredictionRequest.model_validate(payload)
    except ValidationError as exc:
        messages: List[Dict[str, str]] = []
        for issue in exc.errors():
            location = ".".join(str(part) for part in issue.get("loc", []))
            messages.append({"field": location, "message": issue.get("msg", "invalid value")})
        raise ValueError(messages) from exc
