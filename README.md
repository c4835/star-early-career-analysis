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

**Short version: the data mostly backs the idea, with one important twist.** Early hits
matter, but only when the hits are *the star's own*, not a franchise's.

![Hit rate, first 10 years vs after](charts/hit_rate_early_vs_late.png)

1. **Most stars had their best box office run in the first 10 years.** Al Pacino's hit rate
   fell from 71% to 29% after year 10, Robert De Niro's from 67% to 36%, and Tom Cruise's
   from 82% to 71%. Shah Rukh Khan held steady at 62%. Leonardo DiCaprio is the exception
   (50% early, 56% later).
2. **Later flops piled up, but audiences kept coming.** De Niro's flop rate more than doubled
   (17% to 38%) and Pacino's went from 0% to 29%. Yet the median IMDb votes per film,
   a rough measure of how many people watch and care, rose for De Niro (10k to 94k),
   Shah Rukh Khan (10k to 53k) and Cruise (104k to 357k).
3. **A flop rarely dented the next film.** After a late-career flop, the next film drew
   at least as many IMDb votes as the star's typical late film for Pacino (1.2x),
   De Niro (1.0x), Cruise (1.1x) and Shah Rukh Khan (2.2x). DiCaprio (0.7x) is the
   one dip.
4. **The early brand often stuck.** Pacino and De Niro were crime-film actors early and
   stayed that way; Bachchan's "angry young man" action brand held at the same 49% share
   across 50 years. Cruise and Shah Rukh Khan moved from comedy and romance into action.
   ![Genre brand](charts/genre_brand.png)
5. **The twist: Taylor Lautner had the best early hit rate of anyone (80%).** But four of
   his five early films were *Twilight* sequels, where the franchise was the draw. Once
   it ended, so did the hits. Hayden Christensen (*Star Wars*) shows the same pattern.
   So early success protects a career when audiences come for the actor, not when they
   come for the series.

![Career timelines](charts/career_timelines.png)

**Gaps to keep in mind.** Budgets are missing for most 1970s Bollywood films, so Amitabh
Bachchan's early hit rate (and Kumar Gaurav's and Rahul Roy's entirely) can't be measured.
Robert Pattinson's post-*Twilight* films mostly lack figures too. Those cells are left blank
rather than guessed.

## The dataset

`data/processed/star_films.csv` has one row per star per film: **724 rows** (624 for the seven stars, 100 for the comparison group), 26 columns. About 410 films have box office figures; the rest carry IMDb ratings only.

| Column | Description |
|---|---|
| `star`, `group`, `industry` | Who, whether they're a study star or comparison actor, Bollywood or Hollywood |
| `film`, `tconst`, `release_year` | Film title, IMDb id, year |
| `star_age`, `career_year`, `career_phase` | Age at release, years since debut, `early` (first 10 years) or `late` |
| `role_type` | `lead`, `supporting`, `minor` or `cameo/self`, from IMDb billing order |
| `genres`, `primary_genre`, `director`, `runtime_min` | From IMDb (IMDb lists genres alphabetically, so `primary_genre` is just the first) |
| `budget_usd`, `worldwide_gross_usd` | Nominal US dollars, where the source reported dollars |
| `budget_adj_usd`, `gross_adj_usd`, `roi` | Inflation-adjusted to 2024 US dollars |
| `verdict` | `hit` (gross at least 2.5x budget), `average`, `flop` (under 1x) or `unknown`. Films that earned under 10% of budget, usually streaming releases like *The Irishman*, count as `unknown` |
| `imdb_rating`, `imdb_votes` | From IMDb |
| `franchise`, `collection` | Whether the film is part of a film series (Wikipedia category, or TMDB collection if fetched) |
| `financial_source`, `data_quality` | Where the money figures came from and how far to trust them |

### Sources

- **[IMDb non-commercial datasets](https://developer.imdb.com/non-commercial-datasets/)**: filmographies, ratings, votes, genres, directors.
- **Wikipedia film infoboxes**: budget, worldwide gross and film-series membership for every film. Hollywood figures mostly cite Box Office Mojo or The Numbers. Indian box office isn't centrally audited, so Bollywood rows are flagged `data_quality = low`.
- **[TMDB API](https://developer.themoviedb.org/)** (optional): fills budget/revenue gaps if you set `TMDB_API_KEY`. This product uses the TMDB API but is not endorsed or certified by TMDB.
- **[World Bank CPI](https://data.worldbank.org/indicator/FP.CPI.TOTL)** (US and India): inflation adjustment. Rupee figures are adjusted with India's CPI, then converted at the 2024 average rate.

## Run it yourself

```bash
pip install -r requirements.txt
export TMDB_API_KEY=your_key      # optional, free at https://www.themoviedb.org/settings/api
./run_pipeline.sh                 # downloads data, builds the CSV, draws the charts
jupyter notebook notebooks/analysis.ipynb
pytest tests                      # unit tests, no network needed
```

## Project layout

```
src/
  config.py            stars, comparison group, thresholds
  fetch_imdb.py        IMDb datasets -> filmographies
  fetch_wikipedia.py   budget, box office, film series from Wikipedia
  fetch_tmdb.py        optional TMDB top-up
  fetch_cpi.py         inflation data
  build_dataset.py     merge + derived columns -> data/processed/star_films.csv
  analyze.py           summary tables + charts
notebooks/analysis.ipynb
tests/test_pipeline.py
```

## Limitations

- Seven stars is a set of case studies, not a statistical sample.
- Film matching to Wikipedia is automatic (title + year); a few films may be matched to the wrong page or missed. `wiki_title` is kept in the raw data so matches can be checked.
- Film-series detection relies on Wikipedia categories and misses some series.
- Bollywood box office figures are self-reported and differ between sources.
- IMDb votes favour recent and English-language films, understating older and Hindi films.
- Many older films have no published budget, so their verdict is `unknown`.
- "Hit" uses a 2.5x budget rule of thumb; studios' real break-even points vary.
