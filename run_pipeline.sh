#!/usr/bin/env bash
# Rebuild the whole dataset and charts. Needs TMDB_API_KEY set (free at themoviedb.org).
set -euo pipefail
cd "$(dirname "$0")/src"
python fetch_imdb.py
python fetch_tmdb.py
python fetch_wikipedia.py
python fetch_cpi.py
python build_dataset.py
python analyze.py
