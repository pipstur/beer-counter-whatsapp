import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

# the dashboard imports its helpers as the top-level "utils" package
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

from utils.wrapped_render import story_html  # noqa: E402
from utils.wrapped_utils import (  # noqa: E402
    assign_personalities,
    group_wrapped,
    orthodox_easter,
    user_wrapped,
    wrapped_context,
    wrapped_year,
    year_slice,
)


@pytest.fixture
def df():
    # 2026-03-02 is a Monday, 2026-03-06 a Friday, 2026-03-08 is Dan žena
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
        ("cid", "2026-03-07T00:45:00Z", 1),
        # dropped: another year, a zero-beer entry and a sender without a name
        ("cid", "2025-12-31T22:00:00Z", 9),
        ("cid", "2026-05-01T15:00:00Z", 0),
        ("unknown", "2026-03-02T10:30:00Z", 99),
    ]
    df = pd.DataFrame(rows, columns=["user_name", "timestamp", "beer_count"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return year_slice(df, 2026)


def test_wrapped_year():
    assert wrapped_year(pd.Timestamp("2026-12-31")) == 2026
    assert wrapped_year(pd.Timestamp("2027-01-05")) == 2026
    assert wrapped_year(pd.Timestamp("2027-11-30")) == 2026


def test_orthodox_easter():
    assert orthodox_easter(2024) == date(2024, 5, 5)
    assert orthodox_easter(2025) == date(2025, 4, 20)
    assert orthodox_easter(2026) == date(2026, 4, 12)


def test_year_slice(df):
    assert len(df) == 11
    assert df["timestamp"].dt.year.unique().tolist() == [2026]
    assert (df["beer_count"] > 0).all()
    assert "unknown" not in df["user_name"].tolist()


def test_group_wrapped(df):
    g = group_wrapped(df, wrapped_context(df), 2026, initial=240)
    json.dumps(g, allow_nan=False)
    assert g["total"] == 75 + 240
    assert g["people"] == 3
    assert g["months"][2] == 75 and sum(g["months"]) == 75
    assert len(g["calendar"]) == 365 and sum(g["calendar"]) == 75
    assert g["peak_day"]["date"] == "2. marta"
    assert g["peak_day"]["beers"] == 60
    assert [t["user"] for t in g["top10"]] == ["bob", "ana", "cid"]
    assert g["kings"] == [{"month": 3, "user": "bob", "beers": 61}]
    assert g["records"]["photo"] == {"user": "bob", "beers": 50, "date": "2. marta"}
    assert g["records"]["streak"] == {"user": "ana", "days": 3}
    assert g["rhythm"]["active_days"] == 7
    # ana and cid share one hour, far below the duo threshold
    assert g["duos"] == []
    assert [h["name"] for h in g["holidays"]] == ["Dan žena 🌷"]


def test_user_wrapped(df):
    ctx = wrapped_context(df)
    ana = user_wrapped(df, "ana", ctx, 2026)
    json.dumps(ana, allow_nan=False)
    assert (ana["total"], ana["rank"], ana["of"]) == (13, 2, 3)
    assert ana["first"] == {"date": "6. marta", "weekday": "Petak", "time": "23:30"}
    assert ana["milestones"] == [{"n": 1, "date": "6. marta"}, {"n": 10, "date": "20. marta"}]
    assert ana["streak"] == {"days": 3, "from": "6. marta", "to": "8. marta"}
    assert ana["pause"] == {"days": 11, "from": "8. marta", "to": "20. marta"}
    assert ana["rival"]["above"] == {"user": "bob", "rank": 1, "gap": 48}
    assert ana["rival"]["below"] == {"user": "cid", "rank": 3, "gap": 12}
    unlocked = {b["key"] for b in ana["badges"] if b["unlocked"]}
    # ana is alone in the week of March 16, so she carries it
    assert unlocked == {"first", "founder", "breakfast", "holiday", "carry"}

    bob = user_wrapped(df, "bob", ctx, 2026)
    # the 50-beer photo counts for the total but not for sessions
    assert bob["photo"]["beers"] == 50
    assert bob["session"]["beers"] == 10
    assert bob["session"]["duration"] == "1 h"
    assert user_wrapped(df, "nobody", ctx, 2026) is None


def test_assign_personalities():
    end = pd.Timestamp("2026-12-31", tz="UTC")
    quiet = dict(
        night=0.1,
        morning=0.0,
        day=0.1,
        weekend=0.4,
        weekday=0.4,
        coverage=0.2,
        per_day=2.0,
        per_entry=1.2,
        volatility=0.2,
        social=0.2,
    )
    rows = {
        "legend": {**quiet, "total": 1000},
        "owl": {**quiet, "total": 100, "night": 0.7},
        "weekender": {**quiet, "total": 90, "weekend": 0.9},
        "plain1": {**quiet, "total": 80},
        "plain2": {**quiet, "total": 70},
        "plain3": {**quiet, "total": 60},
        "ghost": {**quiet, "total": 1, "entries": 1, "first": "2026-02-01", "last": "2026-02-01"},
        "newbie": {**quiet, "total": 5, "entries": 3, "first": "2026-12-01", "last": "2026-12-20"},
        "mia": {**quiet, "total": 8, "entries": 6, "first": "2026-02-01", "last": "2026-05-01"},
        "tourist": {
            **quiet,
            "total": 8,
            "entries": 6,
            "first": "2026-02-01",
            "last": "2026-11-01",
        },
    }
    traits = pd.DataFrame.from_dict(rows, orient="index")
    traits["entries"] = traits["entries"].fillna(50)
    for col in ["first", "last"]:
        traits[col] = pd.to_datetime(traits[col].fillna("2026-06-01"), utc=True)

    personas = assign_personalities(traits, end)
    assert personas["persona"].to_dict() == {
        "legend": "legend",
        "owl": "night",
        "weekender": "weekend",
        "plain1": "zen",
        "plain2": "zen",
        "plain3": "zen",
        "ghost": "ghost",
        "newbie": "newbie",
        "mia": "mia",
        "tourist": "tourist",
    }
    assert personas.loc["owl", "radar_Noć"] == 1.0
    assert pd.isna(personas.loc["ghost", "radar_Noć"])


def test_story_html_escapes_names(df):
    payload = {"mode": "user", "user": "</script><img src=x onerror=alert(1)>"}
    html = story_html(payload)
    assert "</script><img" not in html
    start = html.index('<script id="story-data" type="application/json">') + len(
        '<script id="story-data" type="application/json">'
    )
    data = html[start : html.index("</script>", start)]
    assert json.loads(data) == payload
