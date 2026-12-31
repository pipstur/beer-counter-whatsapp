import rootutils

rootutils.setup_root(__file__, indicator="README.md", pythonpath=True)

import json
from html import escape
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from data.utils import INITIAL_BEER_COUNT
from utils import CACHE_TTL_SEC
from utils import wrapped_utils as wu
from utils.compute_utils import local_now
from utils.wrapped_content import PERSONAS

STORY_DIR = Path(__file__).resolve().parents[1] / "wrapped"
STORY_HEIGHT = 780
GROUP = "🍻 Cela ekipa"
PERSONAL = "🙋 Moj Wrapped"

_cached = st.cache_data(ttl=CACHE_TTL_SEC, show_spinner=False)


@_cached
def _context(df: pd.DataFrame) -> dict:
    return wu.wrapped_context(df)


@_cached
def _group_payload(df: pd.DataFrame, year: int, initial: int) -> dict:
    return wu.group_wrapped(df, _context(df), year, initial)


@_cached
def _user_payload(df: pd.DataFrame, user: str, year: int) -> Optional[dict]:
    return wu.user_wrapped(df, user, _context(df), year)


WRAPPED_CSS = """
<style>
.wr-hero {
  position: relative;
  overflow: hidden;
  padding: 1.3rem 1.6rem;
  margin-bottom: 1rem;
  border-radius: 18px;
  color: #1A0E00;
  background: linear-gradient(115deg, #FFB000, #FF6A00 55%, #FF2E7E);
}
.wr-hero h1 {
  margin: 0;
  padding: 0;
  font-size: 2.1rem;
  font-weight: 900;
  letter-spacing: -0.03em;
  color: #1A0E00;
}
.wr-hero p { margin: 0.25rem 0 0; font-weight: 500; opacity: 0.85; }
.wr-hero::after {
  content: "🎁🍺";
  position: absolute;
  right: 1.2rem;
  top: 50%;
  transform: translateY(-50%) rotate(-8deg);
  font-size: 4rem;
  opacity: 0.35;
}
@media (max-width: 640px) {
  .wr-hero::after { font-size: 2.6rem; top: 1.2rem; transform: rotate(-8deg); opacity: 0.3; }
  .wr-hero h1 { padding-right: 4.5rem; }
}
.persona-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 0.8rem;
}
.persona-card {
  position: relative;
  overflow: hidden;
  padding: 1rem 1.1rem 0.9rem;
  border-radius: 16px;
  color: var(--ink);
  background: linear-gradient(140deg, var(--c1), var(--c2));
}
.persona-card .p-emoji { position: absolute; right: 0.7rem; top: 0.4rem; font-size: 2.6rem; }
.persona-card .p-name { font-size: 1.2rem; font-weight: 800; padding-right: 3rem; }
.persona-card .p-tag {
  font-size: 0.85rem;
  opacity: 0.85;
  margin: 0.15rem 0 0.6rem;
  padding-right: 2.5rem;
}
.persona-card .p-count {
  display: inline-block;
  padding: 0.05rem 0.55rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.35);
  font-weight: 700;
  font-size: 0.8rem;
}
.persona-card .p-members { margin-top: 0.5rem; font-size: 0.8rem; opacity: 0.9; }
</style>
"""


def story_html(payload: dict) -> str:
    """The stories player with CSS, JS and the payload inlined into one document."""
    # "<" escaped so a name can never close the data <script> early
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    html = (STORY_DIR / "story.html").read_text(encoding="utf-8")
    css = (STORY_DIR / "story.css").read_text(encoding="utf-8")
    js = (STORY_DIR / "story.js").read_text(encoding="utf-8")
    return (
        html.replace("/*__STORY_CSS__*/", css, 1)
        .replace("/*__STORY_JS__*/", js, 1)
        .replace("__STORY_DATA__", data, 1)
    )


def _pick_user(users: list, totals: pd.Series) -> Optional[str]:
    requested = st.query_params.get("ko")
    user = st.selectbox(
        "Ko si ti?",
        users,
        index=users.index(requested) if requested in users else None,
        format_func=lambda u: f"{u} · {totals[u]} 🍺",
        placeholder="Izaberi ili ukucaj svoje ime...",
    )
    if user and requested != user:
        st.query_params["ko"] = user
    return user


def render_persona_gallery(ctx: dict) -> None:
    st.subheader("🎭 Sve pivske ličnosti")
    st.caption(
        "Svako ko je popio bar 15 piva dobija ličnost po tome po čemu najviše odskače od "
        "ostatka ekipe. Ostali su duhovi, turisti, novajlije ili misterije."
    )
    personas = ctx["personas"]
    totals = ctx["totals"]
    counts = personas["persona"].value_counts()
    cards = []
    for key in counts.index:
        info = PERSONAS[key]
        members = totals.reindex(personas.index[personas["persona"] == key]).nlargest(3)
        names = ", ".join(escape(str(u)) for u in members.index)
        cards.append(
            f'<div class="persona-card" style="--c1:{info["colors"][0]};--c2:{info["colors"][1]};'
            f'--ink:{info["ink"]}"><div class="p-emoji">{info["emoji"]}</div>'
            f'<div class="p-name">{escape(info["name"])}</div>'
            f'<div class="p-tag">{escape(info["tagline"])}</div>'
            f'<span class="p-count">{counts[key]} ljudi</span>'
            f'<div class="p-members">Predvode: {names}</div></div>'
        )
    st.markdown(f'<div class="persona-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def render_who_is_who(ctx: dict) -> None:
    st.subheader("🔎 Ko je šta")
    totals = ctx["totals"]
    personas = ctx["personas"].reindex(totals.index)
    table = pd.DataFrame(
        {
            "rank": ctx["ranks"].reindex(totals.index),
            "user_name": totals.index,
            "persona": [
                f"{PERSONAS[k]['emoji']} {PERSONAS[k]['name']}" for k in personas["persona"]
            ],
            "total": totals.to_numpy(),
        }
    )
    st.dataframe(
        table,
        hide_index=True,
        height=420,
        width="stretch",
        column_config={
            "rank": st.column_config.NumberColumn("Mesto", format="%d"),
            "user_name": "Ime",
            "persona": "Ličnost",
            "total": st.column_config.NumberColumn("Piva", format="%d"),
        },
    )


def render_wrapped_page(df: pd.DataFrame) -> None:
    st.markdown(WRAPPED_CSS, unsafe_allow_html=True)
    year = wu.wrapped_year(local_now())
    year_df = wu.year_slice(df, year)
    st.markdown(
        f'<div class="wr-hero"><h1>Pivski Wrapped {year}.</h1>'
        f"<p>Cela godina u pivu, za celu ekipu i za svakoga ponaosob.</p></div>",
        unsafe_allow_html=True,
    )
    if year_df.empty:
        st.info(f"Nema piva za {year}. godinu. Još.")
        return

    ctx = _context(year_df)
    totals = ctx["totals"]
    users = totals.index.tolist()
    personal_link = st.query_params.get("ko") in users
    mode = st.segmented_control(
        "Čiji Wrapped",
        [GROUP, PERSONAL],
        default=PERSONAL if personal_link else GROUP,
        label_visibility="collapsed",
        key="wrapped_mode",
    )
    mode = mode or GROUP

    if mode == PERSONAL:
        user = _pick_user(users, totals)
        if not user:
            st.info("Izaberi svoje ime i kreće tvoja pivska godina. 🍺")
            payload = None
        else:
            payload = _user_payload(year_df, user, year)
    else:
        if "ko" in st.query_params:
            del st.query_params["ko"]
        # the pre-bot count only belongs to the year counting started in
        initial = INITIAL_BEER_COUNT if year == df["timestamp"].min().year else 0
        payload = _group_payload(year_df, year, initial)

    if payload:
        components.html(story_html(payload), height=STORY_HEIGHT)
        st.caption(
            "Dodir desno: dalje · levo: nazad · drži: pauza · strelice na tastaturi rade. "
            "Litri, dinari i bureci su procena (pivo = 0,5 l, ~200 din, ~215 kcal)."
        )

    render_persona_gallery(ctx)
    render_who_is_who(ctx)
