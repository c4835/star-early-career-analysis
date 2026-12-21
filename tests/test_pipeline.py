"""Unit tests on tiny hand-made inputs (no network)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from build_dataset import build, verdict  # noqa: E402
from fetch_wikipedia import parse_inr  # noqa: E402


def test_parse_inr():
    assert parse_inr("₹45 crore") == 45e7
    assert parse_inr("est. ₹1,050–1,100 crore<ref>x</ref>") == 1050e7
    assert parse_inr("{{INRConvert|30|c}}") == 30e7
    assert parse_inr("Rs. 80 lakh") == 80e5
    assert parse_inr("unknown") is None


def test_verdict():
    assert verdict(300, 100) == "hit"
    assert verdict(150, 100) == "average"
    assert verdict(50, 100) == "flop"
    assert verdict(None, 100) == "unknown"
    assert verdict(1, 100) == "unknown"  # streaming / token release


def test_build():
    imdb = pd.DataFrame({
        "tconst": ["tt1", "tt2", "tt3"], "nconst": ["nm1"] * 3, "ordering": ["1", "5", "9"],
        "category": ["actor", "actor", "self"], "characters": ['["Vijay"]', '["Raj"]', '["Himself"]'],
        "imdb_id": ["nm1"] * 3, "star": ["A"] * 3, "industry": ["Hollywood"] * 3,
        "group": ["star"] * 3, "birth_year": ["1950"] * 3, "film": ["F1", "F2", "F3"],
        "originalTitle": ["F1", "F2", "F3"], "release_year": ["1970", "1979", "1985"],
        "runtime_min": ["120"] * 3, "genres": ["Crime,Drama", "Drama", "Documentary"],
        "imdb_rating": ["8.0", "7.0", "6.0"], "imdb_votes": ["1000", "500", "100"],
        "director": ["D"] * 3,
    })
    tmdb = pd.DataFrame({"tconst": ["tt1", "tt2"], "tmdb_id": [1, 2], "budget_usd": [10, 10],
                         "revenue_usd": [30, 5], "collection": ["Saga", None], "original_language": ["en", "en"]})
    cpi = pd.DataFrame({"country": ["USA"] * 3 + ["IND"] * 3, "year": [1970, 1979, 2024] * 2,
                        "cpi": [10, 20, 100] * 2})
    df = build(imdb, tmdb, None, cpi)
    assert list(df.career_year) == [0, 9, 15]
    assert list(df.career_phase) == ["early", "early", "late"]
    assert list(df.role_type) == ["lead", "supporting", "cameo/self"]
    assert list(df.verdict) == ["hit", "flop", "unknown"]
    assert df.gross_adj_usd[0] == 300  # 30 * (100 / 10)
    assert df.franchise.tolist() == [True, False, False]
    assert df.star_age[0] == 20


def test_parse_inr_edge_cases():
    assert parse_inr("₹, see below") is None
    assert parse_inr("₹12. crore") == 12e7


def test_build_wikipedia_inr():
    imdb = pd.DataFrame({
        "tconst": ["tt9"], "nconst": ["nm2"], "ordering": ["1"], "category": ["actor"],
        "characters": ['["Raj"]'], "imdb_id": ["nm2"], "star": ["B"], "industry": ["Bollywood"],
        "group": ["star"], "birth_year": ["1965"], "film": ["F"], "originalTitle": ["F"],
        "release_year": ["1995"], "runtime_min": ["180"], "genres": ["Romance"],
        "imdb_rating": ["8.0"], "imdb_votes": ["100"], "director": ["D"],
    })
    wiki = pd.DataFrame({"tconst": ["tt9"], "wiki_title": ["F"], "wiki_budget": [4e7],
                         "wiki_budget_currency": ["INR"], "wiki_gross": [1e9],
                         "wiki_gross_currency": ["INR"], "wiki_film_series": [True]})
    cpi = pd.DataFrame({"country": ["USA", "USA", "IND", "IND"], "year": [1995, 2024] * 2,
                        "cpi": [50, 100, 10, 100]})
    df = build(imdb, None, wiki, cpi)
    row = df.iloc[0]
    assert row.verdict == "hit"
    assert row.data_quality == "low"
    assert row.franchise
    assert abs(row.gross_adj_usd - 1e9 * 10 / 83.7) < 1
