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


def test_build():
    imdb = pd.DataFrame({
        "tconst": ["tt1", "tt2", "tt3"], "nconst": ["nm1"] * 3, "ordering": ["1", "4", "9"],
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
