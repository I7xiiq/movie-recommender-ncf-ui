import json
import os
import re
import time
import requests
from model import load_recommender_artifacts

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEIGHTS_DIR = os.path.join(BASE_DIR, "weights")
CACHE_PATH = os.path.join(BASE_DIR, "backend", "posters_cache.json")

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
TMDB_IMG_BASE = "https://image.tmdb.org/t/p/w342"


def parse_title_and_year(raw_title):
    match = re.search(r"^(.*?)\s*\((\d{4})\)\s*$", raw_title.strip())
    if not match:
        return raw_title.strip(), None
    title = match.group(1).strip()
    year = match.group(2)
    if ", The" in title:
        title = "The " + title.replace(", The", "").strip()
    return title, year


def fetch_poster_url(raw_title, api_key):
    clean_title, year = parse_title_and_year(raw_title)
    params = {
        "api_key": api_key,
        "query": clean_title,
        "include_adult": "false",
    }
    if year:
        params["year"] = year

    try:
        resp = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=6)
        if resp.ok:
            results = resp.json().get("results") or []
            if results and results[0].get("poster_path"):
                return f"{TMDB_IMG_BASE}{results[0]['poster_path']}"
            if year:
                params.pop("year", None)
                resp2 = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=6)
                if resp2.ok:
                    results2 = resp2.json().get("results") or []
                    if results2 and results2[0].get("poster_path"):
                        return f"{TMDB_IMG_BASE}{results2[0]['poster_path']}"
    except Exception:
        return None
    return None


def main():
    if not TMDB_API_KEY:
        raise RuntimeError("TMDB_API_KEY is not set in environment variables.")

    _, bundle, _, _, _ = load_recommender_artifacts(WEIGHTS_DIR)
    movie_lookup = bundle.get("movie_lookup", {})

    cache = {}
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except Exception:
            cache = {}

    total = len(movie_lookup)
    for i, (mid, meta) in enumerate(movie_lookup.items(), start=1):
        key = str(mid)
        if key in cache and cache[key] is not None:
            continue

        title = meta.get("title", "")
        cache[key] = fetch_poster_url(title, TMDB_API_KEY)

        if i % 25 == 0 or i == total:
            with open(CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False, indent=2)
            print(f"Progress: {i}/{total} movies cached")

        time.sleep(0.08)

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    print(f"Done. Total cached entries: {len(cache)}")


if __name__ == "__main__":
    main()