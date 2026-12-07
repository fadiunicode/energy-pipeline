import pandas as pd
import pandera.errors
import pytest

from energy_pipeline.validate import validate_hourly


def hourly_table(consumption=(3500.0, 3600.0)):
    """A small hourly table that follows HOURLY_SCHEMA."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=2, freq="1h", tz="UTC"),
            "consumption_mw": list(consumption),
            "solar_mw": [0.0, 10.0],
            "wind_mw": [50.0, 60.0],
            "hydro_mw": [-20.0, 800.0],
            "thermal_mw": [100.0, 110.0],
            "temperature_c": [8.5, 9.0],
            "wind_kmh": [12.0, 15.0],
            "humidity_pct": [70, 75],
        }
    )


def test_validate_hourly_accepts_a_correct_table():
    result = validate_hourly(hourly_table())
    assert len(result) == 2


def test_validate_hourly_rejects_negative_consumption():
    with pytest.raises(pandera.errors.SchemaErrors):
        validate_hourly(hourly_table(consumption=(3500.0, -40.0)))
