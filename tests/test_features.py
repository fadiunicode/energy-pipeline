import pandas as pd
import pytest

from energy_pipeline.features import build_daily_features, make_target, time_split


def invented_daily(days: int = 30) -> pd.DataFrame:
    """A small daily table: consumption rises by 10 MW per day from 3000, from 1 January."""
    dates = pd.date_range("2025-01-01", periods=days, freq="D")
    return pd.DataFrame(
        {
            "date": dates.date,
            "mean_mw": [3000.0 + 10 * i for i in range(days)],
            "mean_temperature_c": 8.0,
        }
    )


def test_build_daily_features_lags():
    table = build_daily_features(invented_daily())
    first = table.iloc[0]
    assert str(first["date"]) == "2025-01-08"
    assert first["mean_mw_lag1"] == 3060.0  # 7 January
    assert first["mean_mw_lag7"] == 3000.0  # 1 January


def test_time_split_train_before_test():
    table = build_daily_features(invented_daily())
    train, test = time_split(table, test_days=5)
    assert len(test) == 5
    assert train["date"].max() < test["date"].min()


def test_make_target_refuses_a_single_class():
    table = build_daily_features(invented_daily())
    train, test = time_split(table, test_days=5)
    # consumption only rises, so every test day is above the training threshold
    with pytest.raises(ValueError):
        make_target(train, test)
