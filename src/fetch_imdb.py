"""Download IMDb's official non-commercial datasets and extract each star's filmography.

Source: https://developer.imdb.com/non-commercial-datasets/ (personal, non-commercial use).
Files are large (title.principals is several GB uncompressed), so they are streamed in
chunks and filtered down to the people we care about.
"""
import shutil
from pathlib import Path

import pandas as pd
import requests

from config import ACTING_CATEGORIES, COMPARISON, RAW, STARS, TITLE_TYPES

BASE = "https://datasets.imdbws.com/"
FILES = ["name.basics", "title.basics", "title.principals", "title.ratings", "title.crew"]
READ = dict(sep="\t", na_values="\\N", quoting=3, dtype=str)


def download(name: str) -> Path:
    path = RAW / f"{name}.tsv.gz"
    if path.exists():
        return path
    RAW.mkdir(parents=True, exist_ok=True)
    print(f"downloading {name} ...")
    with requests.get(BASE + path.name, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            shutil.copyfileobj(r.raw, f)
    return path


def resolve_people(names_path: Path) -> pd.DataFrame:
    """Return one row per person in the study with their IMDb id, verified against IMDb."""
    want_ids = {s["imdb_id"] for s in STARS}
    want_names = {c["name"] for c in COMPARISON}
    hits = []
    for chunk in pd.read_csv(names_path, chunksize=1_000_000, **READ):
        hits.append(chunk[chunk.nconst.isin(want_ids) | chunk.primaryName.isin(want_names)])
    people = pd.concat(hits)

    rows = []
    for s in STARS:
        match = people[people.nconst == s["imdb_id"]]
        if match.empty or match.primaryName.iloc[0] != s["name"]:
            found = None if match.empty else match.primaryName.iloc[0]
            raise ValueError(f"IMDb id {s['imdb_id']} is {found!r}, expected {s['name']!r}")
        rows.append({**s, "group": "star", "birth_year": match.birthYear.iloc[0]})
    for c in COMPARISON:
        match = people[(people.primaryName == c["name"]) & (people.birthYear == str(c["birth_year"]))]
        match = match[match.primaryProfession.fillna("").str.contains("actor|actress")]
        if len(match) != 1:
            print(f"warning: {len(match)} IMDb matches for {c['name']} ({c['birth_year']}), skipping")
            continue
        rows.append({**c, "imdb_id": match.nconst.iloc[0], "group": "comparison"})
    return pd.DataFrame(rows)


def filmographies(people: pd.DataFrame) -> pd.DataFrame:
    ids = set(people.imdb_id)
    credits = []
    for chunk in pd.read_csv(download("title.principals"), chunksize=2_000_000, **READ):
        chunk = chunk[chunk.nconst.isin(ids) & chunk.category.isin(ACTING_CATEGORIES)]
        credits.append(chunk[["tconst", "nconst", "ordering", "category", "characters"]])
    credits = pd.concat(credits)
    tconsts = set(credits.tconst)

    titles = pd.concat(
        c[c.tconst.isin(tconsts)] for c in pd.read_csv(download("title.basics"), chunksize=2_000_000, **READ)
    )
    titles = titles[titles.titleType.isin(TITLE_TYPES) & (titles.isAdult != "1")]
    ratings = pd.concat(
        c[c.tconst.isin(tconsts)] for c in pd.read_csv(download("title.ratings"), chunksize=2_000_000, **READ)
    )
    crew = pd.concat(
        c[c.tconst.isin(tconsts)] for c in pd.read_csv(download("title.crew"), chunksize=2_000_000, **READ)
    )

    # Director ids -> names
    director_ids = set(crew.directors.dropna().str.split(",").explode())
    names = pd.concat(
        c[c.nconst.isin(director_ids)][["nconst", "primaryName"]]
        for c in pd.read_csv(download("name.basics"), chunksize=1_000_000, **READ)
    ).set_index("nconst").primaryName
    crew["director"] = crew.directors.fillna("").map(
        lambda d: ", ".join(names.get(i, i) for i in d.split(",") if i)
    )

    df = (
        credits.merge(people[["imdb_id", "name", "industry", "group", "birth_year"]],
                      left_on="nconst", right_on="imdb_id")
        .merge(titles[["tconst", "primaryTitle", "originalTitle", "startYear", "runtimeMinutes", "genres"]], on="tconst")
        .merge(ratings, on="tconst", how="left")
        .merge(crew[["tconst", "director"]], on="tconst", how="left")
    )
    return df.rename(columns={
        "name": "star", "primaryTitle": "film", "startYear": "release_year",
        "runtimeMinutes": "runtime_min", "averageRating": "imdb_rating", "numVotes": "imdb_votes",
    })


def main():
    people = resolve_people(download("name.basics"))
    df = filmographies(people)
    out = RAW / "imdb_filmographies.csv"
    df.to_csv(out, index=False)
    print(f"wrote {len(df)} credits for {df.star.nunique()} people -> {out}")


if __name__ == "__main__":
    main()
