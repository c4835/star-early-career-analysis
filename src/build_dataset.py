"""Merge IMDb, TMDB, Wikipedia and CPI data into one tidy film-level dataset.

Output: data/processed/star_films.csv, one row per (star, film).
"""
import numpy as np
import pandas as pd

from config import (CPI_BASE_YEAR, EARLY_CAREER_YEARS, FLOP_MULTIPLE, HIT_MULTIPLE,
                    PROCESSED, RAW, USD_INR_BASE)

COLUMNS = [
    "star", "group", "industry", "film", "tconst", "release_year", "star_age", "career_year",
    "career_phase", "role_type", "genres", "primary_genre", "director", "runtime_min",
    "budget_usd", "worldwide_gross_usd", "budget_adj_usd", "gross_adj_usd", "roi", "verdict",
    "imdb_rating", "imdb_votes", "franchise", "collection", "financial_source", "data_quality",
]


def role_type(row):
    chars = str(row.characters or "")
    if row.category == "self" or "Himself" in chars or "Herself" in chars:
        return "cameo/self"
    order = int(row.ordering)
    if order <= 3:   # top-3 billing: covers two- and three-hero films common in Bollywood
        return "lead"
    if order <= 5:
        return "supporting"
    return "minor"


def cpi_factor(cpi, country):
    """Multiplier that turns money from year Y into CPI_BASE_YEAR money."""
    series = cpi[cpi.country == country].set_index("year").cpi
    base_year = CPI_BASE_YEAR if CPI_BASE_YEAR in series.index else series.index.max()
    return series[base_year] / series


def verdict(gross, budget):
    if pd.isna(gross) or pd.isna(budget) or budget <= 0:
        return "unknown"
    multiple = gross / budget
    if multiple < 0.1:
        # Under 10% of budget back almost always means a streaming or token theatrical
        # release (e.g. The Irishman), not a box office test.
        return "unknown"
    if multiple >= HIT_MULTIPLE:
        return "hit"
    if multiple < FLOP_MULTIPLE:
        return "flop"
    return "average"


def build(imdb, tmdb, wiki, cpi):
    df = imdb.copy()
    for col in ["release_year", "birth_year", "imdb_votes", "runtime_min"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["imdb_rating"] = pd.to_numeric(df.imdb_rating, errors="coerce")
    df = df.dropna(subset=["release_year"])
    df["release_year"] = df.release_year.astype(int)

    if tmdb is not None:
        df = df.merge(tmdb, on="tconst", how="left")
    for col in ["budget_usd", "revenue_usd", "collection"]:
        if col not in df:
            df[col] = np.nan
    if wiki is not None:
        df = df.merge(wiki, on="tconst", how="left")
    for col in ["wiki_budget", "wiki_gross", "wiki_budget_currency", "wiki_gross_currency", "wiki_film_series"]:
        if col not in df:
            df[col] = np.nan

    # Career timing
    debut = df.groupby("star").release_year.transform("min")
    df["career_year"] = df.release_year - debut
    df["career_phase"] = np.where(df.career_year < EARLY_CAREER_YEARS, "early", "late")
    df["star_age"] = df.release_year - df.birth_year
    df["role_type"] = df.apply(role_type, axis=1)
    df["primary_genre"] = df.genres.fillna("").str.split(",").str[0].replace("", np.nan)
    df["franchise"] = df.collection.notna() | (df.wiki_film_series == True)  # noqa: E712

    # Money. Wikipedia first (any currency), TMDB (USD) as a fallback when it was fetched.
    # Each amount is inflation-adjusted with its own country's CPI; rupees are then
    # converted at the base-year exchange rate so every film is in base-year US dollars.
    us = df.release_year.map(cpi_factor(cpi, "USA"))
    india = df.release_year.map(cpi_factor(cpi, "IND")) / USD_INR_BASE

    def adjust(amount, currency):
        return np.where(currency == "INR", amount * india, np.where(currency == "USD", amount * us, np.nan))

    wiki_gross = adjust(df.wiki_gross.astype(float), df.wiki_gross_currency)
    wiki_budget = adjust(df.wiki_budget.astype(float), df.wiki_budget_currency)
    tmdb_gross = df.revenue_usd.astype(float) * us
    tmdb_budget = df.budget_usd.astype(float) * us

    has_wiki = ~np.isnan(wiki_gross)
    df["gross_adj_usd"] = np.where(has_wiki, wiki_gross, tmdb_gross)
    df["budget_adj_usd"] = np.where(~np.isnan(wiki_budget), wiki_budget, tmdb_budget)
    df["worldwide_gross_usd"] = np.where(df.wiki_gross_currency == "USD", df.wiki_gross, df.revenue_usd)
    df["budget_usd"] = np.where(df.wiki_budget_currency == "USD", df.wiki_budget, df.budget_usd)

    df["financial_source"] = np.select(
        [has_wiki, df.revenue_usd.notna()], ["wikipedia", "tmdb"], default="none")
    df["data_quality"] = np.select(
        [(df.financial_source != "none") & (df.industry == "Bollywood"),
         df.financial_source != "none", df.imdb_rating.notna()],
        ["low", "high", "ratings_only"], default="minimal")

    df["roi"] = df.gross_adj_usd / df.budget_adj_usd
    df["verdict"] = [verdict(g, b) for g, b in zip(df.gross_adj_usd, df.budget_adj_usd)]

    return (df[COLUMNS]
            .drop_duplicates(["star", "tconst"])
            .sort_values(["group", "star", "release_year"])
            .reset_index(drop=True))


def main():
    imdb = pd.read_csv(RAW / "imdb_filmographies.csv", dtype=str)
    tmdb_path = RAW / "tmdb_financials.csv"   # optional, only if fetch_tmdb.py was run
    tmdb = pd.read_csv(tmdb_path, dtype={"tconst": str}) if tmdb_path.exists() else None
    wiki_path = RAW / "wikipedia_boxoffice.csv"
    wiki = pd.read_csv(wiki_path, dtype={"tconst": str}) if wiki_path.exists() else None
    cpi = pd.read_csv(RAW / "cpi.csv")

    df = build(imdb, tmdb, wiki, cpi)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "star_films.csv", index=False)
    print(f"wrote {len(df)} rows x {len(df.columns)} columns -> {PROCESSED / 'star_films.csv'}")
    print(df.groupby("star").agg(films=("film", "size"), with_verdict=("verdict", lambda v: (v != "unknown").sum())))


if __name__ == "__main__":
    main()
