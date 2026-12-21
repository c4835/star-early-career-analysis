# Does early-career success make a star for life?

Amitabh Bachchan, Shah Rukh Khan, Robert De Niro, Al Pacino, Leonardo DiCaprio, Tom Cruise
and Robert Pattinson all had late-career flops, yet none of them stopped being a star.
This project tests one idea with data:

> **A star's first 10 years (consistent hits, quality work and a clear genre "brand")
> set up a stardom that later flops could not undo.**

## What's inside

| Measure | How it's calculated |
|---|---|
| Hit rate, early vs late | Share of films whose inflation-adjusted worldwide gross is at least 2.5x budget |
| Quality | Average IMDb rating, early vs late |
| Audience pull | Median IMDb votes per film |
| Genre brand | Share of films in the star's most common genre |
| Flop resilience | After a late-career flop, the next film's IMDb votes vs the star's late-career median |

A **comparison group** of actors with strong starts whose stardom faded (Kumar Gaurav,
Rahul Roy, Hayden Christensen, Taylor Lautner) guards against survivorship bias: if they
had early hit rates as good as the legends, early hits alone can't be the whole story.

## Findings

_Coming once the full dataset is built. Charts land in [`charts/`](charts/)._

## The dataset

`data/processed/star_films.csv` has one row per star per film (about 550 to 650 rows):

| Column | Description |
|---|---|
| `star`, `group`, `industry` | Who, whether they're a study star or comparison actor, Bollywood or Hollywood |
| `film`, `tconst`, `release_year` | Film title, IMDb id, year |
| `star_age`, `career_year`, `career_phase` | Age at release, years since debut, `early` (first 10 years) or `late` |
| `role_type` | `lead`, `supporting`, `minor` or `cameo/self`, from IMDb billing order |
| `genres`, `primary_genre`, `director`, `runtime_min` | From IMDb |
| `budget_usd`, `worldwide_gross_usd` | Nominal, from TMDB (Hollywood) |
| `budget_adj_usd`, `gross_adj_usd`, `roi` | Inflation-adjusted to 2024 US dollars |
| `verdict` | `hit`, `average`, `flop` or `unknown` |
| `imdb_rating`, `imdb_votes` | From IMDb |
| `franchise`, `collection` | Whether the film belongs to a TMDB collection, and which |
| `financial_source`, `data_quality` | Where the money figures came from and how far to trust them |

### Sources

- **[IMDb non-commercial datasets](https://developer.imdb.com/non-commercial-datasets/)**: filmographies, ratings, votes, genres, directors.
- **[TMDB API](https://developer.themoviedb.org/)**: budget, revenue, franchise. This product uses the TMDB API but is not endorsed or certified by TMDB.
- **Wikipedia film infoboxes**: Bollywood budget and box office in rupees. Indian box office isn't centrally audited, so these rows are flagged `data_quality = low`.
- **[World Bank CPI](https://data.worldbank.org/indicator/FP.CPI.TOTL)** (US and India): inflation adjustment. Rupee figures are adjusted with India's CPI, then converted at the 2024 average rate.

## Run it yourself

```bash
pip install -r requirements.txt
export TMDB_API_KEY=your_key      # free at https://www.themoviedb.org/settings/api
./run_pipeline.sh                 # downloads data, builds the CSV, draws the charts
jupyter notebook notebooks/analysis.ipynb
pytest tests                      # unit tests, no network needed
```

## Project layout

```
src/
  config.py            stars, comparison group, thresholds
  fetch_imdb.py        IMDb datasets -> filmographies
  fetch_tmdb.py        budgets, revenue, franchises
  fetch_wikipedia.py   Bollywood box office from Wikipedia
  fetch_cpi.py         inflation data
  build_dataset.py     merge + derived columns -> data/processed/star_films.csv
  analyze.py           summary tables + charts
notebooks/analysis.ipynb
tests/test_pipeline.py
```

## Limitations

- Seven stars is a set of case studies, not a statistical sample.
- Bollywood box office figures are self-reported and differ between sources.
- IMDb votes favour recent and English-language films, understating older and Hindi films.
- Many older films have no published budget, so their verdict is `unknown`.
- "Hit" uses a 2.5x budget rule of thumb; studios' real break-even points vary.
