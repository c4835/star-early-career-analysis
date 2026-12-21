"""Consumer price index for the US and India from the World Bank (indicator FP.CPI.TOTL)."""
import pandas as pd
import requests

from config import RAW

URL = "https://api.worldbank.org/v2/country/{country}/indicator/FP.CPI.TOTL"


def fetch(country):
    r = requests.get(URL.format(country=country), params={"format": "json", "per_page": 200}, timeout=30)
    r.raise_for_status()
    rows = r.json()[1]
    return pd.DataFrame(
        {"country": country, "year": int(x["date"]), "cpi": x["value"]} for x in rows if x["value"] is not None
    )


def main():
    df = pd.concat([fetch("USA"), fetch("IND")]).sort_values(["country", "year"])
    df.to_csv(RAW / "cpi.csv", index=False)
    print(f"wrote CPI for {df.country.nunique()} countries, {df.year.min()}-{df.year.max()}")


if __name__ == "__main__":
    main()
