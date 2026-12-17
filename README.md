# The DNA of a Successful Movie

**Data Visualisation Final Project — Explorable Explanation — 2026**
**Authors:** Alua Ilyassova(828351) and Aidana Auyeszhanova(828841)

## Central research question

**What really makes a movie successful?**

The project shows that the answer depends on how success is defined: commercial scale, financial efficiency and audience appreciation capture different aspects of a movie's performance, and they overlap only partly.

## Overview

This interactive explorable explanation combines four guided chapters, a short conclusion and a methodology section in one Streamlit application that runs locally in a browser. All charts are built in Python with Plotly.

| # | Part | Question |
|---|---|---|
| 1 | Success Showdown and bump chart | Does the highest-grossing movie deserve to be called the most successful? |
| 2 | Budget scatter plot | Does money buy success? |
| 3 | Genre raincloud plot | Which genres do audiences love? |
| 4 | Success Matrix (with an optional category-transition Sankey) | Do audiences and the box office agree? |
| 5 | Conclusion and methodology | What have we learned, and how reliable is it? |

## Individual contributions

**Alua Ilyassova:** Data preparation and shared analytical datasets; audience rating, genre, runtime and popularity analysis; Chapters 03 and 04; application integration, visual identity, navigation, conclusion and methodology implementation.

**Aidana Auyeszhanova:** Commercial data analysis; budget and revenue distributions, budget categories, genre-level financial analysis and correlations; Chapters 01 and 02, including interactive movie rankings and the budget–revenue visualisation.

Both authors contributed to the interpretation of the findings and the final presentation.

## How to run the project

Open a terminal in the project root (the folder that contains `app.py`).

**Python version:** Python 3.12 or 3.13 is recommended (Python 3.13 was used during development).

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS (Terminal)

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the local address printed in the terminal (usually `http://localhost:8501`). The processed datasets are included, so the notebooks do not have to be run first. If Streamlit asks for an email address on its first launch, press Enter to skip. Press Ctrl+C in the terminal to stop the server. All file paths in the project are relative; no absolute local paths are used.

### Dependencies

`requirements.txt` lists version ranges so that pip can choose mutually compatible releases. Use `python -m pip freeze` to record the exact versions that were installed.

| Package | Constraint | Used for |
|---|---|---|
| streamlit | ≥ 1.52, < 2 | Web application (1.52 or newer is needed for the `width="stretch"` argument) |
| plotly | ≥ 6.0, < 8 | All interactive charts |
| pandas | ≥ 2.2, < 4 | Data handling |
| numpy | ≥ 2.0, < 3 | Numerical operations |
| scipy | ≥ 1.14, < 2 | Gaussian kernel density estimate in the raincloud plot |
| matplotlib, seaborn | ≥ 3.9 / ≥ 0.13.2 | Static charts in the notebooks |
| jupyter, ipykernel | ≥ 1.1 / ≥ 6.29 | Running the notebooks |

## Project structure

```text
The_DNA_of_a_Successful_Movie/
├── app.py                      # Streamlit entry point (introduction, layout, navigation)
├── requirements.txt
├── README.md
├── .streamlit/config.toml
├── styles/main.css             # Black / red / gold visual identity
├── assets/
│   ├── hero.jpeg
│   └── posters/                # Two local posters and image credits
├── sections/
│   ├── commercial.py           # Chapters 01 and 02
│   ├── audience.py             # Chapters 03 and 04
│   ├── baseline.py             # Headline statistics computed from the default samples
│   ├── conclusion.py
│   ├── methodology.py
│   └── common.py               # Shared helpers (money format, genre filter, followed movie)
├── data/
│   ├── raw/movies_raw.csv      # Original dataset, unchanged
│   └── processed/
│       ├── movies_clean.csv
│       ├── movies_financial.csv
│       ├── movies_audience.csv
│       ├── movies_combined.csv
│       └── movies_audience_genres.csv
└── notebooks/
    ├── 01_data_cleaning.ipynb
    ├── 02_commercial_success.ipynb
    └── 03_audience_success.ipynb
```

## Visualisations and interactions

1. **Success Showdown and bump chart (Chapter 01).** Two posters invite a first pick (*Avengers: Endgame* versus *Get Out*), then a radio control compares them under four definitions of success. The explanation states under how many definitions each film leads. *Avengers: Endgame* leads under three (revenue, gross surplus, audience rating) and *Get Out* under revenue-to-budget ratio, so changing the definition can change the winner. The bump chart follows the top ten movies selected by a reference metric across all four definitions. *Interactions:* reference metric, highlighted movie, genre, release years, minimum votes. Ranks are positions within the ten selected movies, not across the whole dataset; hover shows each movie's rank in the full filtered set.
2. **Budget scatter plot (Chapter 02).** Production budget against box office revenue, revenue-to-budget ratio or gross surplus, with a reference line (revenue equals budget; a reference for reported figures, not a financial break-even point) and a median trend line computed over budget groups of roughly equal size. The movie the reader follows (picked in the Showdown or chosen in the bump chart) is marked with a star; nothing is marked until a movie is chosen. *Interactions:* outcome, genre, budget category and release years; the Spearman correlation and the share of movies above the line update with the filters.
3. **Genre raincloud plot (Chapter 03).** Boundary-reflected Gaussian density, exact quartiles and Tukey whiskers, and every film as a point. Gold marks the genre with the highest median among the selected genres. *Interactions:* up to five genres, release years, minimum votes (the sample is rebuilt from the cleaned dataset, so thresholds below the default 100 votes add films that are not in the default audience sample).
4. **Success Matrix (Chapter 04).** Four categories (Double Winners, Hidden Gems, Commercial Hits, Underperformers) from financial and audience thresholds, plus an independence benchmark for the disagreement rate. The movie followed in Chapter 01 is marked with a star, and the text names its category. *Interactions:* financial metric, genre, years, median or custom thresholds, full or focus view, examples per category. An optional Sankey diagram in a collapsed expander compares the classification under revenue and under revenue-to-budget ratio.
5. **Conclusion and methodology.** Three findings and a short synthesis, followed by data source, preparation, samples, metrics and limitations. Headline numbers are calculated from the default samples, not from the chapter filters.

## Main findings

All values refer to the default analytical samples and median thresholds.

- **Budget and efficiency.** In the financial sample, the Spearman correlation between production budget and box office revenue is 0.698, while the correlation between budget and revenue-to-budget ratio is 0.075. Larger budgets are associated with higher revenue but not necessarily with greater efficiency. These are associations, not causal effects.
- **Genres.** In the default audience sample (at least 100 votes), Documentary has the highest median rating (7.24/10) and Horror the lowest (5.89/10) among 19 genres. The 1.35-point gap compares these two extremes; it is not a typical difference between genres.
- **Audience and box office.** In the combined sample, audience rating and revenue-to-budget ratio fall on opposite sides of their median thresholds for 39.4% of movies, against about 50.0% expected if the two dimensions were statistically independent: they are positively associated but not interchangeable. With absolute revenue, 43.4% of movies are classified in disagreement (about 50.0% expected under independence). In the optional Sankey, 21.3% of the 3,731 movies change category when switching between the two financial metrics.

The independence benchmark is computed from the marginal shares of the sample: P(disagreement) = P(high financial) × P(low audience) + P(low financial) × P(high audience). It is a descriptive reference, not a significance test.

## Data sources and citation

- **Dataset:** TMDB Raw Movie Dataset (2010–2025) — 17,978 Records
- **Author:** Evan Christiawan, Binus University
- **Repository:** Zenodo, version v1
- **DOI:** https://doi.org/10.5281/zenodo.21920642
- **Record:** https://zenodo.org/records/21920642
- **Original data provider:** [The Movie Database (TMDB)](https://www.themoviedb.org/)
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Citation: Evan Christiawan. (2026). *TMDB Raw Movie Dataset (2010–2025) — 17,978 Records* [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.21920642

The original file is preserved unchanged in `data/raw/movies_raw.csv` (16 variables). The application uses this locally stored snapshot, not live API requests.

## Data cleaning and transformations

All steps are documented in `notebooks/01_data_cleaning.ipynb`:

1. Check duplicate movie identifiers and missing values.
2. Treat zero budget, revenue and runtime as missing information.
3. Convert release dates and extract year, month, month name and season.
4. Create budget and runtime categories.
5. Calculate revenue-to-budget ratio and gross surplus.
6. Flag budgets above $0 but below $1,000 (`suspicious_budget`).
7. Separate multi-valued genre labels.
8. Construct and validate the analytical samples.

About the `suspicious_budget` flag: it marks 35 records whose budget is between $1 and $875. Because the financial sample requires a budget of at least $1,000, these records are excluded from the financial and combined samples. The flag does not identify other potentially unreliable budgets above $1,000.

## Analytical samples

| Sample | Movies | Eligibility criteria | Used in |
|---|---:|---|---|
| Full cleaned dataset (`movies_clean.csv`) | 17,978 | All cleaned records | Overview figures; Chapter 03 (rebuilt) |
| Financial (`movies_financial.csv`) | 4,094 | Runtime ≥ 40 min; budget ≥ $1,000; revenue > $0 | Chapter 02 |
| Audience (`movies_audience.csv`) | 11,470 | Runtime ≥ 40 min; rating between 0 and 10; at least 100 votes | Chapter 03 (default; threshold adjustable) |
| Combined (`movies_combined.csv`) | 3,731 | Meets both the financial and the audience criteria | Chapters 01 and 04 |
| Audience genres (`movies_audience_genres.csv`) | 27,617 rows | One row per movie–genre pair for the 11,470 audience movies | Notebook 03 |

Chapter 03 rebuilds its sample from the cleaned dataset using the selected vote threshold. The inclusion thresholds are analytical choices, not universal definitions of a valid or successful movie. The Showdown applies an additional budget floor of $1M (and at least 10,000 votes) only when choosing its featured pair, so that a very small reported budget cannot distort the headline ratio; the bump chart does not apply this floor and keeps every movie in the combined sample that matches its filters.

## Metric definitions

- **Box office revenue:** reported revenue in US dollars.
- **Revenue-to-budget ratio:** reported revenue ÷ production budget. It is not actual return on investment.
- **Gross surplus:** reported revenue − production budget. It is not actual profit.
- **Audience rating:** average TMDB user rating (0–10).
- **Spearman correlation:** rank-based measure of monotonic association (−1 to +1).
- **Success categories:** Double Winners (above both thresholds), Hidden Gems (high rating, below-threshold financial result), Commercial Hits (high financial result, below-threshold rating), Underperformers (below both). They are relative analytical labels, not judgements of quality.

## Limitations

- Budget and revenue are missing for many movies, which creates potential selection bias; movies in the combined sample generally receive more votes than those in the audience sample.
- Some reported budgets and revenues may be incomplete or inaccurate. Because the revenue-to-budget ratio divides by the budget, unusually low reported budgets can produce extreme ratios (the largest in the financial sample is 559×). Such observations remain included when they meet the eligibility criteria; no movies are removed because of their ratio.
- TMDB ratings reflect participating users; vote thresholds change the sample composition.
- Genres overlap, so genre-level counts are not mutually exclusive.
- Financial values are not adjusted for inflation, and box office data may not reflect streaming releases. Marketing, distribution and studio revenue shares are not available.
- A minimum runtime does not guarantee that every record is a conventional feature film.
- Success categories depend on the chosen metrics and thresholds.
- Observed associations do not establish causation.

## Reproducing the analysis

Open the notebooks with the project virtual environment as the Jupyter kernel (`python -m jupyter notebook` or `lab`, then select the kernel). Run `01_data_cleaning.ipynb` first to regenerate the processed datasets, then `02_commercial_success.ipynb` and `03_audience_success.ipynb`. For each notebook, restart the kernel and run all cells in order. The notebooks find the data folder whether they are started from the project root or from `notebooks/`.
