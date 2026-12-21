import rootutils

rootutils.setup_root(__file__, indicator="README.md", pythonpath=True)

from html import escape
from typing import List, Literal, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from data.utils import INITIAL_BEER_COUNT
from utils import ACHIEVEMENT_INFO, CACHE_TTL_SEC, CARRY_THRESHOLD_PCT, WEEKDAY_SR
from utils import compute_utils as cu

AggregationLevel = Literal["Hour", "Day", "Week"]

ACCENT = "#F2A81D"
MUTED = "#9AA4B2"
FEATURE_LABELS = {
    "night_ratio": "Udeo noćnih piva",
    "weekend_ratio": "Udeo vikend piva",
    "avg_per_session": "Prosek po sesiji",
    "active_days": "Aktivnih dana",
    "avg_per_day": "Prosek po aktivnom danu",
    "total": "Ukupno piva",
}
PLOTLY_CONFIG = {"displayModeBar": False}
KPI_HEIGHT = 212

# Every widget click reruns the script, so derived data is cached per filtered frame
_cached = st.cache_data(ttl=CACHE_TTL_SEC, show_spinner=False)
compute_achievements = _cached(cu.compute_achievements)
compute_user_features = _cached(cu.compute_user_features)
aggregate_beers = _cached(cu.aggregate_beers)
cumulative_global = _cached(cu.cumulative_global)
cumulative_per_user = _cached(cu.cumulative_per_user)
leaderboard = _cached(cu.leaderboard)
beers_by_hour = _cached(cu.beers_by_hour)
hour_weekday_matrix = _cached(cu.hour_weekday_matrix)
rank_race_frames = _cached(cu.rank_race_frames)
carry_of_week = _cached(cu.carry_of_week)
headline_stats = _cached(cu.headline_stats)


PAGE_CSS = """
<style>
:root {
  --beer: #F2A81D;
  --beer-deep: #D98E04;
  --card-bg: rgba(128, 128, 128, 0.06);
  --card-border: rgba(128, 128, 128, 0.18);
}
[data-testid="stMainBlockContainer"], .block-container {
  padding-top: 2.2rem;
  max-width: 1400px;
}
footer, [data-testid="stDecoration"] { display: none; }

.hero {
  position: relative;
  overflow: hidden;
  padding: 1.4rem 1.6rem;
  margin-bottom: 1.2rem;
  border-radius: 18px;
  background: linear-gradient(120deg, rgba(242, 168, 29, 0.22), rgba(242, 168, 29, 0.04) 70%);
  border: 1px solid rgba(242, 168, 29, 0.35);
}
.hero::after {
  content: "🍺";
  position: absolute;
  right: 1.2rem;
  top: 50%;
  transform: translateY(-50%) rotate(12deg);
  font-size: 5.5rem;
  opacity: 0.18;
}
.hero h1 {
  margin: 0;
  padding: 0;
  font-size: 2.2rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.hero p { margin: 0.3rem 0 0; opacity: 0.75; font-size: 0.95rem; }

[data-testid="stMetric"] {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-top: 3px solid var(--beer);
  border-radius: 14px;
  padding: 0.9rem 1.1rem;
  height: 100%;
}
[data-testid="stMetricValue"] { font-weight: 700; }
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 14px;
  padding: 0.6rem 0.4rem 0.2rem;
}
.ach-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 0.9rem;
}
.ach-card {
  position: relative;
  overflow: hidden;
  padding: 1rem 1.1rem;
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 14px;
  transition: transform 120ms ease, border-color 120ms ease;
}
.ach-card:hover { transform: translateY(-2px); border-color: var(--beer); }
.ach-card .ach-emoji {
  position: absolute;
  right: 0.8rem;
  top: 0.6rem;
  font-size: 2.4rem;
  opacity: 0.9;
}
.ach-card .ach-title { font-size: 0.85rem; opacity: 0.7; }
.ach-card .ach-user {
  font-size: 1.5rem;
  font-weight: 700;
  margin: 0.15rem 0 0.35rem;
  padding-right: 3rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.ach-card .ach-value {
  display: inline-block;
  padding: 0.1rem 0.55rem;
  border-radius: 999px;
  background: rgba(242, 168, 29, 0.18);
  color: var(--beer-deep);
  font-weight: 600;
  font-size: 0.85rem;
}
.ach-card .ach-desc { margin-top: 0.6rem; font-size: 0.82rem; opacity: 0.65; }

h3 {
  font-weight: 700 !important;
  letter-spacing: -0.01em;
  padding-top: 1.4rem !important;
}
[data-testid="stSidebar"] h2 {
  border-left: 4px solid var(--beer);
  padding-left: 0.6rem;
}
</style>
"""


def inject_styles() -> None:
    st.markdown(PAGE_CSS, unsafe_allow_html=True)


def render_hero(df: pd.DataFrame) -> None:
    first = df["timestamp"].min().strftime("%d.%m.%Y.")
    users = df["user_name"].nunique()
    st.markdown(
        f"""<div class="hero"><h1>Brojač Piva</h1>
        <p>{users} pivopija · brojimo od {first}</p></div>""",
        unsafe_allow_html=True,
    )


def _show(fig, height: Optional[int] = None, key: Optional[str] = None) -> None:
    fig.update_layout(
        margin=dict(l=10, r=10, t=40, b=10),
        hovermode="closest",
        legend_title_text="",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        **({"height": height} if height else {}),
    )
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG, key=key)


def _ago(ts: pd.Timestamp, now: pd.Timestamp) -> str:
    minutes = int((now - ts).total_seconds() // 60)
    if minutes < 60:
        return f"pre {max(minutes, 0)} min"
    if minutes < 24 * 60:
        return f"pre {minutes // 60} h"
    return f"pre {minutes // (24 * 60)} d"


def render_header_metrics(df: pd.DataFrame) -> None:
    now = cu.local_now()
    stats = headline_stats(df, now.floor("min"))
    cols = st.columns(4)

    total = f"{stats['total'] + INITIAL_BEER_COUNT:,}".replace(",", ".")
    cols[0].metric("Ukupno popijeno 🍺", total, height=KPI_HEIGHT)
    cols[1].metric(
        "Ove sedmice",
        stats["this_week"],
        delta=stats["this_week"] - stats["last_week_same_point"],
        help="Razlika u odnosu na isti deo prošle sedmice. Grafik: poslednjih 12 sedmica.",
        chart_data=stats["weekly_totals"],
        chart_type="bar",
        height=KPI_HEIGHT,
    )
    top = stats["top_this_week"]
    cols[2].metric(
        "Lider sedmice",
        top["user"] if top else "—",
        delta=f"{top['value']} piva" if top else None,
        delta_color="off",
        delta_arrow="off",
        height=KPI_HEIGHT,
    )
    if stats["last_entry"]:
        user, ts = stats["last_entry"]
        cols[3].metric(
            "Poslednje pivo",
            _ago(ts, now),
            delta=user,
            delta_color="off",
            delta_arrow="off",
            height=KPI_HEIGHT,
        )


def render_timeline(df: pd.DataFrame, level: AggregationLevel) -> None:
    """Beers per period and the running total, stacked on one shared time axis."""
    df_agg = cumulative_global(df, level)
    date_fmt = "%d.%m.%Y %H:%M" if level == "Hour" else "%d.%m.%Y"
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        row_heights=[0.55, 0.45],
        subplot_titles=("Piva po periodu", "Ukupno (kumulativno)"),
    )
    fig.add_trace(
        go.Scatter(
            x=df_agg["timestamp"],
            y=df_agg["beer_count"],
            mode="lines" if level == "Hour" else "lines+markers",
            line=dict(color=ACCENT, width=2),
            marker=dict(size=4),
            hovertemplate=f"%{{x|{date_fmt}}}<br><b>%{{y}}</b> piva<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df_agg["timestamp"],
            y=df_agg["cumulative"] + INITIAL_BEER_COUNT,
            mode="lines",
            fill="tozeroy",
            line=dict(color=ACCENT, width=2),
            fillcolor="rgba(242, 168, 29, 0.18)",
            hovertemplate=f"%{{x|{date_fmt}}}<br><b>%{{y:,}}</b> ukupno<extra></extra>",
        ),
        row=2,
        col=1,
    )
    fig.update_layout(showlegend=False, separators=",.")
    fig.update_annotations(font_size=13, x=0, xanchor="left")
    st.subheader("📊 Piva kroz vreme")
    _show(fig, height=600)


def render_beers_by_hour(df: pd.DataFrame) -> None:
    df_hour = beers_by_hour(df)
    df_hour["label"] = df_hour["hour"].astype(str).str.zfill(2) + "h"
    fig = px.bar(
        df_hour,
        x="label",
        y="beer_count",
        labels={"label": "Sat", "beer_count": "Piva"},
        color_discrete_sequence=[ACCENT],
    )
    st.subheader("🕒 Kada pijemo?")
    _show(fig, height=320)


def render_hour_weekday_heatmap(df: pd.DataFrame) -> None:
    matrix = hour_weekday_matrix(df)
    fig = px.imshow(
        matrix.to_numpy(),
        x=[f"{h:02d}–{h + 4:02d}h" for h in matrix.columns],
        y=[WEEKDAY_SR[d] for d in matrix.index],
        labels=dict(x="Doba dana", y="Dan", color="Piva"),
        aspect="auto",
        text_auto=True,
        color_continuous_scale="YlOrBr",
    )
    fig.update_xaxes(side="top")
    st.subheader("🗓️ Dan u nedelji × doba dana")
    _show(fig, height=360)


def render_leaderboard(df: pd.DataFrame, top_n: int = 15) -> None:
    board = leaderboard(df, top_n)
    board["group"] = ["Top 3" if i < 3 else "Ostali" for i in range(len(board))]
    fig = px.bar(
        board,
        x="beer_count",
        y="user_name",
        orientation="h",
        text="beer_count",
        color="group",
        color_discrete_map={"Top 3": ACCENT, "Ostali": MUTED},
        labels={"beer_count": "Piva", "user_name": ""},
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False)
    st.subheader(f"🏆 Rang lista (Top {len(board)})")
    _show(fig, height=max(250, 32 * len(board)))


def render_cumulative_per_user(df: pd.DataFrame, level: AggregationLevel) -> None:
    fig = px.line(
        cumulative_per_user(df, level),
        x="timestamp",
        y="cumulative",
        color="user_name",
        labels={"timestamp": "Vreme", "cumulative": "Ukupno piva", "user_name": "Korisnik"},
    )
    st.subheader("📈 Kumulativno po korisniku (Top 15)")
    _show(fig, height=500)


@st.fragment
def render_rank_over_time(df: pd.DataFrame) -> None:
    st.subheader("🏁 Trka za prvo mesto")
    if not st.toggle("Prikaži animaciju (Top 10, poslednjih 26 sedmica)", key="show_race"):
        return

    frames = rank_race_frames(df)
    fig = px.bar(
        frames,
        x="cumulative",
        y="rank",
        color="user_name",
        text="user_name",
        animation_frame="week",
        orientation="h",
        range_y=[10.5, 0.5],
        range_x=[0, frames["cumulative"].max() * 1.05],
        labels={"cumulative": "Ukupno piva", "rank": "Mesto", "week": "Sedmica"},
    )
    fig.update_traces(textposition="inside")
    fig.update_layout(yaxis=dict(tickmode="linear", dtick=1), showlegend=False)
    _show(fig, height=520)


@st.fragment
def render_user_timelines(df: pd.DataFrame, level: AggregationLevel) -> None:
    st.subheader("📅 Pojedinačni korisnici")
    by_total = df.groupby("user_name")["beer_count"].sum().sort_values(ascending=False).index
    selected = st.multiselect(
        "Izaberi korisnike za poređenje",
        options=list(by_total),
        default=list(by_total[:3]),
        placeholder="Pretraži korisnike...",
        key="timeline_users",
    )
    if not selected:
        st.info("Izaberi bar jednog korisnika.")
        return

    df_agg = aggregate_beers(df[df["user_name"].isin(selected)], level, by_user=True)
    fig = px.line(
        df_agg,
        x="timestamp",
        y="beer_count",
        color="user_name",
        markers=level != "Hour",
        labels={"timestamp": "Vreme", "beer_count": "Piva", "user_name": "Korisnik"},
    )
    _show(fig)


def render_achievements(df: pd.DataFrame) -> None:
    st.subheader("🏆 Dostignuća")
    cards = []
    for title, result in compute_achievements(df).items():
        info = ACHIEVEMENT_INFO[title]
        name, emoji = title.rsplit(" ", 1)
        user = escape(str(result["user"])) if result else "—"
        value = f"{result['value']} {info.get('unit', 'piva')}" if result else "nema podataka"
        cards.append(
            f'<div class="ach-card"><div class="ach-emoji">{emoji}</div>'
            f'<div class="ach-title">{escape(name)}</div>'
            f'<div class="ach-user" title="{user}">{user}</div>'
            f'<span class="ach-value">{escape(value)}</span>'
            f'<div class="ach-desc">{escape(info["description"])}</div></div>'
        )
    st.markdown(f'<div class="ach-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def _user_features(df: pd.DataFrame) -> pd.DataFrame:
    features = compute_user_features(df)
    totals = df.groupby("user_name")["beer_count"].sum()
    return features.assign(total=features["user_name"].map(totals))


def _feature_scatter(features: pd.DataFrame, x: str, y: str, key: str) -> None:
    # one trace for all users; per-user colors made hundreds of traces
    fig = px.scatter(
        features,
        x=x,
        y=y,
        color="total",
        size="total",
        size_max=28,
        hover_name="user_name",
        color_continuous_scale="YlOrBr",
        labels=FEATURE_LABELS,
    )
    _show(fig, height=480, key=key)


@st.fragment
def render_who_drinks_like_whom(df: pd.DataFrame) -> None:
    st.subheader("🧬 Ko pije kao ko")
    st.caption("Izaberi dve osobine. Korisnici sličnih navika biće blizu jedni drugih.")
    features = _user_features(df)
    numeric = [c for c in FEATURE_LABELS if c != "total"]
    col_x, col_y = st.columns(2)
    x = col_x.selectbox("X osa", numeric, index=0, format_func=FEATURE_LABELS.__getitem__)
    y = col_y.selectbox("Y osa", numeric, index=1, format_func=FEATURE_LABELS.__getitem__)
    _feature_scatter(features, x, y, key="similarity")


def render_regular_vs_chaos(df: pd.DataFrame) -> None:
    st.subheader("📊 Redovnost vs haos")
    st.caption(
        "X: broj aktivnih dana. Y: prosek piva po aktivnom danu. "
        "Redovni su desno, haotični gore levo."
    )
    _feature_scatter(_user_features(df), "active_days", "avg_per_day", key="regularity")


def render_carry_of_week(df: pd.DataFrame) -> None:
    st.subheader("⚖️ Carry sedmice")
    st.caption(
        f"Korisnik koji je popio najveći deo piva u sedmici, ako je to više od "
        f"{CARRY_THRESHOLD_PCT}% ukupnog broja."
    )
    carry = carry_of_week(df).assign(
        user_name=lambda d: d["user_name"].fillna("Nema carry-ja"),
    )
    st.dataframe(
        carry,
        hide_index=True,
        height=380,
        width="stretch",
        column_order=["week", "user_name", "beer_count", "pct"],
        column_config={
            "week": "Sedmica",
            "user_name": "Korisnik",
            "beer_count": st.column_config.NumberColumn("Piva", format="%d"),
            "pct": st.column_config.ProgressColumn(
                "Udeo", format="%.1f%%", min_value=0, max_value=100
            ),
        },
    )


def render_statistics_view(df: pd.DataFrame, agg_level: AggregationLevel) -> None:
    render_timeline(df, agg_level)
    col_hour, col_heat = st.columns([2, 3])
    with col_hour:
        render_beers_by_hour(df)
    with col_heat:
        render_hour_weekday_heatmap(df)


def render_users_view(df: pd.DataFrame, agg_level: AggregationLevel) -> None:
    col_board, col_cum = st.columns([2, 3])
    with col_board:
        render_leaderboard(df)
    with col_cum:
        render_cumulative_per_user(df, agg_level)
    render_user_timelines(df, agg_level)
    render_rank_over_time(df)


def render_fun_and_patterns(df: pd.DataFrame) -> None:
    render_achievements(df)
    col_sim, col_reg = st.columns(2)
    with col_sim:
        render_who_drinks_like_whom(df)
    with col_reg:
        render_regular_vs_chaos(df)
    render_carry_of_week(df)


def available_users(df: pd.DataFrame) -> List[str]:
    return sorted(df["user_name"].unique().tolist())
