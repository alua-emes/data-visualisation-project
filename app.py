from pathlib import Path
import base64

import pandas as pd
import streamlit as st

from sections.commercial import show_commercial
from sections.audience import show_audience
from sections.conclusion import show_conclusion
from sections.methodology import show_methodology
from sections.baseline import compute_baseline

st.set_page_config(
    page_title="The DNA of a Successful Movie", page_icon="🎬", layout="wide"
)


PROJECT_ROOT = Path(__file__).resolve().parent

DATA_DIR = PROJECT_ROOT / "data" / "processed"


def load_css():

    css_path = PROJECT_ROOT / "styles" / "main.css"

    css = css_path.read_text(encoding="utf-8")

    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


load_css()


def load_hero_image():

    image_path = PROJECT_ROOT / "assets" / "hero.jpeg"

    if not image_path.exists():
        return

    encoded_image = base64.b64encode(image_path.read_bytes()).decode("utf-8")

    st.markdown(
        f"""
        <style>
        .movie-hero {{
            background-image:
                linear-gradient(
                    90deg,
                    rgba(14, 14, 18, 1) 0%,
                    rgba(14, 14, 18, 0.95) 30%,
                    rgba(14, 14, 18, 0.75) 55%,
                    rgba(14, 14, 18, 0.15) 100%
                ),
                url("data:image/jpeg;base64,{encoded_image}");

            background-size: cover;
            background-position: center right;
            background-repeat: no-repeat;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


load_hero_image()

with st.sidebar:

    st.markdown("## 🎬 MOVIE DNA")

    st.caption("An interactive data story")

    st.divider()

    st.markdown("""
        ### Explore the story

        [00 — Introduction](#introduction)

        [01 — What is success?](#chapter-1)

        [02 — Does money buy success?](#chapter-2)

        [03 — Which genres do audiences love?](#chapter-3)

        [04 — Do audiences and the box office agree?](#chapter-4)

        [05 — Conclusion](#conclusion)

        [06 — Behind the Data](#methodology)
        """)

    st.divider()

    st.caption("Data Visualization Final Project")

    st.caption("Alua & Aidana")


@st.cache_data
def load_commercial_data():

    movies_combined = pd.read_csv(DATA_DIR / "movies_combined.csv")

    movies_financial = pd.read_csv(DATA_DIR / "movies_financial.csv")

    return movies_combined, movies_financial


movies_combined, movies_financial = load_commercial_data()

st.markdown('<div id="introduction"></div>', unsafe_allow_html=True)

st.markdown(
    """
<div class="movie-hero">
    <div class="hero-eyebrow">An interactive data story</div>
    <div class="hero-title">The DNA of a<br>Successful Movie</div>
    <div class="hero-subtitle">What really makes a movie successful?</div>
    <div class="hero-description">
        Is it the millions spent on production,
        the billions earned at the box office,
        or the stories that audiences remember?
        <br><br>
        Explore how different definitions of success
        can reveal different winners in the world of cinema.
    </div>
</div>
""",
    unsafe_allow_html=True,
)

baseline = compute_baseline()

col1, col2, col3 = st.columns(3)

col1.metric("Movie Records", f"{baseline['sizes']['clean']:,}")

col2.metric("Movie Genres", f"{baseline['genre_count']}")

col3.metric("Release Period", f"{baseline['years'][0]}–{baseline['years'][1]}")

st.caption("TMDB Movie Dataset · " "An interactive data story by Alua & Aidana")

st.divider()

# Chapters 1 and 2 — Commercial Success
show_commercial(movies_combined, movies_financial)

st.markdown(
    '<div class="chapter-transition">Budget and revenue tell us about commercial performance. '
    "Next, explore what audiences value, regardless of the money earned.</div>",
    unsafe_allow_html=True,
)
st.divider()

# Chapters 3 and 4 — Audience Success
show_audience()

st.divider()

# Final conclusion
st.markdown('<div id="conclusion"></div>', unsafe_allow_html=True)

show_conclusion()

st.divider()

st.markdown('<div id="methodology"></div>', unsafe_allow_html=True)

show_methodology()
