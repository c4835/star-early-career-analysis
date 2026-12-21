"""Pull budget and box office for Bollywood films from Wikipedia film infoboxes.

Indian box office figures are not centrally audited, so every value from here is
flagged `data_quality = "low"` in the final dataset. Figures are kept in INR (crore)
and converted later, after inflation adjustment with India's CPI.
"""
import json
import re
import time

import pandas as pd
import requests

from config import RAW

API = "https://en.wikipedia.org/w/api.php"
CACHE = RAW / "wikipedia_cache.json"
HEADERS = {"User-Agent": "star-early-career-analysis/1.0 (portfolio research project)"}

UNITS = {"crore": 1e7, "cr": 1e7, "lakh": 1e5, "lakhs": 1e5, "million": 1e6, "billion": 1e9}


def parse_inr(text):
    """Turn an infobox value like 'est. ₹45–50 crore' or '{{INRConvert|45|c}}' into rupees.

    Ranges take the lower bound, to stay conservative.
    """
    if not text:
        return None
    m = re.search(r"\{\{\s*INR ?Convert\s*\|\s*([\d.,]+)[^|}]*\|?\s*(c|l|b|m)?", text, re.I)
    if m:
        unit = {"c": 1e7, "l": 1e5, "b": 1e9, "m": 1e6}.get((m.group(2) or "").lower(), 1)
        return float(m.group(1).replace(",", "")) * unit
    m = re.search(r"(?:₹|Rs\.?|INR)\s*([\d.,]+)\s*(?:[–\-]\s*[\d.,]+\s*)?(crore|cr|lakhs?|million|billion)?", text, re.I)
    if not m:
        return None
    value = float(m.group(1).replace(",", ""))
    return value * UNITS.get((m.group(2) or "").lower(), 1)


def infobox_field(wikitext, field):
    m = re.search(rf"^\s*\|\s*{field}\s*=\s*(.+)$", wikitext, re.M)
    return m.group(1).strip() if m else None


def find_page(session, film, year):
    """Try the usual article titles for a film, and check the year appears in the infobox."""
    for title in (f"{film} ({year} film)", f"{film} (film)", film):
        r = session.get(API, params={
            "action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
            "titles": title, "redirects": 1, "format": "json", "formatversion": 2,
        }, timeout=30).json()
        page = r["query"]["pages"][0]
        if page.get("missing"):
            continue
        text = page["revisions"][0]["slots"]["main"]["content"]
        if "{{Infobox film" in text and str(year) in (infobox_field(text, "released") or text[:3000]):
            return page["title"], text
    return None, None


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    films = pd.read_csv(RAW / "imdb_filmographies.csv", dtype=str)
    films = films[films.industry == "Bollywood"].drop_duplicates("tconst")

    session = requests.Session()
    session.headers.update(HEADERS)
    for i, row in enumerate(films.itertuples(), 1):
        if row.tconst in cache:
            continue
        title, text = find_page(session, row.film, row.release_year)
        cache[row.tconst] = {
            "wiki_title": title,
            "wiki_budget_inr": parse_inr(infobox_field(text, "budget")) if text else None,
            "wiki_gross_inr": parse_inr(infobox_field(text, "gross")) if text else None,
        }
        time.sleep(0.2)  # be polite
        if i % 25 == 0:
            CACHE.write_text(json.dumps(cache))
            print(f"{i}/{len(films)}")
    CACHE.write_text(json.dumps(cache))

    out = pd.DataFrame.from_dict(cache, orient="index").rename_axis("tconst").reset_index()
    out.to_csv(RAW / "wikipedia_boxoffice.csv", index=False)
    print(f"wrote Wikipedia data for {len(out)} films, {out.wiki_gross_inr.notna().sum()} with gross")


if __name__ == "__main__":
    main()
