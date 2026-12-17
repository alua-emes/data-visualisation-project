"""Small helpers shared by the Streamlit sections."""

import streamlit as st

# Session-state key for the movie the reader follows in Chapter 01. Chapters
# 02 and 04 mark the same movie so that the reader can track it through the
# whole story.
FOLLOWED_MOVIE_KEY = "followed_movie"

# Title of the folded block that holds captions and caveats under each chart.
DETAILS_LABEL = "Details and caveats"


def escape_dollars(text):
    """Escape dollar signs so Streamlit's Markdown never reads two money
    amounts in the same paragraph as an inline LaTeX expression."""
    return str(text).replace("$", "\\$")


def _trim(number, decimals):
    return f"{number:.{decimals}f}".rstrip("0").rstrip(".")


def format_money(value):
    """Compact dollar amount: $2.8B, $356M, $15K, $875."""
    sign = "-" if value < 0 else ""
    amount = abs(value)

    if amount >= 1e9:
        return f"{sign}${_trim(amount / 1e9, 2)}B"
    if amount >= 1e6:
        return f"{sign}${_trim(amount / 1e6, 1)}M"
    if amount >= 1e3:
        return f"{sign}${_trim(amount / 1e3, 0)}K"
    return f"{sign}${amount:,.0f}"


def filter_by_genre(data, genre, all_label="All"):
    """Keep movies whose pipe-separated genre list contains ``genre``.

    ``all_label`` (for example "All" or "All Genres") returns the data
    unchanged.
    """
    if genre == all_label:
        return data

    has_genre = (
        data["genres"]
        .fillna("")
        .str.split("|", regex=False)
        .map(lambda values: genre in [value.strip() for value in values])
    )
    return data[has_genre]


def get_followed_movie():
    """The movie followed in Chapter 01 as {"id", "label"}, or None."""
    return st.session_state.get(FOLLOWED_MOVIE_KEY)
