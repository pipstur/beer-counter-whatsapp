import sys
from pathlib import Path

import pandas as pd
import pytest

# the dashboard imports its helpers as the top-level "utils" package
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

from utils.compute_utils import (  # noqa: E402
    beers_by_hour,
    carry_of_week,
    compute_achievements,
    compute_user_features,
    hour_weekday_matrix,
)


@pytest.fixture
def df():
    # 2026-03-02 is a Monday, 2026-03-06 and 2026-03-20 are Fridays
    rows = [
        ("ana", "2026-03-06T23:30:00Z", 2),
        ("ana", "2026-03-07T00:30:00Z", 3),
        ("ana", "2026-03-07T08:00:00Z", 1),
        ("ana", "2026-03-08T20:00:00Z", 1),
        ("ana", "2026-03-20T18:00:00Z", 4),
        ("ana", "2026-03-22T12:00:00Z", 2),
        ("bob", "2026-03-02T10:00:00Z", 5),
        ("bob", "2026-03-02T11:00:00Z", 5),
        ("bob", "2026-03-02T12:00:00Z", 50),
        ("bob", "2026-03-03T21:00:00Z", 1),
    ]
    df = pd.DataFrame(rows, columns=["user_name", "timestamp", "beer_count"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return df


def test_compute_achievements(df):
    achievements = {k.split()[0]: v for k, v in compute_achievements(df).items()}
    assert achievements == {
        "Noćna": {"user": "ana", "value": 5},
        "Ranoranilac": {"user": "bob", "value": 5},
        "Vikendaš": {"user": "ana", "value": 13},
        # bob's 50-beer entry is above MAX_BEERS_PER_ENTRY, so it is left out
        "Sprinter": {"user": "bob", "value": 10},
        "Maratonac": {"user": "ana", "value": 3},
        "Povratak": {"user": "ana", "value": 6},
    }


def test_compute_achievements_empty(df):
    assert all(v is None for v in compute_achievements(df.iloc[:0]).values())


def test_compute_user_features(df):
    features = compute_user_features(df).set_index("user_name")
    assert features.loc["ana"].to_dict() == pytest.approx(
        {
            "night_ratio": 5 / 13,
            "weekend_ratio": 1.0,
            "avg_per_session": 13 / 5,
            "active_days": 5,
            "avg_per_day": 13 / 5,
        }
    )
    assert features.loc["bob"].to_dict() == pytest.approx(
        {
            "night_ratio": 0.0,
            "weekend_ratio": 0.0,
            "avg_per_session": 30.5,
            "active_days": 2,
            "avg_per_day": 30.5,
        }
    )


def test_carry_of_week(df):
    carry = carry_of_week(df, threshold_pct=95)
    assert carry["week"].tolist() == ["2026-03-16/2026-03-22", "2026-03-02/2026-03-08"]
    assert carry["user_name"].tolist() == ["ana", None]
    assert carry["beer_count"].tolist() == [6, 0]


def test_hour_and_weekday_buckets(df):
    assert beers_by_hour(df).set_index("hour")["beer_count"].sum() == df["beer_count"].sum()
    matrix = hour_weekday_matrix(df)
    assert matrix.shape == (7, 6)
    assert matrix.loc["Monday", 8] == 10
    assert matrix.loc["Monday", 12] == 50
    assert matrix.loc["Friday", 20] == 2
    assert matrix.loc["Saturday", 0] == 3
