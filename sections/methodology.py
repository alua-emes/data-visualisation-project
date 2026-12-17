import pandas as pd
import streamlit as st

from sections.baseline import compute_baseline
from sections.common import escape_dollars


def show_methodology():

    st.markdown(
        '<div class="chapter-label" '
        'style="color:#F5C518;">'
        "BEHIND THE DATA"
        "</div>",
        unsafe_allow_html=True,
    )

    st.header("How did we get here?")

    st.markdown("""
        Every visualization tells a story about
        the data behind it.

        This section explains how our movie dataset
        was prepared, how the analytical samples
        were constructed, and which limitations
        should be considered when interpreting
        our findings.
        """)

    show_data_documentation()


def show_data_documentation():

    base = compute_baseline()
    sizes = base["sizes"]

    st.divider()

    with st.expander("01 — Data Source"):

        st.markdown(f"""
            ### TMDB Movie Dataset

            The original dataset contains {sizes['clean']:,}
            movie records released between {base['years'][0]}
            and {base['years'][1]}, with 16 original variables.

            The dataset includes:

            - Movie titles and identifiers.
            - Release dates and genres.
            - Production budgets.
            - Box office revenues.
            - Runtime.
            - Audience ratings and vote counts.
            - Popularity scores.

            The information originates from
            The Movie Database (TMDB).
            """)

        st.markdown("[The Movie Database](https://www.themoviedb.org/)")

        st.markdown("""
            **Dataset author:** Evan Christiawan,
            Binus University (2026).

            **Repository:** Zenodo · Version v1

            **DOI:** [10.5281/zenodo.21920642](
            https://doi.org/10.5281/zenodo.21920642)

            **License:** [CC BY 4.0](
            https://creativecommons.org/licenses/by/4.0/)
            """)

        st.markdown(
            "[Original dataset on Zenodo]" "(https://zenodo.org/records/21920642)"
        )

        st.caption(
            "The project uses a locally stored "
            "dataset snapshot, not live API requests."
        )

    with st.expander("02 — Data Preparation"):

        st.markdown(escape_dollars("""
            The original CSV file was preserved
            unchanged.

            The preparation process included:

            1. Checking duplicate movie identifiers
               and missing values.

            2. Treating zero budget, revenue and
               runtime values as missing information.

            3. Converting release dates and
               extracting temporal features.

            4. Creating budget and runtime categories.

            5. Calculating revenue-to-budget ratio
               and gross surplus.

            6. Flagging budgets above $0 but below $1,000
               (`suspicious_budget`; see section 03).

            7. Separating multi-valued genre labels.

            8. Constructing and validating
               analytical samples.

            All transformations are documented in
            `01_data_cleaning.ipynb`.
            """))

    with st.expander("03 — Analytical Samples"):

        samples = pd.DataFrame(
            {
                "Sample": [
                    "Full cleaned dataset",
                    "Financial sample",
                    "Audience sample",
                    "Combined sample",
                ],
                "Movies": [
                    f"{sizes['clean']:,}",
                    f"{sizes['financial']:,}",
                    f"{sizes['audience']:,}",
                    f"{sizes['combined']:,}",
                ],
                "Eligibility criteria": [
                    "All cleaned records; zero budget, revenue "
                    "and runtime treated as missing",
                    "Runtime ≥ 40 min; budget ≥ $1,000; " "revenue > $0",
                    "Runtime ≥ 40 min; rating between 0 and 10; "
                    "at least 100 votes (default)",
                    "Meets both the financial and the " "audience criteria",
                ],
                "Used in": [
                    "Overview figures; Chapter 03 (rebuilt)",
                    "Chapter 02",
                    "Chapter 03 (default; threshold adjustable)",
                    "Chapters 01 and 04",
                ],
            }
        )

        st.dataframe(samples, hide_index=True, width="stretch")

        st.markdown(escape_dollars(f"""
            - **Budget:** only budgets of at least $1,000 enter
              the financial sample. Zero budgets count as missing.
            - **Revenue:** revenue must be greater than $0.
            - **Minimum votes:** the audience sample requires at
              least 100 votes by default. Chapter 03 rebuilds its
              sample from the full cleaned dataset using the
              selected threshold, so lower thresholds add movies
              that are not part of the default audience sample.

            The `suspicious_budget` flag marks budgets above $0 but
            below $1,000 ({base['suspicious_budget']} records in the cleaned
            dataset). Because of the $1,000 budget criterion, these
            records are excluded from the financial and combined
            samples. The flag does not identify other potentially
            unreliable budgets above $1,000.

            The inclusion thresholds are analytical choices rather
            than universal definitions of a valid or successful
            movie. The original raw data file was not modified.
            """))

    with st.expander("04 — Understanding the Metrics"):

        st.markdown("""
            ### Box Office Revenue

            Reported box office revenue in US dollars.

            ### Revenue-to-Budget Ratio

            Reported revenue divided by the
            production budget.
            """)

        st.latex(
            r"\text{Revenue-to-budget ratio}" r"=\frac{\text{Revenue}}{\text{Budget}}"
        )

        st.markdown("""
            This ratio describes reported box office
            revenue relative to production cost.

            It does not represent actual return
            on investment (ROI).

            ### Gross Surplus

            Reported revenue minus production budget.
            """)

        st.latex(r"\text{Gross surplus}" r"=\text{Revenue}-\text{Budget}")

        st.markdown("""
            Gross surplus does not represent actual
            net profit.

            ### Audience Rating

            The average TMDB user rating on
            a scale from 0 to 10.

            ### Spearman Correlation

            A rank-based measure of monotonic
            association between two variables.

            Correlation values range from -1 to +1.

            ### Success Matrix

            Movies are classified according to
            financial and audience rating thresholds.

            Median-based thresholds describe
            relative performance within the
            selected sample.

            The categories are analytical labels,
            not absolute judgments of movie quality.
            """)

    with st.expander("05 — Limitations"):

        st.markdown("""
            **Missing financial information**

            Budget and revenue values are unavailable
            for many movies. The financial sample
            therefore represents only a subset of
            the original dataset.

            **Selection bias**

            Movies in the combined sample generally
            receive more votes than movies in the
            audience sample. The results may not
            generalize to all movies.

            **Audience representation**

            TMDB ratings reflect participating
            platform users rather than all viewers.

            **Financial interpretation**

            Marketing costs, distribution expenses,
            studio revenue shares and other income
            sources are not included.

            **Streaming releases**

            Reported box office revenue may not
            reflect the commercial performance
            of streaming releases.

            **Inflation**

            Financial values are not adjusted
            for inflation.

            **Low reported budgets and extreme ratios**

            Some reported budgets and revenues may
            be incomplete or inaccurate. Because the
            revenue-to-budget ratio divides by the
            budget, unusually low reported budgets can
            produce extreme ratios (the largest in the
            financial sample is
            __MAX_RATIO__×). These observations remain included
            when they satisfy the eligibility criteria
            and are not removed on the basis of their
            ratio.

            **Genre overlap**

            Movies can belong to multiple genres.
            Genre-level movie counts are therefore
            not mutually exclusive.

            **Runtime**

            The minimum runtime criterion does not
            guarantee that all records represent
            conventional feature-length movies.

            **Threshold sensitivity**

            Success classifications depend on the
            selected metrics and thresholds.

            **Correlation and causation**

            The analysis identifies associations,
            not causal effects.
            """.replace("__MAX_RATIO__", f"{base['max_ratio']:.0f}"))

    st.divider()

    st.caption(
        "The DNA of a Successful Movie · " "Data Visualization Final Project · 2026"
    )

    st.caption("Created by Alua Ilyassova " "and Aidana Auyeszhanova")
