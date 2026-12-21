#!/usr/bin/env bash
# Rebuild the whole dataset and charts. TMDB_API_KEY is optional (free at themoviedb.org).
set -euo pipefail
cd "$(dirname "$0")/src"
python fetch_imdb.py
python fetch_wikipedia.py
if [ -n "${TMDB_API_KEY:-}" ]; then python fetch_tmdb.py; fi
python fetch_cpi.py
python build_dataset.py
python analyze.py
