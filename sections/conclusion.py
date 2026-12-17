import streamlit as st

from sections.baseline import compute_baseline


def show_conclusion():
    base = compute_baseline()
    sizes = base["sizes"]
    genres = base["genres"]
    ratio_bench = base["matrix_ratio"]
    revenue_bench = base["matrix_revenue"]

    st.markdown(
        '<div class="chapter-label" '
        'style="color:#F5C518;">'
        "THE FINAL ANSWER"
        "</div>",
        unsafe_allow_html=True,
    )

    st.header("Success has more than one definition.")

    st.caption(
        "These findings describe the default analytical samples and "
        "median thresholds, independently of any filters set in the "
        "chapters above."
    )

    st.divider()

    # Finding 1 — Money and efficiency

    col1, col2 = st.columns([1, 3])

    with col1:
        st.markdown(
            '<div class="finding-number" '
            f'style="color:#E50914;">{base["rho_revenue"]:.3f}</div>'
            '<div class="finding-label">'
            "Spearman correlation"
            "</div>",
            unsafe_allow_html=True,
        )

    with col2:
        st.subheader("Money matters — but not always.")

        st.markdown(
            f"Larger budgets are associated with higher box office revenue "
            f"(ρ = {base['rho_revenue']:.3f}) but only weakly with "
            f"revenue-to-budget ratio (ρ = {base['rho_ratio']:.3f}). "
            f"These are associations, not causal effects."
        )

        st.caption(f"Financial sample · {sizes['financial']:,} movies")

    st.divider()

    # Finding 2 — Genre

    col3, col4 = st.columns([1, 3])

    with col3:
        st.markdown(
            '<div class="finding-number" '
            f'style="color:#F5C518;">{genres["gap"]:.2f}</div>'
            '<div class="finding-label">'
            "Highest − lowest genre median"
            "</div>",
            unsafe_allow_html=True,
        )

    with col4:
        st.subheader("Genre matters to audiences.")

        st.markdown(
            f"Among the {genres['n_genres']} genres, {genres['highest']} has the highest "
            f"median rating ({genres['highest_median']:.2f}/10) and {genres['lowest']} the "
            f"lowest ({genres['lowest_median']:.2f}/10). The "
            f"{genres['gap']:.2f}-point gap compares these two extremes; it is not "
            f"a typical difference between genres, and ratings within every genre "
            f"are widely spread."
        )

        st.caption(
            f"Audience sample · {genres['sample']:,} movies · " f"at least {100} votes"
        )

    st.divider()

    # Finding 3 — Commercial success vs. audience appreciation

    col5, col6 = st.columns([1, 3])

    with col5:
        st.markdown(
            '<div class="finding-number" '
            f'style="color:#A78BFA;">{ratio_bench["observed"]:.1f}%</div>'
            '<div class="finding-label">'
            "Success disagreement"
            "</div>",
            unsafe_allow_html=True,
        )

    with col6:
        st.subheader(
            "Audiences and the box office " "are related, but not interchangeable."
        )

        st.markdown(
            f"For {ratio_bench['observed']:.1f}% of movies, audience rating and "
            f"revenue-to-budget ratio fall on opposite sides of their median "
            f"thresholds. If the two were statistically independent, the same "
            f"splits would give about {ratio_bench['expected']:.1f}%, so the "
            f"dimensions are positively associated, yet far from identical.\n\n"
            f"Using absolute box office revenue instead, the observed disagreement is "
            f"{revenue_bench['observed']:.1f}% against {revenue_bench['expected']:.1f}% "
            f"expected under independence: the definition of commercial success "
            f"changes how movies are classified."
        )

        st.caption(
            f"Combined sample · {sizes['combined']:,} movies · "
            f"Median-based thresholds"
        )

    st.divider()

    # Final statement

    st.markdown(
        """
<div class="final-statement">
    <div class="final-statement-title">
        A successful movie is not defined by a single number.
    </div>
    <div class="conclusion-description">
        Movie success is multidimensional. Commercial scale,
        financial efficiency and audience appreciation capture
        different aspects of a movie's performance, and they
        overlap only partly.
        <br><br>
        Understanding success requires considering these
        dimensions together, while recognizing the limitations
        of the available data.
    </div>
</div>
""",
        unsafe_allow_html=True,
    )
