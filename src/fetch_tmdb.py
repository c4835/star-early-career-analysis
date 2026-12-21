"""Look up budget, revenue and franchise for each film via the TMDB API.

Needs a free API key (https://www.themoviedb.org/settings/api) in the TMDB_API_KEY
environment variable. Responses are cached in data/raw/tmdb_cache.json so reruns are cheap.
This product uses the TMDB API but is not endorsed or certified by TMDB.
"""
import json
import os
import time

import pandas as pd
import requests

from config import RAW

API = "https://api.themoviedb.org/3"
CACHE = RAW / "tmdb_cache.json"


def get(session, path, **params):
    for attempt in range(5):
        r = session.get(f"{API}{path}", params=params, timeout=30)
        if r.status_code == 429:
            time.sleep(2 ** attempt)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"TMDB rate limit kept failing for {path}")


def lookup(session, imdb_id):
    found = get(session, f"/find/{imdb_id}", external_source="imdb_id")["movie_results"]
    if not found:
        return {}
    m = get(session, f"/movie/{found[0]['id']}")
    return {
        "tmdb_id": m["id"],
        "budget_usd": m.get("budget") or None,       # TMDB uses 0 for unknown
        "revenue_usd": m.get("revenue") or None,
        "collection": (m.get("belongs_to_collection") or {}).get("name"),
        "original_language": m.get("original_language"),
    }


def main():
    key = os.environ.get("TMDB_API_KEY")
    if not key:
        raise SystemExit("Set TMDB_API_KEY first (free at themoviedb.org/settings/api)")
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    films = pd.read_csv(RAW / "imdb_filmographies.csv", dtype=str)

    session = requests.Session()
    # v4 read tokens are long JWTs sent as a bearer header; v3 keys go in the query string.
    if key.startswith("eyJ"):
        session.headers["Authorization"] = f"Bearer {key}"
    else:
        session.params = {"api_key": key}

    todo = [t for t in films.tconst.unique() if t not in cache]
    for i, tconst in enumerate(todo, 1):
        cache[tconst] = lookup(session, tconst)
        if i % 25 == 0:
            CACHE.write_text(json.dumps(cache))
            print(f"{i}/{len(todo)}")
    CACHE.write_text(json.dumps(cache))

    out = pd.DataFrame.from_dict(cache, orient="index").rename_axis("tconst").reset_index()
    out.to_csv(RAW / "tmdb_financials.csv", index=False)
    print(f"wrote TMDB data for {len(out)} films")


if __name__ == "__main__":
    main()
