"""Pull budget and box office for every film from its Wikipedia infobox.

Hollywood infoboxes mostly cite Box Office Mojo or The Numbers. Indian box office is not
centrally audited, so Bollywood figures are flagged `data_quality = "low"` later on.
Amounts keep their original currency (USD or INR) and are converted after inflation
adjustment with that country's CPI.
"""
import json
import re
import time

import pandas as pd
import requests

from config import RAW

API = "https://en.wikipedia.org/w/api.php"
CACHE = RAW / "wikipedia_cache.json"
PAGES = RAW / "wikipedia_pages_cache.json"   # raw wikitext, so parsing can be re-run offline
HEADERS = {"User-Agent": "star-early-career-analysis/1.0 (portfolio research project)"}

UNITS = {"crore": 1e7, "crores": 1e7, "cr": 1e7, "lakh": 1e5, "lakhs": 1e5, "million": 1e6, "billion": 1e9}
CONVERT_UNITS = {"c": 1e7, "l": 1e5, "b": 1e9, "m": 1e6}


def clean_wikitext(text):
    """Strip refs, comments and links, and turn currency templates into plain symbols."""
    t = re.sub(r"<!--.*?(-->|$)", "", text, flags=re.S)
    t = re.sub(r"<ref[^>]*/>|<ref.*?(</ref>|$)", "", t, flags=re.S)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)          # [[a|b]] -> b
    t = t.replace("&nbsp;", " ")
    t = re.sub(r"\{\{\s*INR ?Convert\s*\|\s*(\d[\d.,]*)\s*\|?\s*([clbm])?[^}]*\}\}",
               lambda m: f"₹{m.group(1)} {dict(c='crore', l='lakh', b='billion', m='million').get((m.group(2) or '').lower(), '')}",
               t, flags=re.I)
    t = re.sub(r"\{\{\s*(?:INR|Indian Rupee|₹)\s*\}\}", "₹", t, flags=re.I)
    t = re.sub(r"\{\{\s*(?:INR|Indian Rupee)\s*\|([^|}]*)[^}]*\}\}", r"₹\1", t, flags=re.I)
    t = re.sub(r"\{\{\s*(?:US\$|USD)\s*\|([^|}]*)[^}]*\}\}", r"$\1", t, flags=re.I)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)                                 # drop other templates
    return t


MONEY = re.compile(r"(₹|Rs\.?|INR|(?:US)?\$)\s*(\d[\d.,]*)\s*(?:(?:[–\-]|to)\s*(?:₹|Rs\.?|(?:US)?\$)?\s*[\d.,]+\s*)?(crores?|cr\b|lakhs?|million|billion)?", re.I)


def parse_money(text):
    """Turn an infobox value like 'est. ₹45–50 crore' or '$25 million' into (amount, currency).

    The first figure wins; ranges take the lower bound, to stay conservative.
    """
    if not text:
        return None, None
    m = MONEY.search(clean_wikitext(text))
    if not m:
        return None, None
    try:
        value = float(m.group(2).replace(",", "").rstrip("."))
    except ValueError:
        return None, None
    currency = "USD" if "$" in m.group(1) else "INR"
    return value * UNITS.get((m.group(3) or "").lower(), 1), currency


def parse_inr(text):
    amount, currency = parse_money(text)
    return amount if currency == "INR" else None


def infobox_field(wikitext, field):
    # A value can wrap onto following lines; it ends at the next "| param =" line or "}}".
    m = re.search(rf"^[ \t]*\|[ \t]*{field}[ \t]*=[ \t]*(.*?)(?=^[ \t]*\||^[ \t]*\}}\}}|\Z)",
                  wikitext or "", re.M | re.S)
    value = " ".join(m.group(1).split()) if m else ""
    return value or None


def in_film_series(wikitext):
    """Wikipedia puts sequels and franchise entries in a '... film series' category or navbox."""
    return bool(re.search(r"\[\[Category:[^\]]*film series|\{\{[^}]*film series", wikitext or "", re.I))


def query_pages(session, titles):
    """Fetch wikitext for up to 50 titles in one request. Returns {requested title: (page title, text)}.

    Retries politely on HTTP 429/503, honouring Retry-After.
    """
    params = {
        "action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
        "titles": "|".join(titles), "redirects": 1, "format": "json", "formatversion": 2,
        "maxlag": 5,
    }
    for attempt in range(6):
        r = session.get(API, params=params, timeout=60)
        if r.status_code in (429, 503) or "maxlag" in r.text[:200]:
            wait = int(r.headers.get("Retry-After", 0)) or 10 * 2 ** attempt
            print(f"rate limited, waiting {wait}s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        data = r.json()["query"]
        break
    else:
        raise RuntimeError("Wikipedia kept rate limiting; try again later")

    # Follow title normalisation and redirects back to what we asked for.
    alias = {t: t for t in titles}
    for step in ("normalized", "redirects"):
        hops = {x["from"]: x["to"] for x in data.get(step, [])}
        alias = {k: hops.get(v, v) for k, v in alias.items()}
    pages = {p["title"]: p for p in data["pages"] if not p.get("missing") and "revisions" in p}
    out = {}
    for asked, final in alias.items():
        if final in pages:
            out[asked] = (final, pages[final]["revisions"][0]["slots"]["main"]["content"])
    return out


def is_film_page(text, year):
    released = infobox_field(text, "released") or ""
    return "{{Infobox film" in text and (str(year) in released or str(year) in text[:3000])


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    films = pd.read_csv(RAW / "imdb_filmographies.csv", dtype=str)
    films = films.drop_duplicates("tconst")
    todo = films[~films.tconst.isin(cache)]

    session = requests.Session()
    session.headers.update(HEADERS)
    found = {k: tuple(v) for k, v in json.loads(PAGES.read_text()).items()} if PAGES.exists() else {}
    patterns = ["{film} ({year} film)", "{film} (film)", "{film}"]
    for pattern in patterns:
        pending = todo[~todo.tconst.isin(found)]
        asks = {pattern.format(film=r.film, year=r.release_year): r for r in pending.itertuples()}
        keys = list(asks)
        for i in range(0, len(keys), 50):
            for asked, (title, text) in query_pages(session, keys[i:i + 50]).items():
                row = asks[asked]
                if row.tconst not in found and is_film_page(text, row.release_year):
                    found[row.tconst] = (title, text)
            time.sleep(1)  # be polite
        PAGES.write_text(json.dumps(found))
        print(f"pattern {pattern!r}: {len(found)}/{len(todo)} films matched")

    for r in todo.itertuples():
        title, text = found.get(r.tconst, (None, None))
        budget, budget_cur = parse_money(infobox_field(text, "budget"))
        gross, gross_cur = parse_money(infobox_field(text, "gross"))
        cache[r.tconst] = {
            "wiki_title": title,
            "wiki_budget": budget, "wiki_budget_currency": budget_cur,
            "wiki_gross": gross, "wiki_gross_currency": gross_cur,
            "wiki_film_series": in_film_series(text),
        }
    CACHE.write_text(json.dumps(cache))

    out = pd.DataFrame.from_dict(cache, orient="index").rename_axis("tconst").reset_index()
    out.to_csv(RAW / "wikipedia_boxoffice.csv", index=False)
    print(f"wrote Wikipedia data for {len(out)} films, {out.wiki_gross.notna().sum()} with gross")


if __name__ == "__main__":
    main()
