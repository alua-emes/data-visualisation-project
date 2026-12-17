import html
from pathlib import Path

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import gaussian_kde

from sections.common import (
    DETAILS_LABEL,
    escape_dollars,
    filter_by_genre,
    format_money,
    get_followed_movie,
)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data" / "processed"


# Visual style
AUDIENCE_COLOR = "#F5C518"
COMMERCIAL_COLOR = "#E50914"
BACKGROUND_COLOR = "#0E0E12"
TEXT_COLOR = "#F5F5F5"
NEUTRAL_COLOR = "#64748B"


SUCCESS_COLORS = {
    "Double Winners": "#22C55E",
    "Hidden Gems": "#A78BFA",
    "Commercial Hits": "#E50914",
    "Underperformers": "#94A3B8",
}


COMMERCIAL_LABELS = {
    "revenue": "Box Office Revenue ($)",
    "revenue_budget_ratio": "Revenue-to-Budget Ratio (×)",
}


@st.cache_data
def load_audience_data():

    df_clean = pd.read_csv(DATA_DIR / "movies_clean.csv")

    df_combined = pd.read_csv(DATA_DIR / "movies_combined.csv")

    return df_clean, df_combined


def create_genre_raincloud(filtered, summary):
    """Half violin (relative density), exact quartiles, and all movie ratings."""
    fig = go.Figure()
    ordered = summary.sort_values(["median", "genre"], ascending=[False, True])
    grid = np.linspace(0, 10, 201)
    for i, row in enumerate(ordered.itertuples(index=False)):
        group = filtered.loc[filtered["genre"].eq(row.genre)].sort_values("movie_id")
        values = group["vote_average"].to_numpy(dtype=float)
        q1, median, q3 = np.quantile(values, [0.25, 0.5, 0.75])
        color = AUDIENCE_COLOR if i == 0 else COMMERCIAL_COLOR
        # Reflect the KDE at both boundaries to respect the rating scale.
        if len(values) > 1 and np.ptp(values) > 1e-8:
            kde = gaussian_kde(values)
            density = kde(grid) + kde(-grid) + kde(20 - grid)
            density = density / density.max() * 0.30
            fig.add_trace(
                go.Scatter(
                    x=np.r_[grid, grid[::-1]],
                    y=np.r_[i - 0.12 - density, np.full(len(grid), i - 0.12)],
                    mode="lines",
                    line=dict(color=color, width=1),
                    fill="toself",
                    opacity=0.65,
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
        # Tukey whiskers and exact median, not a smoothed estimate.
        iqr = q3 - q1
        low = values[values >= q1 - 1.5 * iqr].min()
        high = values[values <= q3 + 1.5 * iqr].max()
        fig.add_shape(
            type="line",
            x0=low,
            x1=high,
            y0=i,
            y1=i,
            line=dict(color="#A5A5AD", width=1.5),
        )
        fig.add_shape(
            type="rect",
            x0=q1,
            x1=q3,
            y0=i - 0.075,
            y1=i + 0.075,
            line=dict(color=color),
            fillcolor=color,
        )
        fig.add_shape(
            type="line",
            x0=median,
            x1=median,
            y0=i - 0.10,
            y1=i + 0.10,
            line=dict(color="white", width=2),
        )
        jitter = np.random.default_rng(42 + i).uniform(0.13, 0.34, len(group))
        fig.add_trace(
            go.Scattergl(
                x=values,
                y=i + jitter,
                mode="markers",
                marker=dict(color=color, size=4, opacity=0.33),
                showlegend=False,
                customdata=group[["title", "release_year"]].to_numpy(),
                hovertemplate="%{customdata[0]} (%{customdata[1]})<br>Rating: %{x:.2f}/10<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[median],
                y=[i],
                mode="markers",
                marker=dict(color="white", size=5),
                showlegend=False,
                hovertemplate=f"{row.genre}<br>Median: {median:.2f}<br>Middle 50%: {q1:.2f}–{q3:.2f}<br>Movies: {len(values):,}<extra></extra>",
            )
        )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font_color=TEXT_COLOR,
        height=135 + 100 * len(ordered),
        margin=dict(l=125, r=25, t=15, b=55),
        showlegend=False,
        xaxis=dict(
            title="Audience rating (/10)", range=[0, 10], dtick=2, gridcolor="#292931"
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(len(ordered))),
            ticktext=[
                f"{r.genre}<br>n={r.count:,}" for r in ordered.itertuples(index=False)
            ],
            range=[len(ordered) - 0.5, -0.5],
            showgrid=False,
            zeroline=False,
        ),
    )
    return fig


def show_genre_comparison(data):
    available = sorted(
        g
        for g in data["genres"]
        .str.split("|", regex=False)
        .explode()
        .dropna()
        .str.strip()
        .unique()
        if g
    )
    defaults = [
        g
        for g in ["Documentary", "Animation", "Drama", "Comedy", "Horror"]
        if g in available
    ]
    selected = st.multiselect(
        "Choose up to five genres",
        available,
        default=defaults,
        max_selections=5,
        key="raincloud_genres",
    )
    with st.expander("Filters"):
        a, b = st.columns(2)
        with a:
            years = st.slider(
                "Release year range",
                2010,
                2025,
                (2010, 2025),
                key="audience_genre_year",
            )
        with b:
            votes = st.select_slider(
                "Minimum number of votes",
                [50, 100, 250, 500, 1000],
                value=100,
                key="audience_genre_votes",
                help=(
                    "Changing this threshold rebuilds the sample from the full cleaned dataset "
                    "(runtime of at least 40 minutes, rating between 0 and 10). Values below the default of 100 votes "
                    "therefore add movies that are not part of the default audience sample."
                ),
            )
    filtered = filter_genre_data(data, votes, years[0], years[1], selected)
    if filtered.empty:
        st.warning("No movies match this selection. Choose genres or adjust filters.")
        return
    summary = get_genre_statistics(filtered).sort_values(
        ["median", "genre"], ascending=[False, True]
    )
    st.plotly_chart(
        create_genre_raincloud(filtered, summary),
        width="stretch",
        theme=None,
        key="audience_raincloud",
    )
    best, worst = summary.iloc[0], summary.iloc[-1]
    if len(summary) == 1:
        takeaway = f"{best['genre']} has a median rating of {best['median']:.2f}/10."
    elif best["median"] - worst["median"] < 0.005:
        takeaway = f"The selected genres share the same median rating ({best['median']:.2f}/10)."
    else:
        # Do the middle 50% of the highest- and lowest-rated genres overlap?
        best_q1 = filtered.loc[
            filtered["genre"].eq(best["genre"]), "vote_average"
        ].quantile(0.25)
        worst_q3 = filtered.loc[
            filtered["genre"].eq(worst["genre"]), "vote_average"
        ].quantile(0.75)
        overlap = (
            "but ratings within every genre overlap heavily"
            if worst_q3 > best_q1
            else "and their middle halves do not overlap"
        )
        takeaway = (
            f"{best['genre']} rates highest ({best['median']:.2f}/10) and "
            f"{worst['genre']} lowest ({worst['median']:.2f}/10), {overlap}."
        )
    st.markdown(f"**{takeaway}**")

    n_films = filtered.movie_id.nunique()
    with st.expander(DETAILS_LABEL):
        st.caption(
            "How to read: cloud = relative rating density (each peak scaled equally); "
            "box = middle 50%; white mark = median; dots = individual films. Genres are "
            "ordered by median. Gold marks the genre with the highest median among the "
            "selected genres; red marks the others. Hover for details."
        )
        if len(summary) > 1:
            st.caption(
                "The gap between the highest and lowest median compares the two extremes "
                "of the current selection; it is not a typical difference between genres."
            )
        st.caption(
            f"{n_films:,} unique {'film' if n_films == 1 else 'films'} in this selection "
            f"(runtime of at least 40 minutes, rating 0–10, at least {votes:,} votes; the "
            "default analysis uses at least 100 votes). Films can belong to multiple "
            "genres. Ratings are descriptive, not causal."
        )
        if summary["count"].lt(20).any():
            st.caption(
                "Some genres have fewer than 20 films; small samples are uncertain."
            )


def create_category_sankey(shared):
    """Same films, same audience median; only financial metric changes."""
    categories = list(SUCCESS_COLORS)
    rating = shared.vote_average.median()
    left = classify_movie_success(
        shared, "revenue", shared.revenue.median(), rating
    ).success_category
    right = classify_movie_success(
        shared, "revenue_budget_ratio", shared.revenue_budget_ratio.median(), rating
    ).success_category
    counts = pd.crosstab(left, right).reindex(
        index=categories, columns=categories, fill_value=0
    )
    links = [
        (i, j, int(counts.iloc[i, j]))
        for i in range(4)
        for j in range(4)
        if counts.iloc[i, j] > 0
    ]

    def rgba(hexcolor):
        return (
            "rgba("
            + ",".join(str(int(hexcolor[k : k + 2], 16)) for k in (1, 3, 5))
            + ",0.35)"
        )

    fig = go.Figure(
        go.Sankey(
            arrangement="snap",
            node=dict(
                label=categories * 2,
                color=list(SUCCESS_COLORS.values()) * 2,
                x=[0.02] * 4 + [0.98] * 4,
                pad=22,
                thickness=16,
                hovertemplate="%{label}<br>%{value:,} movies<extra></extra>",
            ),
            link=dict(
                source=[i for i, j, n in links],
                target=[j + 4 for i, j, n in links],
                value=[n for i, j, n in links],
                color=[rgba(SUCCESS_COLORS[categories[i]]) for i, j, n in links],
                hovertemplate="%{source.label} → %{target.label}<br>%{value:,} movies<extra></extra>",
            ),
        )
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND_COLOR,
        font_color=TEXT_COLOR,
        height=390,
        margin=dict(l=15, r=15, t=45, b=15),
        annotations=[
            dict(
                x=0,
                y=1.08,
                xref="paper",
                yref="paper",
                text="Box office revenue",
                showarrow=False,
                xanchor="left",
            ),
            dict(
                x=1,
                y=1.08,
                xref="paper",
                yref="paper",
                text="Revenue-to-budget ratio",
                showarrow=False,
                xanchor="right",
            ),
        ],
    )
    return fig, float(left.ne(right).mean() * 100)


def classify_movie_success(
    data, commercial_metric, financial_threshold, rating_threshold
):

    classified = data.loc[
        data[commercial_metric].gt(0)
        & np.isfinite(data[commercial_metric])
        & data["vote_average"].between(0, 10)
    ].copy()

    high_financial = classified[commercial_metric] >= financial_threshold

    high_rating = classified["vote_average"] >= rating_threshold

    conditions = [
        high_financial & high_rating,
        ~high_financial & high_rating,
        high_financial & ~high_rating,
        ~high_financial & ~high_rating,
    ]

    categories = ["Double Winners", "Hidden Gems", "Commercial Hits", "Underperformers"]

    classified["success_category"] = np.select(
        conditions, categories, default="Unclassified"
    )

    return classified


def format_ratio(value):

    return f"{value:.10f}".rstrip("0").rstrip(".") + "×"


def format_financial_value(value, metric):

    if metric == "revenue":
        return format_money(value)

    return format_ratio(value)


def format_threshold(value, metric):

    if metric == "revenue":
        return format_money(value)

    return f"{value:.2f}×"


def create_success_matrix(
    classified,
    commercial_metric,
    financial_threshold,
    rating_threshold,
    focus_mode=False,
    followed=None,
):

    plot_data = classified.copy()

    plot_data["log_commercial"] = np.log10(plot_data[commercial_metric])

    fig = px.scatter(
        plot_data,
        x="log_commercial",
        y="vote_average",
        color="success_category",
        color_discrete_map=SUCCESS_COLORS,
        category_orders={"success_category": list(SUCCESS_COLORS)},
        hover_name="title",
        hover_data={
            "log_commercial": False,
            "release_year": True,
            "genres": True,
            "vote_average": ":.2f",
            "vote_count": ":,",
            "budget": ":,.0f",
            "revenue": ":,.0f",
            "revenue_budget_ratio": ":.4g",
            "success_category": True,
        },
        labels={
            "vote_average": "Audience Rating",
            "vote_count": "Votes",
            "release_year": "Release Year",
            "genres": "Genres",
            "budget": "Budget ($)",
            "revenue": "Revenue ($)",
            "revenue_budget_ratio": "Revenue/Budget",
            "success_category": "Success Category",
        },
        opacity=0.45,
        template="plotly_dark",
    )

    fig.update_traces(marker=dict(size=5, line=dict(width=0)))

    log_threshold = np.log10(financial_threshold)

    fig.add_vline(x=log_threshold, line_dash="dash", line_color="white", line_width=1.5)

    fig.add_hline(
        y=rating_threshold, line_dash="dash", line_color="white", line_width=1.5
    )

    # Determine the visible financial range

    if focus_mode:

        x_min = float(plot_data["log_commercial"].quantile(0.01))

        x_max = float(plot_data["log_commercial"].quantile(0.99))

    else:

        x_min = float(plot_data["log_commercial"].min())

        x_max = float(plot_data["log_commercial"].max())

    # Keep the selected threshold visible

    x_min = min(x_min, log_threshold)
    x_max = max(x_max, log_threshold)

    padding = max((x_max - x_min) * 0.03, 0.1)

    x_min -= padding
    x_max += padding

    # Shaded quadrants
    quadrants = [
        (x_min, log_threshold, rating_threshold, 10, SUCCESS_COLORS["Hidden Gems"]),
        (log_threshold, x_max, rating_threshold, 10, SUCCESS_COLORS["Double Winners"]),
        (x_min, log_threshold, 0, rating_threshold, SUCCESS_COLORS["Underperformers"]),
        (log_threshold, x_max, 0, rating_threshold, SUCCESS_COLORS["Commercial Hits"]),
    ]

    for x0, x1, y0, y1, color in quadrants:

        fig.add_shape(
            type="rect",
            x0=x0,
            x1=x1,
            y0=y0,
            y1=y1,
            fillcolor=color,
            opacity=0.07,
            line_width=0,
            layer="below",
        )

    min_exp = int(np.floor(x_min))
    max_exp = int(np.ceil(x_max))

    tick_step = max(1, int(np.ceil((max_exp - min_exp) / 7)))

    tick_values = list(range(min_exp, max_exp + 1, tick_step))

    tick_labels = [
        format_financial_value(10.0**exponent, commercial_metric)
        for exponent in tick_values
    ]

    fig.update_layout(
        xaxis=dict(
            title=(COMMERCIAL_LABELS[commercial_metric] + " — logarithmic scale"),
            tickmode="array",
            tickvals=tick_values,
            ticktext=tick_labels,
            range=[x_min, x_max],
            tickfont=dict(color=TEXT_COLOR),
            gridcolor="#333333",
        ),
        yaxis=dict(
            title="Audience Rating (0–10)",
            range=[0, 10],
            tickfont=dict(color=TEXT_COLOR),
            gridcolor="#333333",
        ),
        legend=dict(
            title="Success Category",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font_color=TEXT_COLOR,
        height=510,
        margin=dict(l=20, r=30, t=80, b=70),
    )

    # Mark the movie followed in Chapter 01 when it is in this selection.
    if followed is not None:
        matches = plot_data[plot_data["movie_id"].eq(followed["id"])]
        if not matches.empty:
            row = matches.iloc[0]
            fig.add_trace(
                go.Scatter(
                    x=[row["log_commercial"]],
                    y=[row["vote_average"]],
                    mode="markers+text",
                    name=f"★ {followed['label']}",
                    text=[f"★ {row['title']}"],
                    textposition="top center",
                    textfont=dict(color=AUDIENCE_COLOR, size=13),
                    marker=dict(
                        symbol="star",
                        size=18,
                        color=AUDIENCE_COLOR,
                        line=dict(color=BACKGROUND_COLOR, width=1),
                    ),
                    hovertemplate=(
                        f"<b>{html.escape(followed['label'], quote=False)}</b><br>"
                        f"Category: {row['success_category']}<br>"
                        "Rating: %{y:.2f}/10<extra>Followed movie</extra>"
                    ),
                )
            )

    return fig


def show_success_matrix(data):
    st.markdown('<div id="chapter-4"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="chapter-label" style="color:#F5C518;">'
        "CHAPTER 04 / THE SUCCESS MATRIX"
        "</div>",
        unsafe_allow_html=True,
    )

    st.header("Do audiences and the box office agree?")

    st.markdown(
        '<div class="chapter-question">'
        "Can a movie win over audiences but lose at the box office, or the other way round?"
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("""
        A movie can achieve impressive box office results
        without receiving exceptional audience ratings.

        Explore the relationship between commercial
        performance and audience appreciation by defining
        your own thresholds for movie success.
        """)

    available_genres = sorted(
        data["genres"]
        .str.split("|", regex=False)
        .explode()
        .dropna()
        .str.strip()
        .unique()
    )

    available_genres = [genre for genre in available_genres if genre]

    col1, col2 = st.columns(2)

    with col1:

        metric_label = st.selectbox(
            "Commercial success metric",
            options=["Revenue-to-Budget Ratio", "Box Office Revenue"],
            key="audience_matrix_metric",
        )

    with col2:

        selected_genre = st.selectbox(
            "Movie genre",
            options=["All Genres"] + available_genres,
            key="audience_matrix_genre",
        )

    commercial_metric = (
        "revenue_budget_ratio"
        if metric_label == "Revenue-to-Budget Ratio"
        else "revenue"
    )

    year_range = st.slider(
        "Release year range",
        min_value=2010,
        max_value=2025,
        value=(2010, 2025),
        key="audience_matrix_year",
    )

    filtered = data.loc[
        data["release_year"].between(year_range[0], year_range[1])
        & data[commercial_metric].gt(0)
        & np.isfinite(data[commercial_metric])
        & data["vote_average"].between(0, 10)
    ].copy()

    filtered = filter_by_genre(filtered, selected_genre, all_label="All Genres")

    if filtered.empty:

        st.warning("No movies match the selected filters.")

        return

    default_rating = float(filtered["vote_average"].median())

    default_financial = float(filtered[commercial_metric].median())

    threshold_mode = st.radio(
        "Define success thresholds",
        options=["Sample Medians", "Custom Thresholds"],
        horizontal=True,
        key="audience_matrix_threshold_mode",
    )

    if threshold_mode == "Sample Medians":

        rating_threshold = default_rating

        financial_threshold = default_financial

    else:

        col3, col4 = st.columns(2)

        with col3:

            rating_threshold = st.slider(
                "Minimum audience rating",
                min_value=0.0,
                max_value=10.0,
                value=7.0,
                step=0.1,
                key="audience_matrix_rating_threshold",
            )

        with col4:

            if commercial_metric == "revenue":

                revenue_millions = st.number_input(
                    "Minimum box office revenue ($M)",
                    min_value=0.001,
                    value=50.0,
                    step=10.0,
                    format="%.3f",
                    key="audience_matrix_revenue",
                )

                financial_threshold = revenue_millions * 1e6

            else:

                financial_threshold = st.slider(
                    "Minimum revenue-to-budget ratio",
                    min_value=0.1,
                    max_value=20.0,
                    value=3.0,
                    step=0.1,
                    key="audience_matrix_ratio",
                )

    thresholds_text = escape_dollars(
        f"Current thresholds: audience rating ≥ {rating_threshold:.2f}/10 "
        f"and {metric_label} ≥ "
        f"{format_threshold(financial_threshold, commercial_metric)}."
    )

    classified = classify_movie_success(
        data=filtered,
        commercial_metric=commercial_metric,
        financial_threshold=financial_threshold,
        rating_threshold=rating_threshold,
    )

    if classified.empty:

        st.warning("No valid movies to display.")

        return

    view_mode = st.radio(
        "Chart view",
        options=["Full Range", "Focus Mode"],
        index=1,
        horizontal=True,
        key="audience_matrix_view",
        help=(
            "Focus Mode zooms into the central "
            "financial distribution without removing "
            "movies from the analysis."
        ),
    )

    fig = create_success_matrix(
        classified=classified,
        commercial_metric=commercial_metric,
        financial_threshold=financial_threshold,
        rating_threshold=rating_threshold,
        focus_mode=(view_mode == "Focus Mode"),
        followed=get_followed_movie(),
    )

    st.plotly_chart(
        fig, width="stretch", theme=None, key="audience_success_matrix_plot"
    )

    # Takeaway and the followed movie, right under the chart.
    benchmark = disagreement_benchmark(classified)
    st.markdown(
        f"**{benchmark['observed']:.0f}% of these movies win with audiences or at "
        "the box office, but not both.**"
    )

    followed = get_followed_movie()
    if followed is not None:
        followed_rows = classified[classified["movie_id"].eq(followed["id"])]
        if followed_rows.empty:
            st.caption(
                f"{followed['label']}, the movie you follow in Chapter 01, "
                "is not in this selection."
            )
        else:
            category = followed_rows.iloc[0]["success_category"]
            st.caption(
                f"★ {followed['label']}, the movie you follow in Chapter 01, "
                f"falls into the **{category}** group under the current thresholds."
            )

    show_success_summary(classified)

    with st.expander(DETAILS_LABEL):
        st.caption(thresholds_text)

        if view_mode == "Focus Mode":
            log_values = np.log10(classified[commercial_metric])
            lower, upper = fig.layout.xaxis.range
            outside_count = int((log_values.lt(lower) | log_values.gt(upper)).sum())
            visible_count = len(classified) - outside_count
            st.caption(
                f"Focus Mode: {visible_count:,} of {len(classified):,} movies are within "
                f"the initial visible financial range. {outside_count:,} movies are "
                "outside this range but remain included in all calculations. Select "
                "Full Range to view the complete distribution."
            )
        else:
            st.caption(
                f"Full Range: all {len(classified):,} selected movies are included "
                "in the chart."
            )

        text = benchmark_text(benchmark, threshold_mode == "Sample Medians")
        if text is not None:
            st.write(text)
            st.caption(
                "The benchmark takes each threshold's share of movies as given. "
                "It describes association in this sample and is not a significance test."
            )
        else:
            st.caption(
                "The independence benchmark is unavailable because all movies "
                "fall on one side of at least one threshold."
            )

        st.markdown("""
            | | Below financial threshold | At or above financial threshold |
            |---|---|---|
            | **High audience rating** | Hidden Gems | Double Winners |
            | **Low audience rating** | Underperformers | Commercial Hits |
            """)
        st.caption(
            "High and low are defined relative to the selected thresholds, so the "
            "results depend on the financial metric, filters and thresholds. The "
            "categories are relative analytical labels, not actual profitability or "
            "objective quality. Box office revenue is not studio profit, and "
            "revenue-to-budget ratio is not investment return. Financial information "
            "is unavailable for many movies, and streaming revenue may not be fully "
            "represented."
        )

    with st.expander("What changes if we redefine commercial success?"):
        st.write(
            "Compare both financial metrics on exactly the same filtered movies, using each metric's median and the same audience median. This is a separate comparison, independent of custom thresholds."
        )
        shared = filtered.loc[
            filtered["revenue"].gt(0)
            & filtered["revenue_budget_ratio"].gt(0)
            & np.isfinite(filtered["revenue"])
            & np.isfinite(filtered["revenue_budget_ratio"])
        ].copy()
        if shared.empty:
            st.caption(
                "No movies have both valid financial measures in this selection."
            )
        else:
            fig_flow, changed = create_category_sankey(shared)
            st.plotly_chart(
                fig_flow, width="stretch", theme=None, key="matrix_category_sankey"
            )
            st.write(
                f"**{changed:.1f}%** of these {len(shared):,} movies change category when the financial metric changes."
            )
            st.caption(
                "Flow width represents the number of films; this is a comparison of definitions, not a change over time."
            )

    show_category_examples(classified)


def disagreement_benchmark(classified):
    """Observed disagreement and its independence benchmark, in percent.

    Disagreement means one dimension is high and the other low (Hidden Gems
    plus Commercial Hits). The benchmark uses the marginal shares of the
    actual sample:
    P(high financial) * P(low rating) + P(low financial) * P(high rating).
    """
    counts = (
        classified["success_category"]
        .value_counts()
        .reindex(list(SUCCESS_COLORS), fill_value=0)
    )
    total = int(counts.sum())
    if total == 0:
        return None

    both = int(counts["Double Winners"])
    gems = int(counts["Hidden Gems"])
    hits = int(counts["Commercial Hits"])

    p_financial = (both + hits) / total
    p_rating = (both + gems) / total
    expected = p_financial * (1 - p_rating) + (1 - p_financial) * p_rating

    return {
        "total": total,
        "high_financial": p_financial * 100,
        "high_rating": p_rating * 100,
        "observed": (gems + hits) / total * 100,
        "expected": expected * 100,
    }


def benchmark_text(benchmark, median_thresholds):
    """Interpretation of observed vs. expected disagreement, or None when the
    benchmark is undefined (all movies on one side of a threshold)."""
    if benchmark is None:
        return None

    p_financial = benchmark["high_financial"]
    p_rating = benchmark["high_rating"]
    observed = benchmark["observed"]
    expected = benchmark["expected"]

    if not (0 < p_financial < 100 and 0 < p_rating < 100):
        return None

    text = (
        f"**Independence benchmark.** {p_financial:.1f}% of these movies are at or above the financial "
        f"threshold and {p_rating:.1f}% are at or above the rating threshold. If the two dimensions were "
        f"statistically independent, those same proportions would produce disagreement for about "
        f"**{expected:.1f}%** of movies; we observe **{observed:.1f}%**."
    )
    if median_thresholds:
        text += (
            " With median thresholds each dimension splits the sample close to 50/50, "
            "so independence implies roughly 50%."
        )

    difference = expected - observed
    if difference >= 1:
        text += (
            f" That is {difference:.1f} percentage points lower than independence would imply, "
            "so the two dimensions are positively associated"
        )
        if observed >= 10:
            text += (
                ", but not interchangeable: measures that classified movies identically "
                "would disagree 0% of the time."
            )
        else:
            text += "."
    elif difference <= -1:
        text += (
            f" That is {-difference:.1f} percentage points higher than independence would imply, "
            "so at these thresholds the two dimensions are negatively associated."
        )
    else:
        text += (
            " That is close to what independence implies, so these thresholds show "
            "little association between the two dimensions."
        )

    return text


def show_success_summary(classified):
    """Four tiles: number and share of movies in each success category."""
    total_movies = len(classified)

    counts = (
        classified["success_category"]
        .value_counts()
        .reindex(list(SUCCESS_COLORS), fill_value=0)
    )

    cols = st.columns(4)

    for col, category in zip(cols, SUCCESS_COLORS):
        count = int(counts[category])
        percentage = count / total_movies * 100

        with col:
            st.markdown(
                f"""
                <span style="
                    color:{SUCCESS_COLORS[category]};
                    font-weight:600;
                ">
                    {category}
                </span>
                """,
                unsafe_allow_html=True,
            )
            st.metric("Movies", f"{count:,}")
            st.caption(f"{percentage:.1f}% of selected movies")


def show_category_examples(classified):
    """Expander with the most-voted movies of a chosen category."""
    with st.expander("Explore movies in each category"):
        selected_category = st.selectbox(
            "Success category",
            options=list(SUCCESS_COLORS),
            key="audience_matrix_examples",
        )

        examples = (
            classified.loc[classified["success_category"].eq(selected_category)]
            .sort_values("vote_count", ascending=False)
            .head(10)
        )

        if examples.empty:

            st.info(
                "No movies belong to this category " "under the current thresholds."
            )

        else:

            table = examples[
                [
                    "title",
                    "release_year",
                    "vote_average",
                    "vote_count",
                    "budget",
                    "revenue",
                    "revenue_budget_ratio",
                ]
            ].copy()

            table = table.rename(
                columns={
                    "title": "Movie",
                    "release_year": "Year",
                    "vote_average": "Audience Rating",
                    "vote_count": "Votes",
                    "budget": "Budget",
                    "revenue": "Revenue",
                    "revenue_budget_ratio": "Revenue/Budget",
                }
            )

            table["Budget"] = table["Budget"].apply(format_money)

            table["Revenue"] = table["Revenue"].apply(format_money)

            table["Revenue/Budget"] = table["Revenue/Budget"].map(
                lambda value: f"{value:.4g}×"
            )

            table["Audience Rating"] = table["Audience Rating"].round(2)

            st.dataframe(table, width="stretch", hide_index=True)

        st.caption(
            "Movie examples are ordered by vote count. "
            "They represent the most frequently rated "
            "movies in the selected category."
        )


def show_audience():

    df_clean, df_combined = load_audience_data()

    st.markdown('<div id="chapter-3"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="chapter-label" style="color:#F5C518;">'
        "CHAPTER 03 / AUDIENCE APPRECIATION"
        "</div>",
        unsafe_allow_html=True,
    )

    st.header("Which genres do audiences love?")

    st.markdown(
        '<div class="chapter-question">'
        "Does a movie's genre shape how audiences rate it?"
        "</div>",
        unsafe_allow_html=True,
    )

    st.write(
        "Money is only part of the story. Compare the full spread of audience ratings, not just the typical score."
    )

    show_genre_comparison(df_clean)

    st.markdown(
        '<div class="chapter-transition">Audience ratings reveal a different side of success. '
        "But do highly rated movies also perform well commercially?</div>",
        unsafe_allow_html=True,
    )
    st.divider()

    show_success_matrix(df_combined)
    st.markdown(
        '<div class="chapter-transition">Changing the thresholds changes which films count as winners. '
        "Now bring all four discoveries together.</div>",
        unsafe_allow_html=True,
    )


def filter_genre_data(data, min_votes=100, start_year=2010, end_year=2025, genres=None):

    filtered = data.loc[
        data["runtime"].ge(40)
        & data["vote_average"].between(0, 10)
        & data["vote_count"].ge(min_votes)
        & data["release_year"].between(start_year, end_year)
    ].copy()

    filtered["genre"] = filtered["genres"].str.split("|", regex=False)

    filtered = filtered.explode("genre").dropna(subset=["genre"])

    filtered["genre"] = filtered["genre"].str.strip()

    filtered = filtered.loc[filtered["genre"].ne("")]

    filtered = filtered.drop_duplicates(subset=["movie_id", "genre"])

    if genres is not None:
        filtered = filtered.loc[filtered["genre"].isin(genres)]

    return filtered


def get_genre_statistics(data):

    summary = (
        data.groupby("genre")
        .agg(
            median=("vote_average", "median"),
            mean=("vote_average", "mean"),
            count=("movie_id", "nunique"),
        )
        .reset_index()
    )

    return summary
