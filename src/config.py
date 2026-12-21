"""Project configuration: which stars to study and how to define the measures."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "charts"

# The seven stars in the study. IMDb ids are checked against name.basics at build time,
# so a wrong id fails loudly instead of silently pulling the wrong person.
STARS = [
    {"name": "Amitabh Bachchan", "imdb_id": "nm0000821", "industry": "Bollywood"},
    {"name": "Shah Rukh Khan", "imdb_id": "nm0451321", "industry": "Bollywood"},
    {"name": "Robert De Niro", "imdb_id": "nm0000134", "industry": "Hollywood"},
    {"name": "Al Pacino", "imdb_id": "nm0000199", "industry": "Hollywood"},
    {"name": "Leonardo DiCaprio", "imdb_id": "nm0000138", "industry": "Hollywood"},
    {"name": "Tom Cruise", "imdb_id": "nm0000129", "industry": "Hollywood"},
    {"name": "Robert Pattinson", "imdb_id": "nm1500155", "industry": "Hollywood"},
]

# Comparison group to address survivorship bias: actors with a strong start whose
# stardom did not last. Resolved by name (+ birth year) from IMDb name.basics.
COMPARISON = [
    {"name": "Kumar Gaurav", "birth_year": 1956, "industry": "Bollywood"},
    {"name": "Rahul Roy", "birth_year": 1968, "industry": "Bollywood"},
    {"name": "Hayden Christensen", "birth_year": 1981, "industry": "Hollywood"},
    {"name": "Taylor Lautner", "birth_year": 1992, "industry": "Hollywood"},
]

EARLY_CAREER_YEARS = 10          # career years 0..9 count as "early"
CPI_BASE_YEAR = 2024             # inflation-adjust grosses to this year's money
# Rupees per US dollar, 2024 annual average (RBI reference rate, about 83.7). Used only to
# put inflation-adjusted Bollywood figures on the same scale as Hollywood ones.
USD_INR_BASE = 83.7
TITLE_TYPES = {"movie"}          # feature films only (no TV, shorts, video games)
ACTING_CATEGORIES = {"actor", "actress", "self"}

# Verdict from worldwide gross / budget. A common rule of thumb is that a film needs
# roughly 2-2.5x its budget at the box office to break even after marketing and
# exhibitor cuts.
HIT_MULTIPLE = 2.5
FLOP_MULTIPLE = 1.0
