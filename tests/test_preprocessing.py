import pandas as pd
import pytest

from model.preprocessing import convert_sqft_to_num, prepare_training_dataset, validate_training_frame


def _sample_raw_df():
    return pd.DataFrame(
        [
            {
                "area_type": "Super built-up  Area",
                "availability": "Ready To Move",
                "location": "Whitefield",
                "size": "2 BHK",
                "society": "SocietyA",
                "total_sqft": "1000-1200",
                "bath": 2,
                "balcony": 1,
                "price": 55.0,
            },
            {
                "area_type": "Super built-up  Area",
                "availability": "Ready To Move",
                "location": "Whitefield",
                "size": "3 BHK",
                "society": "SocietyB",
                "total_sqft": "1600",
                "bath": 3,
                "balcony": 2,
                "price": 90.0,
            },
            {
                "area_type": "Built-up  Area",
                "availability": "Ready To Move",
                "location": "Indira Nagar",
                "size": "2 BHK",
                "society": "SocietyC",
                "total_sqft": "1200",
                "bath": 2,
                "balcony": 1,
                "price": 110.0,
            },
            {
                "area_type": "Built-up  Area",
                "availability": "Ready To Move",
                "location": "Indira Nagar",
                "size": "3 BHK",
                "society": "SocietyD",
                "total_sqft": "1800",
                "bath": 3,
                "balcony": 2,
                "price": 175.0,
            },
        ]
    )


def test_convert_sqft_to_num_range():
    assert convert_sqft_to_num("1000-1200") == 1100
    assert convert_sqft_to_num("1500") == 1500
    assert convert_sqft_to_num("invalid") is None


def test_validate_training_frame_rejects_missing_columns():
    bad = pd.DataFrame([{"location": "Whitefield"}])
    with pytest.raises(ValueError):
        validate_training_frame(bad)


def test_prepare_training_dataset_shapes():
    dataset, meta = prepare_training_dataset(_sample_raw_df())
    assert list(dataset.feature_columns) == ["total_sqft", "bath", "bhk", "location"]
    assert len(dataset.features) == len(dataset.target)
    assert meta["cleaned_row_count"] > 0
