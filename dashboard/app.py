import rootutils

rootutils.setup_root(__file__, indicator="README.md", pythonpath=True)

from datetime import date, timedelta
from typing import List, Tuple

import pandas as pd
import requests
import streamlit as st

from data.utils.db_utils import HEADERS_GET, SUPABASE_URL
from utils import AGG_LABELS_SR, CACHE_TTL_SEC, MAX_HOURLY_RANGE_DAYS
from utils.compute_utils import local_now
from utils.render_utils import (
    AggregationLevel,
    available_users,
    inject_styles,
    render_fun_and_patterns,
    render_header_metrics,
    render_hero,
    render_statistics_view,
    render_users_view,
)
from utils.wrapped_render import render_wrapped_page
from utils.wrapped_utils import wrapped_year

VIEWS = ["📈 Statistika", "👤 Korisnici", "🎉 Zabava"]
DATE_PRESETS = ["7 dana", "30 dana", "Ova godina", "Sve", "Prilagođeno"]


@st.cache_data(ttl=CACHE_TTL_SEC, show_spinner="Učitavam podatke...")
def load_data() -> pd.DataFrame:
    page_size = 1000
    offset = 0
    rows: list[dict] = []

    with requests.Session() as session:
        session.headers.update(HEADERS_GET)
        while True:
            response = session.get(
                SUPABASE_URL,
                params={"select": "user_name,timestamp,beer_count"},
                headers={"Range": f"{offset}-{offset + page_size - 1}"},
            )
            response.raise_for_status()

            batch = response.json()
            rows.extend(batch)
            if len(batch) < page_size:
                break
            offset += page_size

    if not rows:
        return pd.DataFrame(columns=["user_name", "timestamp", "beer_count"])

    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return df


def filter_by_users(df: pd.DataFrame, users: List[str]) -> pd.DataFrame:
    return df[df["user_name"].isin(users)] if users else df


def filter_by_date_range(df: pd.DataFrame, start_date: date, end_date: date) -> pd.DataFrame:
    dates = df["timestamp"].dt.date
    return df[(dates >= start_date) & (dates <= end_date)]


def pick_date_range(first: date, last: date) -> Tuple[date, date]:
    preset = st.sidebar.pills("Period", DATE_PRESETS, default="Sve") or "Sve"
    today = local_now().date()

    if preset == "7 dana":
        return today - timedelta(days=6), last
    if preset == "30 dana":
        return today - timedelta(days=29), last
    if preset == "Ova godina":
        return date(today.year, 1, 1), last
    if preset == "Sve":
        return first, last

    picked = st.sidebar.date_input(
        "Od – do", (first, last), min_value=first, max_value=last, format="DD.MM.YYYY"
    )
    # while the user is mid-selection only the start date is set
    return (picked[0], picked[-1]) if picked else (first, last)


def pick_aggregation(start_date: date, end_date: date) -> AggregationLevel:
    level = (
        st.sidebar.segmented_control(
            "Grupisanje",
            list(AGG_LABELS_SR),
            default="Day",
            format_func=AGG_LABELS_SR.__getitem__,
        )
        or "Day"
    )
    if level == "Hour" and (end_date - start_date).days > MAX_HOURLY_RANGE_DAYS:
        st.sidebar.caption(
            f"Po satu samo za period do {MAX_HOURLY_RANGE_DAYS} dana, prikazujem po danu."
        )
        return "Day"
    return level


def dashboard_page() -> None:
    df = load_data()
    if df.empty:
        st.title("🍺 Brojač Piva")
        st.info("Još nema podataka.")
        return

    render_hero(df)
    render_header_metrics(df)

    st.sidebar.header("Filteri")
    selected_users = st.sidebar.multiselect(
        "Korisnici",
        available_users(df),
        placeholder="Svi korisnici",
        help="Prazno znači svi korisnici.",
    )
    user_df = filter_by_users(df, selected_users)

    dates = user_df["timestamp"].dt.date
    start_date, end_date = pick_date_range(dates.min(), dates.max())
    agg_level = pick_aggregation(start_date, end_date)

    view_df = filter_by_date_range(user_df, start_date, end_date)

    view = st.segmented_control("Prikaz", VIEWS, default=VIEWS[0], label_visibility="collapsed")
    view = view or VIEWS[0]

    if view_df.empty:
        st.info("Nema podataka za izabrane filtere.")
        return

    if view == VIEWS[0]:
        render_statistics_view(view_df, agg_level)
    elif view == VIEWS[1]:
        render_users_view(view_df, agg_level)
    else:
        render_fun_and_patterns(view_df)


def wrapped_page() -> None:
    df = load_data()
    if df.empty:
        st.info("Još nema podataka.")
        return
    render_wrapped_page(df)


def main() -> None:
    st.set_page_config(page_title="Brojač Piva", page_icon="🍺", layout="wide")
    inject_styles()
    year = wrapped_year(local_now())
    page = st.navigation(
        [
            st.Page(dashboard_page, title="Dashboard", icon="📊", default=True),
            st.Page(wrapped_page, title=f"Wrapped {year}", icon="🎁", url_path="wrapped"),
        ],
        position="top",
    )
    page.run()


if __name__ == "__main__":
    main()
