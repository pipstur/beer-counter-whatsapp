from typing import Optional

import numpy as np
import pandas as pd

from utils import AGG_FREQ_MAP, CARRY_THRESHOLD_PCT, MAX_BEERS_PER_ENTRY, WEEKDAY_ORDER

SESSION_GAP = pd.Timedelta(hours=3)
COMEBACK_GAP = pd.Timedelta(days=7)
COMEBACK_WINDOW = pd.Timedelta(days=3)
# timestamps are WhatsApp wall-clock times stored with a "Z" suffix
LOCAL_TZ = "Europe/Belgrade"


def drop_outliers(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["beer_count"] <= MAX_BEERS_PER_ENTRY]


def local_now() -> pd.Timestamp:
    """Current wall-clock time in the same fake-UTC frame as the stored timestamps."""
    return pd.Timestamp.now(tz=LOCAL_TZ).tz_localize(None).tz_localize("UTC")


def session_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Beers per drinking session: consecutive entries of a user at most 3h apart."""
    d = df.sort_values(["user_name", "timestamp"])
    gap = d.groupby("user_name")["timestamp"].diff()
    session_id = (gap.isna() | (gap > SESSION_GAP)).cumsum()
    return (
        d.groupby(["user_name", session_id])["beer_count"]
        .sum()
        .rename("session_total")
        .reset_index(level=0)
    )


def _top(series: pd.Series) -> Optional[dict]:
    if series.empty:
        return None
    user = series.idxmax()
    return {"user": user, "value": int(series.loc[user])}


def _longest_streaks(df: pd.DataFrame) -> pd.Series:
    days = (
        df.assign(day=df["timestamp"].dt.normalize())[["user_name", "day"]]
        .drop_duplicates()
        .sort_values(["user_name", "day"])
    )
    run_break = days.groupby("user_name")["day"].diff() != pd.Timedelta(days=1)
    run_id = run_break.cumsum()
    return days.groupby(["user_name", run_id]).size().groupby("user_name").max()


def _best_comeback(df: pd.DataFrame) -> Optional[dict]:
    """Most beers within 3 days of returning after a 7+ day break (first max wins)."""
    best, best_value = None, 0
    d = df.sort_values(["user_name", "timestamp"])
    for user, group in d.groupby("user_name"):
        ts = group["timestamp"].dt.tz_convert(None).to_numpy()
        if len(ts) < 2:
            continue
        starts = np.flatnonzero(np.diff(ts) >= COMEBACK_GAP.to_timedelta64()) + 1
        if not len(starts):
            continue
        cum = np.concatenate([[0], group["beer_count"].to_numpy().cumsum()])
        ends = np.searchsorted(ts, ts[starts] + COMEBACK_WINDOW.to_timedelta64(), side="right")
        windows = cum[ends] - cum[starts]
        i = windows.argmax()
        if windows[i] > best_value:
            best, best_value = user, int(windows[i])
    return {"user": best, "value": best_value} if best is not None else None


def compute_achievements(df: pd.DataFrame) -> dict:
    hour = df["timestamp"].dt.hour
    weekday = df["timestamp"].dt.day_name()
    clean = drop_outliers(df)

    def top_in(mask: pd.Series) -> Optional[dict]:
        return _top(drop_outliers(df[mask]).groupby("user_name")["beer_count"].sum())

    weekend = ((weekday == "Friday") & (hour >= 18)) | weekday.isin(["Saturday", "Sunday"])
    sessions = session_totals(clean).groupby("user_name")["session_total"].max()

    return {
        "Noćna ptica 🦉": top_in((hour >= 23) | (hour < 4)),
        "Ranoranilac 🌅": top_in((hour >= 4) & (hour < 11)),
        "Vikendaš 🏖️": top_in(weekend),
        "Sprinter ⚡": _top(sessions),
        "Maratonac 🏃": _top(_longest_streaks(df)),
        "Povratak kralja 👑": _best_comeback(clean),
    }


def compute_user_features(df: pd.DataFrame) -> pd.DataFrame:
    hour = df["timestamp"].dt.hour
    weekday = df["timestamp"].dt.day_name()
    night = df["beer_count"].where((hour >= 23) | (hour < 4), 0)
    weekend = df["beer_count"].where(weekday.isin(["Friday", "Saturday", "Sunday"]), 0)

    by_user = df.assign(night=night, weekend=weekend, date=df["timestamp"].dt.date).groupby(
        "user_name"
    )
    total = by_user["beer_count"].sum()
    active_days = by_user["date"].nunique()

    return pd.DataFrame(
        {
            "night_ratio": by_user["night"].sum() / total,
            "weekend_ratio": by_user["weekend"].sum() / total,
            "avg_per_session": session_totals(df).groupby("user_name")["session_total"].mean(),
            "active_days": active_days,
            "avg_per_day": total / active_days,
        }
    ).reset_index()


def aggregate_beers(df: pd.DataFrame, level: str, by_user: bool = False) -> pd.DataFrame:
    time_key = pd.Grouper(key="timestamp", freq=AGG_FREQ_MAP[level])
    keys = ["user_name", time_key] if by_user else [time_key]
    return df.groupby(keys)["beer_count"].sum().reset_index()


def cumulative_global(df: pd.DataFrame, level: str) -> pd.DataFrame:
    df_agg = aggregate_beers(df, level)
    df_agg["cumulative"] = df_agg["beer_count"].cumsum()
    return df_agg


def cumulative_per_user(df: pd.DataFrame, level: str, top_n: int = 15) -> pd.DataFrame:
    top_users = df.groupby("user_name")["beer_count"].sum().nlargest(top_n).index
    df_agg = aggregate_beers(df[df["user_name"].isin(top_users)], level, by_user=True)
    df_agg = df_agg.sort_values("timestamp")
    df_agg["cumulative"] = df_agg.groupby("user_name")["beer_count"].cumsum()
    return df_agg


def leaderboard(df: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    return (
        df.groupby("user_name")["beer_count"]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .reset_index()
    )


def beers_by_hour(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(df["timestamp"].dt.hour)["beer_count"]
        .sum()
        .reindex(range(24), fill_value=0)
        .rename_axis("hour")
        .reset_index()
    )


def hour_weekday_matrix(df: pd.DataFrame, bin_hours: int = 4) -> pd.DataFrame:
    """Weekday x time-of-day beer totals in bin_hours blocks, Monday first, every block present."""
    hour_bin = df["timestamp"].dt.hour // bin_hours * bin_hours
    return (
        df.groupby([df["timestamp"].dt.day_name(), hour_bin])["beer_count"]
        .sum()
        .unstack(fill_value=0)
        .reindex(index=WEEKDAY_ORDER, columns=range(0, 24, bin_hours), fill_value=0)
    )


def rank_race_frames(df: pd.DataFrame, top_n: int = 10, max_weeks: int = 26) -> pd.DataFrame:
    """Weekly cumulative totals and ranks of the overall top users, for the animated race."""
    weekly = (
        df.groupby([pd.Grouper(key="timestamp", freq="W"), "user_name"])["beer_count"]
        .sum()
        .unstack(fill_value=0)
        .cumsum()
    )
    top_users = weekly.iloc[-1].nlargest(top_n).index
    weekly = weekly[top_users].tail(max_weeks)
    frames = weekly.reset_index().melt(
        id_vars="timestamp", var_name="user_name", value_name="cumulative"
    )
    frames["week"] = frames["timestamp"].dt.strftime("%Y-%m-%d")
    frames["rank"] = frames.groupby("week")["cumulative"].rank(method="first", ascending=False)
    return frames


def carry_of_week(df: pd.DataFrame, threshold_pct: float = CARRY_THRESHOLD_PCT) -> pd.DataFrame:
    """Top user of each week, kept only if they drank more than threshold_pct of that week."""
    week = df["timestamp"].dt.tz_convert(None).dt.to_period("W").astype(str)
    weekly = df.groupby([week, "user_name"])["beer_count"].sum()
    totals = weekly.groupby(level=0).sum()
    top = weekly.loc[weekly.groupby(level=0).idxmax()].reset_index()
    top.columns = ["week", "user_name", "beer_count"]
    top["pct"] = top["beer_count"] / top["week"].map(totals) * 100
    carried = top["pct"] > threshold_pct
    top.loc[~carried, ["user_name", "beer_count", "pct"]] = [None, 0, 0.0]
    return top.sort_values("week", ascending=False).reset_index(drop=True)


def headline_stats(df: pd.DataFrame, now: pd.Timestamp) -> dict:
    """Totals for this week vs last week, this week's top drinker and the last entry."""
    week_start = now.normalize() - pd.Timedelta(days=now.weekday())
    prev_start = week_start - pd.Timedelta(days=7)
    this_week = df[df["timestamp"] >= week_start]
    same_point_last_week = now - pd.Timedelta(days=7)
    last_week = df[(df["timestamp"] >= prev_start) & (df["timestamp"] < same_point_last_week)]
    top = _top(this_week.groupby("user_name")["beer_count"].sum())
    last = df.loc[df["timestamp"].idxmax()] if not df.empty else None
    weekly = df.groupby(pd.Grouper(key="timestamp", freq="W"))["beer_count"].sum()
    return {
        "total": int(df["beer_count"].sum()),
        "this_week": int(this_week["beer_count"].sum()),
        "last_week_same_point": int(last_week["beer_count"].sum()),
        "weekly_totals": weekly.tail(12).astype(int).tolist(),
        "top_this_week": top,
        "last_entry": None if last is None else (last["user_name"], last["timestamp"]),
    }
