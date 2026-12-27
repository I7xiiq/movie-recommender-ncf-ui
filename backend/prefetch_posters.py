import json
import os
import re
import time
import requests
from explainability import load_recommender_artifacts

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEIGHTS_DIR = os.path.join(BASE_DIR, "weights")
CACHE_PATH = os.path.join(BASE_DIR, "backend", "posters_cache_v2.json")

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
TMDB_IMG_BASE = "https://image.tmdb.org/t/p/w342"


def normalize_title(text):
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_title_and_year(raw_title):
    cleaned = (raw_title or "").strip()
    years = re.findall(r"\((\d{4})\)", cleaned)
    year = years[-1] if years else None
    title = re.sub(r"\s*\([^)]*\)", "", cleaned).strip()
    title = re.sub(r"^(.*?),\s*(The|A|An)$", r"\2 \1", title).strip()
    return title, year


def is_title_match(candidate_title, expected_title):
    cand = normalize_title(candidate_title)
    exp = normalize_title(expected_title)
    if not cand or not exp:
        return False
    if cand == exp:
        return True
    cand_tokens = set(cand.split())
    exp_tokens = set(exp.split())
    union = cand_tokens | exp_tokens
    if not union:
        return False
    return (len(cand_tokens & exp_tokens) / len(union)) >= 0.75


def fetch_poster_url(raw_title, api_key, tmdb_id=None):
    if tmdb_id:
        try:
            resp = requests.get(
                f"https://api.themoviedb.org/3/movie/{tmdb_id}",
                params={"api_key": api_key},
                timeout=6,
            )
            path = resp.json().get("poster_path") if resp.ok else None
            if path:
                return f"{TMDB_IMG_BASE}{path}"
        except Exception:
            pass

    clean_title, year = parse_title_and_year(raw_title)
    if not clean_title:
        return None

    params = {
        "api_key": api_key,
        "query": clean_title,
        "include_adult": "false",
    }
    if year:
        params["year"] = year

    target_year = int(year) if year and year.isdigit() else None

    try:
        resp = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=6)
        results = resp.json().get("results") or [] if resp.ok else []

        if not results and year:
            params.pop("year", None)
            resp2 = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=6)
            results = resp2.json().get("results") or [] if resp2.ok else []

        for r in results:
            if not r.get("poster_path"):
                continue
            title_ok = is_title_match(r.get("title"), clean_title) or is_title_match(
                r.get("original_title"), clean_title
            )
            if not title_ok:
                continue
            release_year = (r.get("release_date") or "")[:4]
            if target_year is None or release_year == str(target_year):
                return f"{TMDB_IMG_BASE}{r['poster_path']}"
    except Exception:
        return None
    return None


def main():
    if not TMDB_API_KEY:
        raise RuntimeError("TMDB_API_KEY is not set in environment variables.")

    _, bundle, _, _, _ = load_recommender_artifacts(WEIGHTS_DIR)
    movie_lookup = bundle.get("movie_lookup") or {}

    cache = {}
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    cache = loaded
        except Exception:
            cache = {}

    total = len(movie_lookup)
    updated = 0
    for i, (mid, meta) in enumerate(movie_lookup.items(), start=1):
        meta = meta if isinstance(meta, dict) else {}
        title = str(meta.get("title", "") or "")
        tmdb_id = meta.get("tmdb_id")
        _, year = parse_title_and_year(title)
        cache_key = f"{mid}:{year or ''}"

        existing = cache.get(cache_key)
        if isinstance(existing, dict) and existing.get("poster_url"):
            continue

        poster_url = fetch_poster_url(title, TMDB_API_KEY, tmdb_id=tmdb_id)
        if poster_url:
            legacy = cache.get(str(mid))
            prev_rating = legacy.get("imdb_rating") if isinstance(legacy, dict) else None
            cache[cache_key] = {
                "poster_url": poster_url,
                "imdb_rating": prev_rating,
                "source": "TMDB",
                "year": year,
            }
            updated += 1

        if i % 25 == 0 or i == total:
            with open(CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False, indent=2)
            print(f"Progress: {i}/{total} movies processed (updated: {updated})")

        time.sleep(0.08)

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    print(f"Done. Total cached entries: {len(cache)}, updated: {updated}")


if __name__ == "__main__":
    main()