"""Chapters 01 and 02 — commercial success.

Chapter 01 ("What is success?") lets readers compare two movies (Success
Showdown), then follow ten movies across four definitions of success using a
bump chart. Chapter 02 ("Does money buy success?") shows the budget vs.
outcome scatter plot.
"""

import base64
from pathlib import Path
import html
import math
import random

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from sections.common import (
    DETAILS_LABEL,
    FOLLOWED_MOVIE_KEY,
    escape_dollars,
    filter_by_genre,
    format_money,
    get_followed_movie,
)

COMMERCIAL_COLOR = "#E50914"
GOLD_COLOR = "#F5C518"
MUTED_COLOR = "#8A8A96"
BACKGROUND_COLOR = "#0E0E12"
TEXT_COLOR = "#F5F5F5"
GRID_COLOR = "#303039"

RANKING_METRICS = {
    "Box Office Revenue": "revenue",
    "Revenue-to-Budget Ratio": "revenue_budget_ratio",
    "Gross Surplus": "gross_surplus",
    "Audience Rating": "vote_average",
}

SHORT_METRIC_LABELS = {
    "Box Office Revenue": "Box office revenue",
    "Revenue-to-Budget Ratio": "Revenue ÷ budget",
    "Gross Surplus": "Gross surplus",
    "Audience Rating": "Audience rating",
}

METRIC_EXPLANATIONS = {
    "Box Office Revenue": "Measures commercial scale: how much money the movie generated at the box office.",
    "Revenue-to-Budget Ratio": "Measures financial efficiency: how much box office revenue was generated per dollar of production budget.",
    "Gross Surplus": "Measures the difference between reported box office revenue and production budget.",
    "Audience Rating": "Measures audience appreciation using the average user rating.",
}

AXIS_LABELS = {
    "Box Office Revenue": "Box Office Revenue ($)",
    "Revenue-to-Budget Ratio": "Revenue-to-Budget Ratio (×)",
    "Gross Surplus": "Gross Surplus ($)",
    "Audience Rating": "Audience Rating (0–10)",
}

# Hover labels for the budget scatter plot (Chapter 02).
SCATTER_HOVER_LABELS = {
    "budget": "Production budget ($)",
    "revenue": "Box office revenue ($)",
    "revenue_budget_ratio": "Revenue ÷ budget (×)",
    "gross_surplus": "Gross surplus ($)",
    "genres": "Genres",
}

# Median trend line on the scatter plot: budget groups of roughly equal size.
TREND_MAX_GROUPS = 12
TREND_MIN_MOVIES_PER_GROUP = 25

# Success Showdown: the "well-known" comparison film needs many votes and a
# budget large enough that a very small reported budget cannot produce a
# distorted headline ratio. These criteria apply to the featured pair only; the
# bump chart uses every movie in the combined sample that matches its filters.
SHOWDOWN_MIN_VOTES = 10_000
SHOWDOWN_MIN_BUDGET = 1_000_000


# ----------------------------------------------------------------------
# Data logic
# ----------------------------------------------------------------------


def rank_column(column):
    """Name of the column holding a movie's rank for a metric column."""
    return f"rank_{column}"


def filter_movies(data, genre="All", year_range=None, min_votes=100):
    """Apply the Chapter 01 filters and drop rows missing a metric."""
    filtered = filter_by_genre(data, genre).copy()

    if year_range is not None:
        filtered = filtered[
            filtered["release_year"].between(
                year_range[0],
                year_range[1],
            )
        ]

    filtered = filtered[filtered["vote_count"] >= min_votes]

    return filtered.dropna(subset=list(RANKING_METRICS.values()))


def get_top_movies(
    data,
    metric_name,
    genre="All",
    year_range=None,
    min_votes=100,
    top_n=10,
):
    """Return the top movies for a metric, ranked 1..top_n.

    Besides the movie details, the result includes one rank column per metric
    (rank_<metric column>). Ranks are computed across the whole filtered
    dataset, and tied values share the best rank. Ties in the ordering are
    broken by vote count, then title, so results are deterministic.
    """
    filtered = filter_movies(data, genre, year_range, min_votes)

    column = RANKING_METRICS[metric_name]

    for metric_column in RANKING_METRICS.values():
        filtered[rank_column(metric_column)] = (
            filtered[metric_column].rank(method="min", ascending=False).astype(int)
        )

    result = (
        filtered[
            [
                "movie_id",
                "title",
                "genres",
                "release_year",
                "budget",
                "revenue",
                "revenue_budget_ratio",
                "gross_surplus",
                "vote_average",
                "vote_count",
            ]
            + [rank_column(c) for c in RANKING_METRICS.values()]
        ]
        .sort_values(
            [column, "vote_count", "title"],
            ascending=[False, False, True],
            kind="mergesort",
        )
        .head(top_n)
        .reset_index(drop=True)
    )

    result.index = result.index + 1

    return result


def select_showdown_pair(data):
    """Pick the two films for The Success Showdown from the data.

    Rule: the highest-grossing film in the sample, versus the film with the
    highest revenue-to-budget ratio among well-known films (>= 10,000 votes,
    budget >= $1M) that grossed less but were more efficient. Returns
    (blockbuster, efficient) rows, or None if no valid pair exists.
    """
    valid = data[
        (data["budget"] >= SHOWDOWN_MIN_BUDGET)
        & (data["revenue"] > 0)
        & data["revenue_budget_ratio"].notna()
    ]
    valid = valid[valid["revenue_budget_ratio"].map(math.isfinite)]

    if valid.empty:
        return None

    blockbuster = valid.loc[valid["revenue"].idxmax()]

    candidates = valid[
        (valid["vote_count"] >= SHOWDOWN_MIN_VOTES)
        & (valid["revenue"] < blockbuster["revenue"])
        & (valid["revenue_budget_ratio"] > blockbuster["revenue_budget_ratio"])
    ]

    if candidates.empty:
        return None

    efficient = candidates.loc[candidates["revenue_budget_ratio"].idxmax()]

    return blockbuster, efficient


def binned_median_trend(data, y_column):
    """Median budget and median outcome per budget group.

    Movies are split into groups of roughly equal size by budget (quantiles),
    so every point of the trend line summarises a similar number of movies.
    Returns None when there are too few movies for at least three groups.
    """
    valid = data[["budget", y_column]].dropna()
    n_groups = min(TREND_MAX_GROUPS, len(valid) // TREND_MIN_MOVIES_PER_GROUP)
    if n_groups < 3:
        return None

    groups = pd.qcut(
        valid["budget"].rank(method="first"), n_groups, labels=False
    ).rename("budget_group")
    trend = valid.groupby(groups).agg(
        budget=("budget", "median"),
        outcome=(y_column, "median"),
        count=("budget", "size"),
    )
    return trend.rename(columns={"outcome": y_column}).reset_index(drop=True)


def budget_rank_correlation(data, column):
    """Spearman rank correlation between budget and ``column`` (NaN when it
    cannot be computed)."""
    valid = data[["budget", column]].dropna()
    if len(valid) < 3 or valid.nunique().min() <= 1:
        return float("nan")
    return valid["budget"].rank().corr(valid[column].rank())


# ----------------------------------------------------------------------
# Formatting helpers
# ----------------------------------------------------------------------


def format_metric_value(column, value):
    if column in ("revenue", "gross_surplus", "budget"):
        return format_money(value)
    if column == "revenue_budget_ratio":
        return f"{value:.1f}×"
    return f"{value:.2f}/10"


def movie_label(row):
    return f"{row['title']} ({int(row['release_year'])})"


def shorten(text, limit=30):
    return text if len(text) <= limit else text[: limit - 1] + "…"


# ----------------------------------------------------------------------
# Figures
# ----------------------------------------------------------------------


def apply_dark_layout(fig, **kwargs):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font_color=TEXT_COLOR,
        **kwargs,
    )


def build_comparison_figure(selection, selected_metric, highlight_title):
    """Rank chart following a fixed set of movies across all four metrics.

    Ranks on the chart are positions within the selected movies only; the
    hover text also gives each movie's rank in the whole filtered dataset.
    """
    ordered = [selected_metric] + [
        name for name in RANKING_METRICS if name != selected_metric
    ]
    count = len(selection)

    # Rank within the selection (ties share the best rank).
    local_ranks = {
        name: selection[RANKING_METRICS[name]]
        .rank(method="min", ascending=False)
        .astype(int)
        .tolist()
        for name in ordered
    }

    fig = go.Figure()
    highlight_index = None

    for i, (_, row) in enumerate(selection.iterrows()):
        label = movie_label(row)
        if label == highlight_title:
            highlight_index = i
            continue
        fig.add_trace(_comparison_trace(row, label, i, ordered, local_ranks, False))

    if highlight_index is not None:
        row = selection.iloc[highlight_index]
        fig.add_trace(
            _comparison_trace(
                row,
                movie_label(row),
                highlight_index,
                ordered,
                local_ranks,
                True,
            )
        )

    last = len(ordered) - 1

    apply_dark_layout(
        fig,
        title=f"The same {count} movies under four definitions of success",
        showlegend=False,
        height=400,
        margin=dict(l=48, r=36, t=88, b=24),
        xaxis=dict(
            tickmode="array",
            tickvals=list(range(len(ordered))),
            ticktext=[SHORT_METRIC_LABELS[n] for n in ordered],
            side="top",
            range=[-0.35, last + 0.35],
            showgrid=False,
            zeroline=False,
            tickfont=dict(color=TEXT_COLOR, size=13),
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(1, count + 1)),
            range=[count + 0.5, 0.25],
            gridcolor=GRID_COLOR,
            zeroline=False,
            tickprefix="#",
            tickfont=dict(color=TEXT_COLOR),
        ),
    )

    return fig


def _comparison_trace(row, label, index, ordered, local_ranks, highlighted):
    customdata = []
    for name in ordered:
        column = RANKING_METRICS[name]
        customdata.append(
            [
                SHORT_METRIC_LABELS[name],
                format_metric_value(column, row[column]),
                int(row[rank_column(column)]),
            ]
        )

    ranks = [local_ranks[name][index] for name in ordered]

    return go.Scatter(
        x=list(range(len(ordered))),
        y=ranks,
        mode="lines+markers+text" if highlighted else "lines+markers",
        text=[f"#{r}" for r in ranks] if highlighted else None,
        textposition="top center",
        textfont=dict(color=GOLD_COLOR),
        line=dict(
            color=GOLD_COLOR if highlighted else MUTED_COLOR,
            width=4 if highlighted else 1.5,
        ),
        marker=dict(
            size=12 if highlighted else 8,
            color=GOLD_COLOR if highlighted else MUTED_COLOR,
        ),
        opacity=1 if highlighted else 0.28,
        customdata=customdata,
        hovertemplate=(
            f"<b>{html.escape(label, quote=False)}</b><br>"
            "%{customdata[0]}: %{customdata[1]}<br>"
            "Rank among these movies: #%{y}<br>"
            "Rank in filtered dataset: #%{customdata[2]:,}"
            "<extra></extra>"
        ),
    )


# ----------------------------------------------------------------------
# Chapter 01 interface
# ----------------------------------------------------------------------


def showdown_winner(first, second, metric_name):
    """Return the leading movie row for a metric, or None for a tie or
    when the metric is missing for either movie."""
    column = RANKING_METRICS[metric_name]
    value_first, value_second = first[column], second[column]

    if pd.isna(value_first) or pd.isna(value_second):
        return None
    if value_first == value_second:
        return None

    return first if value_first > value_second else second


def build_showdown_summary(first, second):
    """Tally which movie leads under each of the four definitions of success.

    The wording follows the actual result: it only says that the winner
    changes when both movies lead under at least one definition.
    """
    leads = {first["title"]: [], second["title"]: []}
    undecided = []

    for metric_name in RANKING_METRICS:
        label = SHORT_METRIC_LABELS[metric_name].lower()
        winner = showdown_winner(first, second, metric_name)
        if winner is None:
            undecided.append(label)
        else:
            leads[winner["title"]].append(label)

    ordered = sorted(leads.items(), key=lambda item: -len(item[1]))
    (top_title, top_labels), (other_title, other_labels) = ordered
    total = len(RANKING_METRICS)

    if not top_labels:
        return "Neither movie leads under any of the four definitions."

    if not other_labels:
        if len(top_labels) == total:
            return (
                f"**{top_title}** leads under all four definitions, so in this "
                "pair the winner does not change."
            )
        return (
            f"**{top_title}** leads under every definition that can be "
            f"compared ({', '.join(top_labels)}), so in this pair the winner "
            "does not change."
        )

    text = (
        f"Across the four definitions, **{top_title}** leads on "
        f"{len(top_labels)} ({', '.join(top_labels)}) and **{other_title}** "
        f"leads on {len(other_labels)} ({', '.join(other_labels)})"
    )
    if undecided:
        text += f"; {', '.join(undecided)} is tied or unavailable"
    return text + ". Changing the definition of success changes the winner."


def ranking_agreement(data):
    """Spearman rank correlation of revenue with the other three metrics.

    Returns (correlations, n) where correlations maps each other metric to
    its Spearman rho with box office revenue.
    """
    columns = list(RANKING_METRICS.values())
    complete = data[columns].dropna()
    corr = complete.corr(method="spearman")
    return {
        column: float(corr.loc["revenue", column])
        for column in columns
        if column != "revenue"
    }, len(complete)


def build_showdown_explanation(first, second, metric_name, choice):
    """Short explanation of who wins under the selected metric."""
    column = RANKING_METRICS[metric_name]
    value_first, value_second = first[column], second[column]

    if pd.isna(value_first) or pd.isna(value_second):
        return ["This metric is not available for one of the two movies."]

    winner = showdown_winner(first, second, metric_name)

    if winner is None:
        return [
            f"Both movies have the same {SHORT_METRIC_LABELS[metric_name].lower()} "
            "value, so neither leads."
        ]

    loser = second if winner is first else first
    won, lost = winner[column], loser[column]
    name = winner["title"]

    if metric_name == "Box Office Revenue":
        text = (
            f"{name} earned {won / lost:.1f}× more at the box office "
            f"({format_money(won)} against {format_money(lost)})."
        )
    elif metric_name == "Revenue-to-Budget Ratio":
        budget_gap = max(winner["budget"], loser["budget"]) / min(
            winner["budget"], loser["budget"]
        )
        size = "smaller" if winner["budget"] < loser["budget"] else "larger"
        text = (
            f"{name} returned {won:.1f}× its reported production budget "
            f"in box office revenue, against {lost:.1f}× for "
            f"{loser['title']}. Its budget was {budget_gap:.1f}× {size}. "
            "This compares reported revenue with reported budget; it is "
            "not profit."
        )
    elif metric_name == "Gross Surplus":
        text = (
            f"{name} has the larger gap between reported revenue and "
            f"reported budget: {format_money(won)} against "
            f"{format_money(lost)}. This is not actual profit, because "
            "marketing, distribution and the studio's share of revenue "
            "are not included."
        )
    else:
        text = (
            f"{name} has the higher average user rating, {won:.2f}/10 "
            f"against {lost:.2f}/10 ({int(winner['vote_count']):,} and "
            f"{int(loser['vote_count']):,} votes). Ratings say nothing "
            "about financial performance."
        )

    if choice is None:
        return [text]

    if choice == movie_label(winner):
        verdict = "Your pick leads on this metric."
    else:
        verdict = "Your pick is behind on this metric."

    return [text, verdict]


def build_showdown_figure(first, second, metric_name):
    """Static two-bar comparison of the two movies for one metric."""
    column = RANKING_METRICS[metric_name]
    movies = [first, second]
    values = [m[column] for m in movies]
    winner = showdown_winner(first, second, metric_name)

    colors = [
        GOLD_COLOR if winner is not None and m is winner else MUTED_COLOR
        for m in movies
    ]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=[shorten(movie_label(m), 40) for m in movies],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[format_metric_value(column, v) for v in values],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color=TEXT_COLOR),
            hoverinfo="skip",
        )
    )

    if metric_name == "Audience Rating":
        x_range = [0, 10]
    else:
        x_range = [min(0, min(values) * 1.1), max(values) * 1.25]

    apply_dark_layout(
        fig,
        xaxis_title=AXIS_LABELS[metric_name],
        yaxis=dict(autorange="reversed", tickfont=dict(color=TEXT_COLOR)),
        xaxis=dict(gridcolor=GRID_COLOR, range=x_range),
        height=210,
        margin=dict(l=20, r=30, t=10, b=50),
    )

    return fig


POSTER_DIR = Path(__file__).resolve().parents[1] / "assets" / "posters"
POSTER_SOURCES = {
    299534: "https://www.impawards.com/2019/avengers_endgame_ver19.html",
    419430: "https://www.impawards.com/2017/get_out_ver2.html",
}


def showdown_poster(movie):
    """Use a local poster when present; otherwise a compact title tile."""
    movie_id = int(movie["movie_id"])
    aliases = {299534: "avengers.jpeg", 419430: "getout.jpeg"}
    candidates = [
        POSTER_DIR / f"{movie_id}.jpg",
        POSTER_DIR / f"{movie_id}.jpeg",
        POSTER_DIR / aliases.get(movie_id, "missing.jpg"),
    ]
    path = next(
        (candidate for candidate in candidates if candidate.is_file()), candidates[0]
    )
    title = html.escape(movie_label(movie), quote=True)
    if path.is_file():
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f'<img class="showdown-poster" src="data:image/jpeg;base64,{encoded}" alt="Poster for {title}">'
    source = POSTER_SOURCES.get(movie_id)
    link = (
        f'<a href="{source}" target="_blank" rel="noopener noreferrer">View poster</a>'
        if source
        else ""
    )
    return f'<div class="showdown-poster poster-fallback"><span>FILM</span><strong>{title}</strong>{link}</div>'


NO_FOLLOWED_MOVIE = "None (no movie followed)"
FOLLOW_SELECTBOX_KEY = "commercial_follow_movie"


def follow_movie(label, movie_id):
    """Remember the reader's movie; Chapters 02 and 04 mark it with a star."""
    st.session_state[FOLLOWED_MOVIE_KEY] = {"id": movie_id, "label": label}


def pick_showdown_movie(label, movie_id):
    """Showdown button: record the pick and follow that movie."""
    st.session_state["showdown_choice"] = label
    follow_movie(label, movie_id)


def change_followed_movie(ids_by_label):
    """ "Follow one movie" selectbox: follow the chosen movie, or nothing."""
    label = st.session_state[FOLLOW_SELECTBOX_KEY]
    if label == NO_FOLLOWED_MOVIE:
        st.session_state.pop(FOLLOWED_MOVIE_KEY, None)
    else:
        follow_movie(label, ids_by_label[label])


def show_showdown(movies_combined):
    """The Success Showdown: pick a movie, then compare under each metric."""
    pair = select_showdown_pair(movies_combined)

    if pair is None:
        return

    blockbuster, efficient = pair

    # Randomise the order once per session so the more efficient movie is
    # not always in the same position.
    if "showdown_swap" not in st.session_state:
        st.session_state["showdown_swap"] = random.random() < 0.5

    first, second = (
        (efficient, blockbuster)
        if st.session_state["showdown_swap"]
        else (blockbuster, efficient)
    )

    st.markdown(
        '<div class="chapter-sublabel">The Success Showdown</div>',
        unsafe_allow_html=True,
    )

    st.markdown("**Which movie deserves the crown?**")
    choice = st.session_state.get("showdown_choice")
    _, left, right, _ = st.columns([1, 2, 2, 1])
    for column, movie in zip((left, right), (first, second)):
        with column:
            label = movie_label(movie)
            selected = choice == label
            card_class = "showdown-card is-selected" if selected else "showdown-card"
            st.markdown(
                f'<div class="{card_class}">'
                f'{showdown_poster(movie)}<div class="showdown-details">'
                f'<div class="showdown-title">{html.escape(label)}</div>'
                '<div class="showdown-stat">Production budget '
                f'<b>{format_money(movie["budget"])}</b></div>'
                '<div class="showdown-stat">Box office revenue '
                f'<b>{format_money(movie["revenue"])}</b></div>'
                "</div></div>",
                unsafe_allow_html=True,
            )
            st.button(
                "Selected ✓" if selected else "Pick this movie",
                key=f"showdown_pick_{int(movie['movie_id'])}",
                type="primary" if selected else "secondary",
                width="stretch",
                on_click=pick_showdown_movie,
                args=(label, int(movie["movie_id"])),
            )

    st.caption(
        escape_dollars(
            "How the pair is chosen: the highest-grossing movie in the combined "
            "sample versus the most revenue-efficient well-known movie "
            f"(at least {SHOWDOWN_MIN_VOTES:,} votes) that earned less. Only this "
            f"featured pair requires a budget of at least {format_money(SHOWDOWN_MIN_BUDGET)}, "
            "so that a very small reported budget cannot produce a distorted "
            "headline ratio. The bump chart below uses every movie in the "
            "combined sample that matches its filters."
        )
    )

    if choice is None:
        return

    metric_name = st.radio(
        "Now compare them by",
        list(RANKING_METRICS.keys()),
        horizontal=True,
        key="showdown_metric",
    )

    st.plotly_chart(
        build_showdown_figure(first, second, metric_name),
        width="stretch",
        theme=None,
        key="showdown_chart",
    )

    st.write(
        escape_dollars(
            " ".join(build_showdown_explanation(first, second, metric_name, choice))
        )
    )
    st.write(escape_dollars(build_showdown_summary(first, second)))


def show_commercial(movies_combined, movies_financial):
    st.markdown('<div id="chapter-1"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="chapter-label" style="color:#E50914;">'
        "CHAPTER 01 / COMMERCIAL SUCCESS"
        "</div>",
        unsafe_allow_html=True,
    )

    st.header("What is success?")

    st.markdown(
        '<div class="chapter-question">'
        "Does the highest-grossing movie deserve to be called the most "
        "successful?"
        "</div>",
        unsafe_allow_html=True,
    )

    st.write(
        "Pick a movie, then see whether the winner changes when success is defined differently."
    )

    show_showdown(movies_combined)

    st.subheader("Beyond the box office")
    st.write("Follow the same movies across four definitions of success.")

    genre_options = ["All"] + sorted(
        movies_combined["genres"].str.split("|").explode().dropna().unique()
    )
    year_min = int(movies_combined["release_year"].min())
    year_max = int(movies_combined["release_year"].max())

    reference = st.selectbox(
        "Reference metric (selects the top 10 movies)",
        list(RANKING_METRICS),
        key="commercial_reference_metric",
    )
    with st.expander("Filters"):
        genre = st.selectbox("Genre", genre_options, key="commercial_genre")
        col1, col2 = st.columns(2)
        with col1:
            year_range = st.slider(
                "Release year",
                year_min,
                year_max,
                (year_min, year_max),
                key="commercial_year_range",
            )
        with col2:
            min_votes = st.number_input(
                "Minimum vote count",
                min_value=100,
                max_value=int(movies_combined["vote_count"].max()),
                value=100,
                step=100,
                key="commercial_min_votes",
            )

    selection = get_top_movies(movies_combined, reference, genre, year_range, min_votes)
    if selection.empty:
        st.warning(
            "No movies match the selected filters. Try broadening your selection."
        )
    else:
        titles = [movie_label(row) for _, row in selection.iterrows()]
        ids_by_label = dict(zip(titles, selection["movie_id"].astype(int)))

        # The selectbox shows the followed movie when it is among these ten,
        # whether it was chosen here or picked in the Showdown.
        followed = get_followed_movie()
        st.session_state[FOLLOW_SELECTBOX_KEY] = (
            followed["label"]
            if followed is not None and followed["label"] in titles
            else NO_FOLLOWED_MOVIE
        )
        choice = st.selectbox(
            "Follow one movie (it is marked ★ in Chapters 02 and 04)",
            [NO_FOLLOWED_MOVIE] + titles,
            key=FOLLOW_SELECTBOX_KEY,
            on_change=change_followed_movie,
            args=(ids_by_label,),
        )
        highlight = None if choice == NO_FOLLOWED_MOVIE else choice

        st.plotly_chart(
            build_comparison_figure(selection, reference, highlight),
            width="stretch",
            theme=None,
            key="commercial_comparison_chart",
        )

        # Takeaway about the followed movie, or about the reference leader.
        subject = highlight if highlight is not None else titles[0]
        focused = selection.loc[
            [movie_label(row) == subject for _, row in selection.iterrows()]
        ].iloc[0]
        ranks = {
            name: int(
                selection[field].rank(method="min", ascending=False).loc[focused.name]
            )
            for name, field in RANKING_METRICS.items()
        }
        best, worst = min(ranks.values()), max(ranks.values())
        if best == worst:
            insight = f"{subject} holds rank #{best} across all four measures in this selection."
        else:
            best_labels = ", ".join(
                SHORT_METRIC_LABELS[n].lower() for n, r in ranks.items() if r == best
            )
            worst_labels = ", ".join(
                SHORT_METRIC_LABELS[n].lower() for n, r in ranks.items() if r == worst
            )
            insight = f"{subject} ranks #{best} for {best_labels}, but #{worst} for {worst_labels}."
        st.markdown(escape_dollars(f"**{insight}**"))

        if highlight is None and followed is not None:
            st.caption(
                f"★ You follow {followed['label']}, which is not among these "
                f"{len(titles)} movies."
            )
        elif highlight is None:
            st.caption(
                "Pick a movie in the Showdown or choose one above to follow it "
                "through Chapters 02 and 04."
            )
        pool_size = len(filter_movies(movies_combined, genre, year_range, min_votes))
        n_selected = len(selection)
        selected_noun = "movie" if n_selected == 1 else "movies"
        pool_noun = "movie" if pool_size == 1 else "movies"
        details_ranks = (
            f"Ranks are positions within the {n_selected} selected {selected_noun} only, not across the whole dataset: "
            f"the {selected_noun} are chosen by {reference.lower()} and then re-ranked under each of the four "
            f"definitions. Ties share a rank. Hover to see each movie's actual values and its rank among all "
            f"{pool_size:,} {pool_noun} that match the filters."
        )
        agreement, n_agree = ranking_agreement(movies_combined)
        details = st.expander(DETAILS_LABEL)
        details.caption(details_ranks)
        details.caption(
            "Revenue and gross surplus usually rank movies similarly, while revenue-to-budget ratio and audience "
            "rating reorder them more. Spearman rank correlation with box office revenue across all "
            f"{n_agree:,} movies in the combined sample: gross surplus {agreement['gross_surplus']:.2f}, "
            f"revenue-to-budget ratio {agreement['revenue_budget_ratio']:.2f}, audience rating {agreement['vote_average']:.2f}."
        )
        ratio_note = (
            "Extreme revenue-to-budget ratios can result from unusually low reported production budgets, which may be "
            "incomplete or inaccurate in the source data. No movie is removed for this reason, and unlike the Showdown "
            f"pair this chart applies no {format_money(SHOWDOWN_MIN_BUDGET)} budget floor."
        )
        if reference == "Revenue-to-Budget Ratio":
            top_ratio = selection.loc[selection["revenue_budget_ratio"].idxmax()]
            ratio_note += (
                f" In this selection, {top_ratio['title']} has the highest ratio "
                f"({top_ratio['revenue_budget_ratio']:.0f}×) on a reported budget of {format_money(top_ratio['budget'])}."
            )
        details.caption(escape_dollars(ratio_note))

    st.markdown(
        '<div class="chapter-transition">'
        "Success depends on how we define it. But can filmmakers increase "
        "their chances of commercial success simply by spending more?"
        "</div>",
        unsafe_allow_html=True,
    )

    show_budget_revenue_scatter(movies_financial)


def show_budget_revenue_scatter(movies_financial):
    st.divider()

    st.markdown('<div id="chapter-2"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="chapter-label" style="color:#E50914;">'
        "CHAPTER 02 / COMMERCIAL SUCCESS"
        "</div>",
        unsafe_allow_html=True,
    )

    st.header("Does money buy success?")

    st.markdown(
        '<div class="chapter-question">'
        "If a studio spends more, does the movie earn more, or only cost more?"
        "</div>",
        unsafe_allow_html=True,
    )

    st.write(
        "Imagine you are choosing a production budget. Would spending more "
        "help you earn more, or earn more per dollar spent? Switch the outcome "
        "below and compare the patterns before deciding."
    )

    success_metric = st.selectbox(
        "What does 'success' mean?",
        [
            "Box Office Revenue",
            "Revenue-to-Budget Ratio",
            "Gross Surplus",
        ],
        key="commercial_scatter_success_metric",
    )

    # Define the metric-specific text used throughout the visualization.
    metric_descriptions = {
        "Box Office Revenue": (
            "Explore how production budgets relate to box office revenue. "
            "The dashed line represents Revenue = Budget."
        ),
        "Revenue-to-Budget Ratio": (
            "Explore how production budgets relate to revenue-to-budget efficiency. "
            "The dashed line represents a ratio of 1, where revenue equals the production budget."
        ),
        "Gross Surplus": (
            "Explore how production budgets relate to gross surplus. "
            "The dashed line marks zero gross surplus, where reported revenue equals production budget."
        ),
    }

    st.write(metric_descriptions[success_metric])

    # Genre filter
    genre_options = ["All"] + sorted(
        movies_financial["genres"].str.split("|").explode().dropna().unique()
    )

    # Budget category filter
    budget_order = ["Under $5M", "$5M–20M", "$20M–50M", "$50M–100M", "Over $100M"]
    budget_categories = ["All"] + [
        category
        for category in budget_order
        if category in movies_financial["budget_category"].values
    ]

    with st.expander("Filters"):
        col1, col2 = st.columns(2)

        with col1:
            genre = st.selectbox("Genre", genre_options, key="commercial_scatter_genre")

        with col2:
            budget_category = st.selectbox(
                "Budget Category", budget_categories, key="commercial_scatter_budget"
            )

        # Release year filter
        year_min = int(movies_financial["release_year"].min())

        year_max = int(movies_financial["release_year"].max())

        year_range = st.slider(
            "Release Year",
            min_value=year_min,
            max_value=year_max,
            value=(year_min, year_max),
            key="commercial_scatter_year",
        )

    # Apply filters
    filtered = filter_by_genre(movies_financial, genre)

    if budget_category != "All":
        filtered = filtered[filtered["budget_category"] == budget_category]

    filtered = filtered[
        filtered["release_year"].between(
            year_range[0],
            year_range[1],
        )
    ]

    st.caption(f"Movies shown: {len(filtered):,}")

    if filtered.empty:
        st.warning(
            "No movies match the selected filters. "
            "Try changing the selection criteria."
        )
        return

    # Map each definition of success to the corresponding dataset column.
    metric_columns = {
        "Box Office Revenue": "revenue",
        "Revenue-to-Budget Ratio": "revenue_budget_ratio",
        "Gross Surplus": "gross_surplus",
    }

    # Titles shown inside the Plotly chart.
    metric_titles = {
        "Box Office Revenue": "Production Budget vs Box Office Revenue",
        "Revenue-to-Budget Ratio": ("Production Budget vs Revenue-to-Budget Ratio"),
        "Gross Surplus": "Production Budget vs Gross Surplus",
    }

    # Y-axis labels.
    metric_y_labels = {
        "Box Office Revenue": ("Box Office Revenue ($, log scale)"),
        "Revenue-to-Budget Ratio": ("Revenue-to-Budget Ratio (log scale)"),
        "Gross Surplus": "Gross Surplus ($)",
    }

    y_column = metric_columns[success_metric]

    # Gross surplus can be negative, so logarithmic scaling
    # cannot be used for this metric.
    use_log_y = success_metric != "Gross Surplus"

    # Create scatter plot.
    fig = px.scatter(
        filtered,
        x="budget",
        y=y_column,
        hover_name="title",
        hover_data={
            "budget": ":,.0f",
            "revenue": ":,.0f",
            "revenue_budget_ratio": ":.2f",
            "gross_surplus": ":,.0f",
            "genres": True,
        },
        labels=SCATTER_HOVER_LABELS,
        log_x=True,
        log_y=use_log_y,
        opacity=0.6,
        color_discrete_sequence=[COMMERCIAL_COLOR],
        template="plotly_dark",
    )

    fig.update_traces(
        name="Movies",
        showlegend=True,
        marker=dict(size=5, opacity=0.5, line=dict(width=0)),
    )

    # Add a meaningful reference line for each definition of success.
    if success_metric == "Box Office Revenue":

        min_value = min(
            filtered["budget"].min(),
            filtered["revenue"].min(),
        )

        max_value = max(
            filtered["budget"].max(),
            filtered["revenue"].max(),
        )

        fig.add_trace(
            go.Scatter(
                x=[min_value, max_value],
                y=[min_value, max_value],
                mode="lines",
                name="Revenue = Budget",
                line=dict(
                    dash="dash",
                    color="#F5C518",
                    width=2,
                ),
            )
        )

    elif success_metric == "Revenue-to-Budget Ratio":

        fig.add_hline(
            y=1,
            line_dash="dash",
            line_color="#F5C518",
            line_width=2,
            annotation_text="Revenue = Budget (ratio = 1)",
            annotation_position="top right",
        )

    elif success_metric == "Gross Surplus":

        fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="#F5C518",
            line_width=2,
            annotation_text="Revenue = Budget",
            annotation_position="top right",
        )

    # Median trend: how the typical outcome changes as budgets grow.
    trend = binned_median_trend(filtered, y_column)
    if trend is not None:
        fig.add_trace(
            go.Scatter(
                x=trend["budget"],
                y=trend[y_column],
                mode="lines+markers",
                name="Median trend (budget groups)",
                line=dict(color=TEXT_COLOR, width=3),
                marker=dict(size=6, color=TEXT_COLOR),
                customdata=trend[["count"]].to_numpy(),
                hovertemplate=(
                    "Median budget: $%{x:,.0f}<br>"
                    f"Median {success_metric.lower()}: "
                    + (
                        "%{y:.2f}×"
                        if y_column == "revenue_budget_ratio"
                        else "$%{y:,.0f}"
                    )
                    + "<br>Movies in group: %{customdata[0]:,}<extra></extra>"
                ),
            )
        )

    # The movie followed in Chapter 01, when it is in this selection.
    followed = get_followed_movie()
    followed_row = None
    if followed is not None:
        matches = filtered[filtered["movie_id"].eq(followed["id"])]
        if not matches.empty:
            followed_row = matches.iloc[0]
            fig.add_trace(
                go.Scatter(
                    x=[followed_row["budget"]],
                    y=[followed_row[y_column]],
                    mode="markers+text",
                    name=f"★ {followed['label']}",
                    text=[f"★ {shorten(followed_row['title'], 28)}"],
                    textposition="top center",
                    textfont=dict(color=GOLD_COLOR, size=13),
                    marker=dict(
                        symbol="star",
                        size=18,
                        color=GOLD_COLOR,
                        line=dict(color=BACKGROUND_COLOR, width=1),
                    ),
                    hovertemplate=(
                        f"<b>{html.escape(followed['label'], quote=False)}</b><br>"
                        "Budget: $%{x:,.0f}<extra>Followed movie</extra>"
                    ),
                )
            )

    # Final chart layout.
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.0,
            xanchor="left",
            x=0,
        ),
        title=metric_titles[success_metric],
        xaxis_title="Production Budget ($, log scale)",
        yaxis_title=metric_y_labels[success_metric],
        template="plotly_dark",
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font_color=TEXT_COLOR,
        xaxis=dict(gridcolor=GRID_COLOR),
        yaxis=dict(gridcolor=GRID_COLOR),
        height=470,
        margin=dict(l=20, r=30, t=100, b=50),
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="commercial_budget_revenue_scatter",
        theme=None,
    )

    # Takeaway: compare how budget relates to scale and to efficiency.
    rho = budget_rank_correlation(filtered, y_column)
    rho_revenue = budget_rank_correlation(filtered, "revenue")
    rho_ratio = budget_rank_correlation(filtered, "revenue_budget_ratio")
    if math.isfinite(rho_revenue) and math.isfinite(rho_ratio):
        if rho_revenue >= 0.3 and rho_ratio < 0.3:
            takeaway = (
                f"Bigger budgets go with bigger revenue (ρ = {rho_revenue:.2f}), "
                f"but hardly with more revenue per dollar (ρ = {rho_ratio:.2f})."
            )
        else:
            takeaway = (
                f"In this selection, budget is linked to revenue with ρ = {rho_revenue:.2f} "
                f"and to revenue per dollar with ρ = {rho_ratio:.2f}."
            )
        st.markdown(f"**{takeaway}**")

    above = filtered["revenue"].gt(filtered["budget"]).mean() * 100
    left, right = st.columns(2)
    left.metric(
        "Budget–outcome rank correlation (Spearman ρ)",
        f"{rho:.2f}" if math.isfinite(rho) else "Not available",
    )
    right.metric("Revenue above production budget", f"{above:.1f}%")

    # Everything below is reference material, folded away by default.
    trend_note = (
        "White line: median outcome within budget groups of similar size "
        "(each point summarises about the same number of movies)."
    )
    followed = get_followed_movie()
    if followed is not None:
        if followed_row is not None:
            trend_note += (
                f" ★ marks {followed['label']}, the movie you follow in Chapter 01."
            )
        else:
            trend_note += (
                f" {followed['label']}, the movie you follow in Chapter 01, "
                "is not in this selection."
            )

    metric_explanations = {
        "Box Office Revenue": (
            "Movies above the Revenue = Budget line generated more "
            "box office revenue than their reported production budget, "
            "while movies below the line generated less. The line is a "
            "reference for reported figures, not a financial break-even point. "
            "This comparison does not represent actual profit because "
            "marketing, distribution, and the studio's share of box office "
            "revenue are not included."
        ),
        "Revenue-to-Budget Ratio": (
            "A ratio above 1 means that reported box office revenue "
            "exceeded the production budget. A ratio below 1 means revenue "
            "was lower than the reported budget. This is a revenue-to-budget "
            "measure, not actual ROI, because marketing, distribution, "
            "and other costs are not included."
        ),
        "Gross Surplus": (
            "Gross surplus is calculated as box office revenue minus "
            "production budget. Values above zero indicate that reported "
            "revenue exceeded the production budget, while negative values "
            "indicate the opposite. This is not actual profit because "
            "marketing, distribution, and other costs are not included."
        ),
    }

    with st.expander(DETAILS_LABEL):
        st.caption(escape_dollars(trend_note))
        st.caption(metric_explanations[success_metric])

        if success_metric == "Revenue-to-Budget Ratio":
            top_ratio = filtered.loc[filtered["revenue_budget_ratio"].idxmax()]
            st.caption(
                escape_dollars(
                    "Ratios are sensitive to unusually low reported budgets, which may be "
                    "incomplete or inaccurate in the source data. In this selection the "
                    f"highest ratio is {top_ratio['revenue_budget_ratio']:.0f}× "
                    f"({top_ratio['title']}, reported budget "
                    f"{format_money(top_ratio['budget'])}). "
                    "No movies are removed for this reason."
                )
            )

        if not math.isfinite(rho):
            st.caption(
                "Too few observations or insufficient variation to calculate "
                "a rank correlation."
            )

        st.caption(
            "Correlation is descriptive, not causal: a positive rank association does not "
            "show that raising a budget would raise the outcome, and other factors (for "
            "example franchise, marketing or genre) are not controlled. Filtering by "
            "budget group or genre narrows the range of values and can change the "
            "coefficient. The share above budget is not a profitability rate."
        )
