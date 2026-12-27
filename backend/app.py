import json
import os
import re
import requests
from flask import Flask, jsonify, request, send_from_directory
from explainability import ExplainableRecommender, load_recommender_artifacts

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
WEIGHTS_DIR = os.path.join(BASE_DIR, "weights")
CACHE_PATH = os.path.join(BASE_DIR, "backend", "posters_cache.json")

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
OMDB_API_KEY = os.environ.get("OMDB_API_KEY", "").strip()
TMDB_IMG_BASE = "https://image.tmdb.org/t/p/w342"

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")

model, bundle, item_embeddings_norm, device, bundle_path = load_recommender_artifacts(WEIGHTS_DIR)
recommender = ExplainableRecommender(model, bundle, item_embeddings_norm, device)


def load_cache():
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def save_cache(cache_data):
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, ensure_ascii=False, indent=2)


poster_cache = load_cache()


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


def get_bundle_meta(movie_id):
    if movie_id is None:
        return {}
    lookup = bundle.get("movie_lookup") or {}
    meta = lookup.get(movie_id) or lookup.get(str(movie_id)) or {}
    return meta if isinstance(meta, dict) else {}


def get_bundle_imdb_id(movie_id):
    meta = get_bundle_meta(movie_id)
    for key in ("imdb_id", "imdbId", "tconst"):
        val = meta.get(key)
        if isinstance(val, str) and val.strip():
            val = val.strip()
            return val if val.startswith("tt") else f"tt{val}"
    return None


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


def fetch_from_omdb(clean_title, year, api_key, imdb_id=None):
    params = {"apikey": api_key, "type": "movie"}
    if imdb_id:
        params["i"] = imdb_id
    else:
        params["t"] = clean_title
        if year:
            params["y"] = year
    try:
        resp = requests.get("https://www.omdbapi.com/", params=params, timeout=6)
        if resp.ok:
            data = resp.json()
            if data.get("Response") == "True":
                if not imdb_id and not is_title_match(data.get("Title"), clean_title):
                    return {"poster_url": None, "imdb_rating": None, "source": None}
                poster = data.get("Poster")
                rating = data.get("imdbRating")
                return {
                    "poster_url": poster if poster and poster != "N/A" else None,
                    "imdb_rating": rating if rating and rating != "N/A" else None,
                    "source": "OMDb",
                }
    except Exception:
        pass
    return {"poster_url": None, "imdb_rating": None, "source": None}


def fetch_from_imdb_auto(clean_title, year, imdb_id=None):
    slug = re.sub(r"[^a-z0-9]+", "_", clean_title.lower()).strip("_")
    if not slug:
        return {"poster_url": None, "imdb_rating": None, "source": None}
    url = f"https://v2.sg.media-imdb.com/suggestion/{slug[0]}/{slug}.json"
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        if not resp.ok:
            return {"poster_url": None, "imdb_rating": None, "source": None}
        items = resp.json().get("d") or []
        target_year = int(year) if year and year.isdigit() else None
        best = None
        best_score = -1
        for it in items:
            img = (it.get("i") or {}).get("imageUrl")
            if not img or it.get("qid") not in ("movie", "tvMovie", "video", None):
                continue
            if imdb_id and it.get("id") == imdb_id:
                return {"poster_url": img, "imdb_rating": None, "source": "IMDb-Suggest"}
            if not is_title_match(it.get("l"), clean_title):
                continue
            item_year = it.get("y")
            if target_year is not None and item_year is not None and abs(int(item_year) - target_year) > 1:
                continue
            score = 4 if (target_year is not None and item_year == target_year) else 1
            if score > best_score:
                best_score = score
                best = it
        if best:
            return {"poster_url": best["i"]["imageUrl"], "imdb_rating": None, "source": "IMDb-Suggest"}
    except Exception:
        pass
    return {"poster_url": None, "imdb_rating": None, "source": None}


def fetch_from_tmdb(clean_title, year, api_key):
    params = {"api_key": api_key, "query": clean_title, "include_adult": "false"}
    if year:
        params["year"] = year
    try:
        resp = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=6)
        results = resp.json().get("results") or [] if resp.ok else []
        if not results and year:
            params.pop("year", None)
            resp2 = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=6)
            results = resp2.json().get("results") or [] if resp2.ok else []
        target_year = int(year) if year and year.isdigit() else None
        for r in results:
            if not r.get("poster_path"):
                continue
            if not (is_title_match(r.get("title"), clean_title) or is_title_match(r.get("original_title"), clean_title)):
                continue
            rel_year = (r.get("release_date") or "")[:4]
            if target_year is None or rel_year == str(target_year):
                return f"{TMDB_IMG_BASE}{r['poster_path']}"
    except Exception:
        return None
    return None


def attach_imdb_ratings(items):
    for item in items:
        mid = item.get("movie_id")
        meta = get_bundle_meta(mid)
        title = item.get("title") or meta.get("title") or ""
        _, year = parse_title_and_year(title)
        cache_key = f"{mid}:{year or ''}" if mid is not None else normalize_title(title)
        cached = poster_cache.get(cache_key)
        imdb_rating = cached.get("imdb_rating") if isinstance(cached, dict) else None
        if imdb_rating:
            item["imdb_rating"] = imdb_rating
            item["rating"] = imdb_rating
            item["rating_source"] = "IMDb"
        else:
            item["imdb_rating"] = None
            item["rating_source"] = "MovieLens"
    return items


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/duo")
@app.route("/duo.html")
def serve_duo():
    return send_from_directory(FRONTEND_DIR, "duo.html")


@app.route("/api/users")
def get_users():
    users = recommender.available_users(limit=50)
    return jsonify({
        "users": users,
        "default_user": users[0] if users else None,
        "bundle": os.path.basename(bundle_path),
        "num_movies": bundle["num_movies"],
        "posters_enabled": True,
    })


@app.route("/api/category")
def category_movies():
    category = request.args.get("category", default="", type=str)
    top_k = request.args.get("top_k", default=5, type=int)
    excluded_raw = request.args.get("excluded", default="", type=str)
    if not category.strip():
        return jsonify({"error": "Provide category name."}), 400
    excluded_ids = [int(x.strip()) for x in excluded_raw.split(",") if x.strip().isdigit()]
    try:
        items = recommender.recommend_by_category(category.strip(), top_k=top_k, excluded_movie_ids=excluded_ids)
        return jsonify({"category": category.strip(), "recommendations": attach_imdb_ratings(items)})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/recommend")
def recommend():
    user_id = request.args.get("user_id", type=int)
    top_k = request.args.get("top_k", default=5, type=int)
    excluded_raw = request.args.get("excluded", default="", type=str)
    if user_id is None:
        users = recommender.available_users(limit=1)
        if not users:
            return jsonify({"error": "No users available"}), 400
        user_id = users[0]
    excluded_ids = [int(x.strip()) for x in excluded_raw.split(",") if x.strip().isdigit()]
    try:
        items = recommender.recommend(user_id, top_k=top_k, excluded_movie_ids=excluded_ids)
        return jsonify({"user_id": user_id, "recommendations": attach_imdb_ratings(items)})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/search")
def search_movies():
    q = request.args.get("q", default="", type=str)
    limit = request.args.get("limit", default=8, type=int)
    return jsonify({"results": recommender.search_movies(q, limit=limit)})


@app.route("/api/recommend-by-movie")
def recommend_by_movie():
    movie_id = request.args.get("movie_id", type=int)
    title_query = request.args.get("title", default="", type=str)
    top_k = request.args.get("top_k", default=5, type=int)
    excluded_raw = request.args.get("excluded", default="", type=str)
    excluded_ids = [int(x.strip()) for x in excluded_raw.split(",") if x.strip().isdigit()]
    if movie_id is None and title_query.strip():
        hits = recommender.search_movies(title_query.strip(), limit=1)
        if not hits:
            return jsonify({"error": f"No movie found matching '{title_query.strip()}'."}), 404
        movie_id = hits[0]["movie_id"]
    if movie_id is None:
        return jsonify({"error": "Provide movie_id or title."}), 400
    try:
        seed_meta = get_bundle_meta(movie_id)
        items = recommender.recommend_by_movie(movie_id, top_k=top_k, excluded_movie_ids=excluded_ids)
        return jsonify({
            "seed_movie_id": movie_id,
            "seed_title": seed_meta.get("title", f"Movie #{movie_id}"),
            "recommendations": attach_imdb_ratings(items),
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/recommend-duo")
def recommend_duo():
    movie_a = request.args.get("movie_a", type=int)
    movie_b = request.args.get("movie_b", type=int)
    top_k = request.args.get("top_k", default=6, type=int)
    excluded_raw = request.args.get("excluded", default="", type=str)
    if not movie_a or not movie_b:
        return jsonify({"error": "Provide movie_a and movie_b."}), 400
    if movie_a == movie_b:
        return jsonify({"error": "Pick two different movies."}), 400
    excluded_ids = [int(x.strip()) for x in excluded_raw.split(",") if x.strip().isdigit()]
    items = recommender.recommend_for_pair(movie_a, movie_b, top_k=top_k, excluded=excluded_ids)
    return jsonify({"movie_a": movie_a, "movie_b": movie_b, "results": attach_imdb_ratings(items)})


@app.route("/api/poster")
def get_poster():
    movie_id = request.args.get("movie_id", type=int)
    raw_title = request.args.get("title", default="", type=str)
    meta = get_bundle_meta(movie_id)
    effective_title = raw_title.strip() or (meta.get("title") or "").strip()
    clean_title, year = parse_title_and_year(effective_title)
    cache_key = f"{movie_id}:{year or ''}" if movie_id is not None else f"{normalize_title(clean_title)}:{year or ''}"

    cached = poster_cache.get(cache_key)
    cached_poster = cached.get("poster_url") if isinstance(cached, dict) else None
    cached_rating = cached.get("imdb_rating") if isinstance(cached, dict) else None
    cached_source = cached.get("source") if isinstance(cached, dict) else None

    if cached_poster and (cached_rating or not OMDB_API_KEY):
        return jsonify({"poster_url": cached_poster, "imdb_rating": cached_rating, "source": cached_source or "cache"})

    imdb_id = get_bundle_imdb_id(movie_id)
    poster_url, imdb_rating, source = None, None, None

    if OMDB_API_KEY:
        omdb_res = fetch_from_omdb(clean_title, year, OMDB_API_KEY, imdb_id=imdb_id)
        poster_url, imdb_rating, source = omdb_res["poster_url"], omdb_res["imdb_rating"], omdb_res["source"]
    if not poster_url and TMDB_API_KEY:
        poster_url = fetch_from_tmdb(clean_title, year, TMDB_API_KEY)
        if poster_url:
            source = source or "TMDB"
    if not poster_url:
        imdb_res = fetch_from_imdb_auto(clean_title, year, imdb_id=imdb_id)
        poster_url = imdb_res["poster_url"]
        if poster_url:
            source = source or imdb_res["source"]

    payload = {"poster_url": poster_url, "imdb_rating": imdb_rating, "source": source, "year": year}
    if poster_url is not None or imdb_rating is not None:
        poster_cache[cache_key] = payload
        save_cache(poster_cache)

    return jsonify({"poster_url": poster_url, "imdb_rating": imdb_rating, "source": source})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)