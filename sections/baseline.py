"""Headline statistics for the default analytical samples.

The hero summary, the conclusion and the methodology table all read their
numbers from here, so they are calculated from the processed CSV files
instead of being typed in by hand. Chapter filters never affect them.
"""

import numpy as np
import pandas as pd
import streamlit as st

from sections.audience import (
    DATA_DIR,
    classify_movie_success,
    disagreement_benchmark,
    filter_genre_data,
    get_genre_statistics,
)

DEFAULT_MIN_VOTES = 100


def _matrix_benchmark(combined, metric):
    """Disagreement benchmark for the Success Matrix defaults (all movies,
    median thresholds), mirroring how Chapter 04 builds its sample."""
    sample = combined.loc[
        combined[metric].gt(0)
        & np.isfinite(combined[metric])
        & combined["vote_average"].between(0, 10)
    ]
    classified = classify_movie_success(
        sample,
        metric,
        sample[metric].median(),
        sample["vote_average"].median(),
    )
    return disagreement_benchmark(classified)


@st.cache_data(show_spinner=False)
def compute_baseline():
    clean = pd.read_csv(DATA_DIR / "movies_clean.csv")
    financial = pd.read_csv(DATA_DIR / "movies_financial.csv")
    audience = pd.read_csv(DATA_DIR / "movies_audience.csv")
    combined = pd.read_csv(DATA_DIR / "movies_combined.csv")

    # Genre medians in the default audience sample (>= 100 votes, 2010-2025),
    # rebuilt exactly as Chapter 03 does.
    years = (int(clean["release_year"].min()), int(clean["release_year"].max()))
    genre_data = filter_genre_data(clean, DEFAULT_MIN_VOTES, years[0], years[1])
    genres = get_genre_statistics(genre_data).sort_values(
        ["median", "genre"], ascending=[False, True]
    )
    highest, lowest = genres.iloc[0], genres.iloc[-1]

    return {
        "sizes": {
            "clean": len(clean),
            "financial": len(financial),
            "audience": len(audience),
            "combined": len(combined),
        },
        "years": years,
        "genre_count": int(
            clean["genres"].str.split("|").explode().dropna().str.strip().nunique()
        ),
        "suspicious_budget": int(clean["suspicious_budget"].sum()),
        "max_ratio": float(financial["revenue_budget_ratio"].max()),
        "rho_revenue": float(
            financial["budget"].corr(financial["revenue"], method="spearman")
        ),
        "rho_ratio": float(
            financial["budget"].corr(
                financial["revenue_budget_ratio"], method="spearman"
            )
        ),
        "genres": {
            "n_genres": len(genres),
            "sample": int(genre_data["movie_id"].nunique()),
            "highest": str(highest["genre"]),
            "highest_median": float(highest["median"]),
            "lowest": str(lowest["genre"]),
            "lowest_median": float(lowest["median"]),
            "gap": float(highest["median"] - lowest["median"]),
        },
        "matrix_ratio": _matrix_benchmark(combined, "revenue_budget_ratio"),
        "matrix_revenue": _matrix_benchmark(combined, "revenue"),
    }
