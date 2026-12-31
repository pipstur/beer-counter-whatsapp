"""Stats behind the yearly Wrapped recap. Every payload is plain JSON-safe data."""

import math
from collections import Counter
from datetime import date, timedelta
from itertools import combinations
from typing import Optional

import numpy as np
import pandas as pd

from utils import ACHIEVEMENT_INFO, WEEKDAY_ORDER, WEEKDAY_SR
from utils.compute_utils import (
    SESSION_GAP,
    _longest_streaks,
    carry_of_week,
    compute_achievements,
    drop_outliers,
)
from utils.wrapped_content import (
    BADGES,
    BATHTUB_LITERS,
    BUDDY_MIN_SHARED,
    CAN_HEIGHT_M,
    COVERAGE_MIN_SPAN_DAYS,
    DUO_MIN_SHARED,
    EASTER_NAME,
    EXTRA_AWARDS,
    FORECAST_WINDOW_DAYS,
    GHOST_MAX_ENTRIES,
    GOOD_FRIDAY_NAME,
    HIDDEN_USERS,
    HOLIDAYS,
    KCAL_PER_BEER,
    KCAL_PER_BUREK,
    KOPAONIK_M,
    LANDMARKS,
    LEGEND_TOP_SHARE,
    LITERS_PER_BEER,
    MIA_IDLE_DAYS,
    MILESTONES,
    MIN_BEERS_FOR_TYPE,
    MIN_TRAIT_PCT,
    MONTHS_GEN,
    MONTHS_SR,
    NEWBIE_DAYS,
    PERSONA_TRAITS,
    PERSONAS,
    RADAR_AXES,
    RSD_PER_BEER,
    RSD_PER_EUR,
    SOCIAL_CROWD,
    SYNC_MAX_CROWD,
)

# night beers belong to the evening they started in
DRINKING_DAY_OFFSET = pd.Timedelta(hours=6)
LEAGUES = {
    "night": ("🦉", "Noćna liga"),
    "weekend": ("🏖️", "Vikend liga"),
    "morning": ("🌅", "Jutarnja liga"),
    "active_days": ("📅", "Redovnost"),
    "streak": ("🔥", "Najduži niz"),
    "session": ("⚡", "Najveća sesija"),
}


# ---------- small helpers ----------


def wrapped_year(now: pd.Timestamp) -> int:
    """December shows the year that is ending, the rest of the year shows the last one."""
    return now.year if now.month == 12 else now.year - 1


def year_slice(df: pd.DataFrame, year: int) -> pd.DataFrame:
    return df[
        (df["timestamp"].dt.year == year)
        & (df["beer_count"] > 0)
        & ~df["user_name"].isin(HIDDEN_USERS)
    ]


def orthodox_easter(year: int) -> date:
    """Meeus' Julian algorithm, shifted to the Gregorian calendar (valid 1900-2099)."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return date(year, month, day + 1) + timedelta(days=13)


def holidays(year: int) -> dict:
    days = {date(year, m, d): name for (m, d), name in HOLIDAYS.items()}
    easter = orthodox_easter(year)
    days[easter] = EASTER_NAME
    days[easter - timedelta(days=2)] = GOOD_FRIDAY_NAME
    return dict(sorted(days.items()))


def _day_label(ts) -> str:
    return f"{ts.day}. {MONTHS_GEN[ts.month - 1]}"


def _moment(ts: pd.Timestamp) -> dict:
    return {
        "date": _day_label(ts),
        "weekday": WEEKDAY_SR[ts.day_name()],
        "time": ts.strftime("%H:%M"),
    }


def _minutes_label(minutes: float) -> str:
    minutes = int(round(minutes))
    if minutes < 60:
        return f"{minutes} min"
    hours, rest = divmod(minutes, 60)
    return f"{hours} h {rest} min" if rest else f"{hours} h"


def _top(series: pd.Series) -> Optional[dict]:
    series = series[series > 0]
    if series.empty:
        return None
    user = series.idxmax()
    return {"user": user, "value": int(series.loc[user])}


def _json_safe(value):
    """Recursively turn numpy/pandas scalars into plain Python, NaN into None."""
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return None if not math.isfinite(value) else float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def perspective(total: int) -> dict:
    liters = total * LITERS_PER_BEER
    kcal = total * KCAL_PER_BEER
    rsd = total * RSD_PER_BEER
    cans_m = total * CAN_HEIGHT_M
    landmark = None
    for name, height in LANDMARKS:
        if cans_m >= height:
            landmark = {"name": name, "times": round(cans_m / height, 1)}
    return {
        "liters": round(liters),
        "bathtubs": round(liters / BATHTUB_LITERS, 1),
        "kcal": kcal,
        "bureks": round(kcal / KCAL_PER_BUREK),
        "rsd": rsd,
        "eur": round(rsd / RSD_PER_EUR),
        "cans_m": round(cans_m, 1),
        "cans_km": round(cans_m / 1000, 1),
        "kopaonik_x": round(cans_m / KOPAONIK_M, 1),
        "landmark": landmark,
    }


def monthly(df: pd.DataFrame) -> list:
    return (
        df.groupby(df["timestamp"].dt.month)["beer_count"]
        .sum()
        .reindex(range(1, 13), fill_value=0)
        .tolist()
    )


def calendar_values(df: pd.DataFrame, year: int) -> list:
    """Beers for every day of the year, Jan 1 first."""
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D", tz="UTC")
    return (
        df.groupby(df["timestamp"].dt.normalize())["beer_count"]
        .sum()
        .reindex(days, fill_value=0)
        .astype(int)
        .tolist()
    )


def hourly(df: pd.DataFrame) -> list:
    return (
        df.groupby(df["timestamp"].dt.hour)["beer_count"]
        .sum()
        .reindex(range(24), fill_value=0)
        .tolist()
    )


def weekdays(df: pd.DataFrame) -> list:
    """Beers per weekday, Monday first."""
    return (
        df.groupby(df["timestamp"].dt.dayofweek)["beer_count"]
        .sum()
        .reindex(range(7), fill_value=0)
        .tolist()
    )


def sessions(df: pd.DataFrame) -> pd.DataFrame:
    """Drinking sessions (entries at most 3h apart) with start, end and beers."""
    d = df.sort_values(["user_name", "timestamp"])
    gap = d.groupby("user_name")["timestamp"].diff()
    session_id = (gap.isna() | (gap > SESSION_GAP)).cumsum()
    return (
        d.groupby(session_id)
        .agg(
            user_name=("user_name", "first"),
            start=("timestamp", "min"),
            end=("timestamp", "max"),
            beers=("beer_count", "sum"),
        )
        .reset_index(drop=True)
    )


def _session_info(row: pd.Series) -> dict:
    return {
        "user": row["user_name"],
        "beers": int(row["beers"]),
        "date": _day_label(row["start"]),
        "duration": _minutes_label((row["end"] - row["start"]).total_seconds() / 60),
    }


def _streak_and_pause(days: pd.Series) -> tuple:
    """Longest run of consecutive days and longest break between active days."""
    days = pd.Series(sorted(days.unique()))
    if days.empty:
        return None, None
    step = days.diff().dt.days
    run_id = (step != 1).cumsum()
    runs = days.groupby(run_id).agg(["first", "last", "size"])
    best = runs.loc[runs["size"].idxmax()]
    streak = {
        "days": int(best["size"]),
        "from": _day_label(best["first"]),
        "to": _day_label(best["last"]),
    }
    pause = None
    if len(days) > 1 and step.max() > 1:
        i = int(step.idxmax())
        pause = {
            "days": int(step.max()) - 1,
            "from": _day_label(days[i - 1]),
            "to": _day_label(days[i]),
        }
    return streak, pause


def _forecast(df: pd.DataFrame, end: pd.Timestamp) -> int:
    window = df[df["timestamp"] > end - pd.Timedelta(days=FORECAST_WINDOW_DAYS)]
    return int(round(window["beer_count"].sum() / FORECAST_WINDOW_DAYS * 365))


# ---------- whole-group tables ----------


def _monthly_volatility(df: pd.DataFrame) -> pd.Series:
    """Coefficient of variation of monthly totals, over each user's active month span."""
    table = (
        df.groupby(["user_name", df["timestamp"].dt.month])["beer_count"]
        .sum()
        .unstack(fill_value=0)
    )
    out = {}
    for user, row in zip(table.index, table.to_numpy()):
        active = np.flatnonzero(row)
        span = row[active[0] : active[-1] + 1]
        out[user] = span.std() / span.mean() if len(span) >= 3 else 0.0
    return pd.Series(out, dtype=float)


def user_traits(df: pd.DataFrame) -> pd.DataFrame:
    """Per-user habits that personalities and leagues are built from."""
    ts = df["timestamp"]
    hour = ts.dt.hour
    wd = ts.dt.dayofweek
    beers = df["beer_count"]
    crowd = df.groupby(ts.dt.floor("h"))["user_name"].transform("nunique")
    parts = pd.DataFrame(
        {
            "user_name": df["user_name"],
            "beers": beers,
            "night": beers.where((hour >= 23) | (hour < 4), 0),
            "morning": beers.where((hour >= 6) & (hour < 12), 0),
            "day": beers.where((hour >= 12) & (hour < 18), 0),
            "weekend": beers.where(((wd == 4) & (hour >= 18)) | (wd >= 5), 0),
            "weekday": beers.where(wd <= 3, 0),
            "monday": beers.where(wd == 0, 0),
            "social": (crowd >= SOCIAL_CROWD).astype(float),
            "date": ts.dt.normalize(),
            "timestamp": ts,
        }
    )
    g = parts.groupby("user_name")
    total = g["beers"].sum()
    traits = pd.DataFrame(
        {
            "total": total,
            "entries": g.size(),
            "active_days": g["date"].nunique(),
            "first": g["timestamp"].min(),
            "last": g["timestamp"].max(),
            "max_entry": g["beers"].max(),
            "social": g["social"].mean(),
        }
    )
    for col in ["night", "morning", "day", "weekend", "weekday", "monday"]:
        traits[f"{col}_beers"] = g[col].sum()
        traits[col] = traits[f"{col}_beers"] / total
    span = (traits["last"].dt.normalize() - traits["first"].dt.normalize()).dt.days + 1
    traits["coverage"] = traits["active_days"] / span.clip(lower=COVERAGE_MIN_SPAN_DAYS)
    traits["per_day"] = total / traits["active_days"]
    traits["per_entry"] = total / traits["entries"]
    traits["volatility"] = _monthly_volatility(df).reindex(traits.index, fill_value=0.0)
    return traits


def assign_personalities(traits: pd.DataFrame, end: pd.Timestamp) -> pd.DataFrame:
    """Persona key, runner-up and DNA radar values (percentiles among regulars) per user."""
    persona = pd.Series("tourist", index=traits.index, dtype=object)
    small = traits["total"] < MIN_BEERS_FOR_TYPE
    idle = (end - traits["last"]).dt.days
    persona[small & (idle >= MIA_IDLE_DAYS)] = "mia"
    persona[small & (traits["entries"] <= GHOST_MAX_ENTRIES)] = "ghost"
    persona[small & (traits["first"] >= end - pd.Timedelta(days=NEWBIE_DAYS))] = "newbie"

    out = pd.DataFrame({"persona": persona, "runner_up": None})
    regulars = traits[~small]
    if regulars.empty:
        return out

    pct = pd.DataFrame(
        {key: regulars[col].rank(pct=True) for key, (col, _) in PERSONA_TRAITS.items()}
    )
    passes = pd.DataFrame(
        {
            key: (
                (pct[key] > 1 - LEGEND_TOP_SHARE)
                if minimum is None
                else (regulars[col] >= minimum)
            )
            for key, (col, minimum) in PERSONA_TRAITS.items()
        }
    )
    scores = pct.where(passes, 0.0)
    ranked = np.argsort(-scores.to_numpy(), axis=1, kind="stable")
    keys = np.array(list(PERSONA_TRAITS))
    best_score = scores.max(axis=1)
    second_score = np.take_along_axis(scores.to_numpy(), ranked[:, 1:2], axis=1)[:, 0]

    out.loc[regulars.index, "persona"] = np.where(
        best_score >= MIN_TRAIT_PCT, keys[ranked[:, 0]], "zen"
    )
    out.loc[regulars.index, "runner_up"] = np.where(
        (best_score >= MIN_TRAIT_PCT) & (second_score >= MIN_TRAIT_PCT),
        keys[ranked[:, 1]],
        None,
    )
    for label, col in RADAR_AXES.items():
        out.loc[regulars.index, f"radar_{label}"] = regulars[col].rank(pct=True)
    return out


def sync_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """Pairs of users who posted in the same hour, scored by cosine of their hour sets."""
    buckets = df.assign(bucket=df["timestamp"].dt.floor("h"))[
        ["bucket", "user_name"]
    ].drop_duplicates()
    hours = buckets.groupby("user_name").size()
    counts: Counter = Counter()
    for _, users in buckets.groupby("bucket")["user_name"]:
        if 1 < len(users) <= SYNC_MAX_CROWD:
            counts.update(combinations(sorted(users), 2))
    pairs = pd.DataFrame([(a, b, n) for (a, b), n in counts.items()], columns=["a", "b", "shared"])
    pairs["score"] = pairs["shared"] / np.sqrt(
        pairs["a"].map(hours).astype(float) * pairs["b"].map(hours).astype(float)
    )
    return pairs.sort_values(["score", "shared"], ascending=False, ignore_index=True)


def beer_twins(df: pd.DataFrame, users: pd.Index) -> pd.DataFrame:
    """Most similar user by 2-hour and weekday drinking profile."""
    d = df[df["user_name"].isin(users)]
    if d["user_name"].nunique() < 2:
        return pd.DataFrame(columns=["twin", "match"])
    hours = (
        d.groupby(["user_name", d["timestamp"].dt.hour // 2])["beer_count"]
        .sum()
        .unstack(fill_value=0)
        .reindex(columns=range(12), fill_value=0)
    )
    days = (
        d.groupby(["user_name", d["timestamp"].dt.dayofweek])["beer_count"]
        .sum()
        .unstack(fill_value=0)
        .reindex(columns=range(7), fill_value=0)
    )
    profile = pd.concat(
        [hours.div(hours.sum(axis=1), axis=0), days.div(days.sum(axis=1), axis=0)], axis=1
    )
    raw = profile.to_numpy(dtype=float)

    def cosine(m: np.ndarray) -> np.ndarray:
        unit = m / np.linalg.norm(m, axis=1, keepdims=True).clip(min=1e-9)
        return unit @ unit.T

    # centering first makes "drinks in the evening like everyone" not count as similarity
    similar = cosine(raw - raw.mean(axis=0))
    np.fill_diagonal(similar, -np.inf)
    best = similar.argmax(axis=1)
    match = cosine(raw)[np.arange(len(raw)), best]
    return pd.DataFrame({"twin": profile.index[best], "match": match}, index=profile.index)


def monthly_kings(df: pd.DataFrame) -> list:
    per_month = df.groupby([df["timestamp"].dt.month, "user_name"])["beer_count"].sum()
    top = per_month.loc[per_month.groupby(level=0).idxmax()]
    return [{"month": int(m), "user": u, "beers": int(v)} for (m, u), v in top.items()]


def _opener_closer(df: pd.DataFrame) -> tuple:
    drinking_day = (df["timestamp"] - DRINKING_DAY_OFFSET).dt.normalize()
    by_day = (
        df.assign(drinking_day=drinking_day)
        .sort_values("timestamp")
        .groupby("drinking_day")["user_name"]
    )
    return by_day.first().value_counts(), by_day.last().value_counts()


def leagues(df: pd.DataFrame, traits: pd.DataFrame) -> pd.DataFrame:
    """Raw values per user for the category rankings on the personal recap."""
    clean = drop_outliers(df)
    return pd.DataFrame(
        {
            "night": traits["night_beers"],
            "weekend": traits["weekend_beers"],
            "morning": traits["morning_beers"],
            "active_days": traits["active_days"],
            "streak": _longest_streaks(df),
            "session": sessions(clean).groupby("user_name")["beers"].max(),
        }
    ).fillna(0)


def wrapped_context(df: pd.DataFrame) -> dict:
    """Group-wide tables shared by the group recap and every personal recap."""
    end = df["timestamp"].max()
    totals = (
        df.groupby("user_name")["beer_count"].sum().sort_values(ascending=False, kind="stable")
    )
    traits = user_traits(df)
    personas = assign_personalities(traits, end)
    regulars = traits.index[traits["total"] >= MIN_BEERS_FOR_TYPE]
    carried = carry_of_week(df)["user_name"].dropna().value_counts()
    return {
        "end": end,
        "totals": totals,
        "ranks": totals.rank(method="min", ascending=False).astype(int),
        "traits": traits,
        "personas": personas,
        "pairs": sync_pairs(df),
        "twins": beer_twins(df, regulars),
        "kings": monthly_kings(df),
        "carried": carried,
        "leagues": leagues(df, traits),
    }


# ---------- group recap ----------


def _awards(df: pd.DataFrame, ctx: dict) -> list:
    awards = []
    for title, result in compute_achievements(df).items():
        name, emoji = title.rsplit(" ", 1)
        info = ACHIEVEMENT_INFO[title]
        awards.append(
            {
                "title": name,
                "emoji": emoji,
                "desc": info["description"],
                "unit": info.get("unit", "piva"),
                **(result or {"user": None, "value": 0}),
            }
        )

    clean = drop_outliers(df)
    hour = clean["timestamp"].dt.hour
    openers, closers = _opener_closer(df)
    traits = ctx["traits"]
    extra = {
        "Otvarač": _top(openers),
        "Gasi svetlo": _top(closers),
        "Ponedeljak heroj": _top(traits["monday_beers"]),
        "Ručak sa pivom": _top(
            clean[(hour >= 12) & (hour < 18)].groupby("user_name")["beer_count"].sum()
        ),
        "Najverniji": _top(traits["active_days"]),
        "Carry kralj": _top(ctx["carried"]),
    }
    for title, result in extra.items():
        emoji, desc, unit = EXTRA_AWARDS[title]
        awards.append(
            {
                "title": title,
                "emoji": emoji,
                "desc": desc,
                "unit": unit,
                **(result or {"user": None, "value": 0}),
            }
        )
    return awards


def _records(df: pd.DataFrame) -> dict:
    photo = df.loc[df["beer_count"].idxmax()]
    all_sessions = sessions(drop_outliers(df))
    streaks = _longest_streaks(df)
    per_day = df.groupby(["user_name", df["timestamp"].dt.normalize()])["beer_count"].sum()
    best_day_user, best_day = per_day.idxmax()
    return {
        "photo": {
            "user": photo["user_name"],
            "beers": int(photo["beer_count"]),
            "date": _day_label(photo["timestamp"]),
        },
        "session": (
            _session_info(all_sessions.loc[all_sessions["beers"].idxmax()])
            if not all_sessions.empty
            else None
        ),
        "streak": {"user": streaks.idxmax(), "days": int(streaks.max())},
        "day": {
            "user": best_day_user,
            "beers": int(per_day.max()),
            "date": _day_label(best_day),
        },
    }


def _holiday_stats(df: pd.DataFrame, year: int) -> list:
    day = df["timestamp"].dt.date
    out = []
    for when, name in holidays(year).items():
        that_day = df[day == when]
        if that_day.empty:
            continue
        top = _top(that_day.groupby("user_name")["beer_count"].sum())
        out.append(
            {
                "name": name,
                "date": _day_label(when),
                "beers": int(that_day["beer_count"].sum()),
                "top": top["user"] if top else None,
            }
        )
    return out


def persona_counts(personas: pd.DataFrame) -> list:
    counts = personas["persona"].value_counts()
    return [{"key": key, "count": int(n)} for key, n in counts.items()]


def group_wrapped(df: pd.DataFrame, ctx: dict, year: int, initial: int = 0) -> dict:
    totals = ctx["totals"]
    counted = int(df["beer_count"].sum())
    total = counted + initial
    ts = df["timestamp"]

    ordered = ts.sort_values()
    gaps = ordered.diff()
    gap_end = gaps.idxmax()
    gap_start = ordered.shift().loc[gap_end]
    span_minutes = (ordered.iloc[-1] - ordered.iloc[0]).total_seconds() / 60

    daily = df.groupby(ts.dt.normalize())["beer_count"].sum()
    peak = daily.idxmax()
    peak_users = df[ts.dt.normalize() == peak].groupby("user_name")["beer_count"].sum().nlargest(3)

    slots = df.groupby([ts.dt.dayofweek, ts.dt.hour])["beer_count"].sum()
    slot_day, slot_hour = slots.idxmax()

    months = monthly(df)
    week = weekdays(df)
    first_seen = ctx["traits"]["first"].dt.month.value_counts()
    personas = ctx["personas"]
    defining = personas[~personas["persona"].isin(["zen", "ghost", "tourist", "newbie", "mia"])]
    crew_type = (defining if not defining.empty else personas)["persona"].value_counts().index[0]

    duos = ctx["pairs"][ctx["pairs"]["shared"] >= DUO_MIN_SHARED].head(3)
    kings = ctx["kings"]
    crowns = Counter(k["user"] for k in kings)

    payload = {
        "mode": "group",
        "year": year,
        "total": total,
        "initial": initial,
        "entries": len(df),
        "people": len(totals),
        "perspective": perspective(total),
        "rhythm": {
            "minutes_per_beer": round(span_minutes / counted, 1),
            "active_days": int(daily.size),
            "days_in_year": 366 if pd.Timestamp(year=year, month=1, day=1).is_leap_year else 365,
            "per_day": round(counted / daily.size),
            "gap_hours": round(gaps.max().total_seconds() / 3600),
            "gap_from": f"{_day_label(gap_start)} {gap_start:%H:%M}",
            "gap_to": f"{_day_label(ordered.loc[gap_end])} {ordered.loc[gap_end]:%H:%M}",
        },
        "months": months,
        "best_month": int(np.argmax(months)),
        "worst_month": int(np.argmin(months)),
        "month_names": MONTHS_SR,
        "calendar": calendar_values(df, year),
        "peak_day": {
            "date": _day_label(peak),
            "weekday": WEEKDAY_SR[peak.day_name()],
            "beers": int(daily.max()),
            "top": [{"user": u, "beers": int(b)} for u, b in peak_users.items()],
        },
        "hours": hourly(df),
        "slot": {
            "weekday": WEEKDAY_SR[WEEKDAY_ORDER[slot_day]],
            "hour": int(slot_hour),
            "beers": int(slots.max()),
        },
        "weekdays": week,
        "crew": {
            "new_by_month": first_seen.reindex(range(1, 13), fill_value=0).tolist(),
            "top10_share": round(totals.head(10).sum() / counted * 100),
            "median": float(totals.median()),
            "single": int((totals == 1).sum()),
            "hundred_club": int((totals >= 100).sum()),
        },
        "kings": kings,
        "crowns": {"user": crowns.most_common(1)[0][0], "count": crowns.most_common(1)[0][1]},
        "unique_kings": len(crowns),
        "top10": [
            {"user": u, "beers": int(b), "persona": personas.at[u, "persona"]}
            for u, b in totals.head(10).items()
        ],
        "records": _records(df),
        "awards": _awards(df, ctx),
        "holidays": _holiday_stats(df, year),
        "avg_day": round(counted / daily.size),
        "duos": [{"a": r.a, "b": r.b, "shared": int(r.shared)} for r in duos.itertuples()],
        "persona_counts": persona_counts(personas),
        "crew_type": crew_type,
        "forecast": _forecast(df, ctx["end"]),
        "personas": PERSONAS,
    }
    return _json_safe(payload)


# ---------- personal recap ----------


def _milestones(mine: pd.DataFrame) -> list:
    running = mine["beer_count"].cumsum().to_numpy()
    out = []
    for n in MILESTONES:
        i = np.searchsorted(running, n)
        if i >= len(running):
            break
        out.append({"n": n, "date": _day_label(mine["timestamp"].iloc[i])})
    return out


def _rival(user: str, totals: pd.Series, ranks: pd.Series) -> dict:
    pos = totals.index.get_loc(user)
    mine = totals.iloc[pos]
    above = below = None
    if pos > 0:
        name = totals.index[pos - 1]
        above = {"user": name, "rank": int(ranks[name]), "gap": int(totals.iloc[pos - 1] - mine)}
    if pos + 1 < len(totals):
        name = totals.index[pos + 1]
        below = {"user": name, "rank": int(ranks[name]), "gap": int(mine - totals.iloc[pos + 1])}
    return {"above": above, "below": below}


def _buddy(user: str, pairs: pd.DataFrame) -> Optional[dict]:
    involved = (pairs["a"] == user) | (pairs["b"] == user)
    mine = pairs[involved & (pairs["shared"] >= BUDDY_MIN_SHARED)]
    if mine.empty:
        return None
    best = mine.iloc[0]
    other = best["b"] if best["a"] == user else best["a"]
    return {"user": other, "shared": int(best["shared"])}


def _league_ranks(user: str, table: pd.DataFrame) -> list:
    out = []
    for col, (emoji, label) in LEAGUES.items():
        values = table[col]
        if values.get(user, 0) <= 0:
            continue
        ranked = values[values > 0].rank(method="min", ascending=False)
        out.append(
            {
                "emoji": emoji,
                "label": label,
                "rank": int(ranked[user]),
                "of": int(ranked.size),
                "value": int(values[user]),
            }
        )
    return sorted(out, key=lambda r: r["rank"] / r["of"])[:4]


def _badges(mine: pd.DataFrame, user: str, ctx: dict, year: int) -> list:
    traits = ctx["traits"].loc[user]
    hour = mine["timestamp"].dt.hour
    day = mine["timestamp"].dt.date
    days = pd.Series(sorted(mine["timestamp"].dt.normalize().unique()))
    longest_pause = days.diff().dt.days.max() if len(days) > 1 else 0
    clean_sessions = sessions(drop_outliers(mine))
    first_week_end = ctx["traits"]["first"].min() + pd.Timedelta(days=7)
    unlocked = {
        "first": True,
        "club100": traits["total"] >= 100,
        "club500": traits["total"] >= 500,
        "club1000": traits["total"] >= 1000,
        "founder": traits["first"] < first_week_end,
        "streak7": ctx["leagues"].at[user, "streak"] >= 7,
        "night": ((hour >= 3) & (hour < 6)).any(),
        "breakfast": ((hour >= 6) & (hour < 11)).any(),
        "crate": traits["max_entry"] >= 10,
        "sprint": (not clean_sessions.empty) and clean_sessions["beers"].max() >= 10,
        "comeback": longest_pause > 30,
        "monday": traits["monday_beers"] >= 20,
        "everymonth": mine["timestamp"].dt.month.nunique() >= 10,
        "king": any(k["user"] == user for k in ctx["kings"]),
        "carry": ctx["carried"].get(user, 0) > 0,
        "holiday": day.isin(list(holidays(year))).any(),
        "mia": (ctx["end"] - traits["last"]).days >= MIA_IDLE_DAYS,
    }
    return [
        {**info, "key": key, "unlocked": bool(unlocked[key])}
        for key, info in BADGES.items()
        if unlocked[key] or not info.get("secret")
    ]


def user_wrapped(df: pd.DataFrame, user: str, ctx: dict, year: int) -> Optional[dict]:
    mine = df[df["user_name"] == user].sort_values("timestamp")
    if mine.empty:
        return None
    totals, ranks, traits = ctx["totals"], ctx["ranks"], ctx["traits"].loc[user]
    total = int(totals[user])
    ts = mine["timestamp"]

    months = monthly(mine)
    daily = mine.groupby(ts.dt.normalize())["beer_count"].sum()
    peak = daily.idxmax()
    group_that_day = int(df.loc[df["timestamp"].dt.normalize() == peak, "beer_count"].sum())
    hours = hourly(mine)
    week = weekdays(mine)
    streak, pause = _streak_and_pause(ts.dt.normalize())
    clean_sessions = sessions(drop_outliers(mine))
    biggest = (
        clean_sessions.loc[clean_sessions["beers"].idxmax()] if not clean_sessions.empty else None
    )
    photo = mine.loc[mine["beer_count"].idxmax()]

    persona_row = ctx["personas"].loc[user]
    key = persona_row["persona"]
    same = ctx["personas"].index[(ctx["personas"]["persona"] == key)].drop(user)
    same_ranked = totals.reindex(same).sort_values(ascending=False)
    radar = {
        label: persona_row.get(f"radar_{label}")
        for label in RADAR_AXES
        if pd.notna(persona_row.get(f"radar_{label}"))
    }
    twin = ctx["twins"].loc[user] if user in ctx["twins"].index else None
    group_night = ctx["traits"]["night_beers"].sum() / totals.sum()

    payload = {
        "mode": "user",
        "year": year,
        "user": user,
        "total": total,
        "entries": int(traits["entries"]),
        "rank": int(ranks[user]),
        "of": len(totals),
        "beat_pct": round(float((totals < total).mean() * 100)),
        "share_pct": round(total / totals.sum() * 100, 2),
        "perspective": perspective(total),
        "first": _moment(ts.iloc[0]),
        "last": _moment(ts.iloc[-1]),
        "milestones": _milestones(mine),
        "months": months,
        "best_month": int(np.argmax(months)),
        "active_months": int(sum(1 for m in months if m)),
        "month_names": MONTHS_SR,
        "calendar": calendar_values(mine, year),
        "active_days": int(traits["active_days"]),
        "peak_day": {
            "date": _day_label(peak),
            "weekday": WEEKDAY_SR[peak.day_name()],
            "beers": int(daily.max()),
            "group_share": round(daily.max() / group_that_day * 100) if group_that_day else 100,
        },
        "hours": hours,
        "group_hours": hourly(df),
        "peak_hour": int(np.argmax(hours)),
        "fav_weekday": WEEKDAY_SR[WEEKDAY_ORDER[int(np.argmax(week))]],
        "weekdays": week,
        "night_pct": round(traits["night"] * 100),
        "group_night_pct": round(group_night * 100),
        "streak": streak,
        "pause": pause,
        "session": _session_info(biggest) if biggest is not None else None,
        "photo": {"beers": int(photo["beer_count"]), "date": _day_label(photo["timestamp"])},
        "rival": _rival(user, totals, ranks),
        "buddy": _buddy(user, ctx["pairs"]),
        "twin": (
            {"user": twin["twin"], "match": round(float(twin["match"]) * 100)}
            if twin is not None
            else None
        ),
        "leagues": _league_ranks(user, ctx["leagues"]),
        "badges": _badges(mine, user, ctx, year),
        "persona": {
            "key": key,
            "runner_up": persona_row["runner_up"],
            "radar": radar or None,
            "same": same_ranked.head(5).index.tolist(),
            "same_count": int(same.size),
        },
        "forecast": _forecast(mine, ctx["end"]),
        "personas": PERSONAS,
    }
    return _json_safe(payload)
