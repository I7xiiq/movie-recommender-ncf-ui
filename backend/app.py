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
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_cache(cache_data):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, ensure_ascii=False, indent=2)


poster_cache = load_cache()


def parse_title_and_year(raw_title):
    match = re.search(r"^(.*?)\s*\((\d{4})\)\s*$", (raw_title or "").strip())
    if not match:
        return (raw_title or "").strip(), None
    title = match.group(1).strip()
    year = match.group(2)
    if ", The" in title:
        title = "The " + title.replace(", The", "").strip()
    return title, year


def get_bundle_imdb_id(movie_id):
    lookup = bundle.get("movie_lookup") or {}
    meta = lookup.get(movie_id) or lookup.get(str(movie_id)) or {}
    imdb_id = meta.get("imdb_id")
    if isinstance(imdb_id, str) and imdb_id.strip():
        return imdb_id.strip()
    return None


def fetch_from_omdb(clean_title, year, api_key, imdb_id=None):
    params = {"apikey": api_key, "type": "movie"}
    if imdb_id:
        params["i"] = imdb_id
    else:
        params["t"] = clean_title
        if year:
            params["y"] = year
    try:
        resp = requests.get("https://www.omdbapi.com/", params=params, timeout=5)
        if resp.ok:
            data = resp.json()
            if data.get("Response") == "True":
                poster = data.get("Poster")
                rating = data.get("imdbRating")
                return {
                    "poster_url": poster if poster and poster != "N/A" else None,
                    "imdb_rating": rating if rating and rating != "N/A" else None,
                }
    except Exception:
        pass
    return {"poster_url": None, "imdb_rating": None}


def fetch_from_imdb_auto(clean_title, year):
    slug = re.sub(r"[^a-z0-9]+", "_", clean_title.lower()).strip("_")
    if not slug:
        return {"poster_url": None, "imdb_rating": None}

    first_char = slug[0]
    url = f"https://v2.sg.media-imdb.com/suggestion/{first_char}/{slug}.json"
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        resp = requests.get(url, headers=headers, timeout=6)
        if not resp.ok:
            return {"poster_url": None, "imdb_rating": None}

        items = resp.json().get("d") or []
        movie_items = [
            it for it in items
            if it.get("i", {}).get("imageUrl")
            and it.get("qid") in ("movie", "tvMovie", "video", None)
        ]
        if not movie_items:
            movie_items = [it for it in items if it.get("i", {}).get("imageUrl")]

        chosen = None
        if year:
            try:
                target_year = int(year)
                for it in movie_items:
                    if it.get("y") == target_year:
                        chosen = it
                        break
            except ValueError:
                pass

        if chosen is None and movie_items:
            chosen = movie_items[0]

        if chosen:
            img_url = chosen.get("i", {}).get("imageUrl")
            return {
                "poster_url": img_url,
                "imdb_rating": None,
            }
    except Exception:
        pass

    return {"poster_url": None, "imdb_rating": None}


def fetch_from_tmdb(clean_title, year, api_key):
    params = {
        "api_key": api_key,
        "query": clean_title,
        "include_adult": "false",
    }
    if year:
        params["year"] = year

    try:
        resp = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=5)
        if resp.ok:
            results = resp.json().get("results") or []
            if results and results[0].get("poster_path"):
                return f"{TMDB_IMG_BASE}{results[0]['poster_path']}"
            if year:
                params.pop("year", None)
                resp2 = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=5)
                if resp2.ok:
                    results2 = resp2.json().get("results") or []
                    if results2 and results2[0].get("poster_path"):
                        return f"{TMDB_IMG_BASE}{results2[0]['poster_path']}"
    except Exception:
        return None
    return None


def attach_imdb_ratings(items):
    for item in items:
        mid = item.get("movie_id")
        cached = poster_cache.get(str(mid)) if mid is not None else None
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

    excluded_ids = [
        int(x.strip())
        for x in excluded_raw.split(",")
        if x.strip().isdigit()
    ]

    try:
        items = recommender.recommend_by_category(category.strip(), top_k=top_k, excluded_movie_ids=excluded_ids)
        items = attach_imdb_ratings(items)
        return jsonify({
            "category": category.strip(),
            "recommendations": items,
        })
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

    excluded_ids = [
        int(x.strip())
        for x in excluded_raw.split(",")
        if x.strip().isdigit()
    ]

    try:
        items = recommender.recommend(user_id, top_k=top_k, excluded_movie_ids=excluded_ids)
        items = attach_imdb_ratings(items)
        return jsonify({"user_id": user_id, "recommendations": items})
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

    excluded_ids = [
        int(x.strip())
        for x in excluded_raw.split(",")
        if x.strip().isdigit()
    ]

    if movie_id is None and title_query.strip():
        hits = recommender.search_movies(title_query.strip(), limit=1)
        if not hits:
            return jsonify({"error": f"No movie found matching '{title_query.strip()}'."}), 404
        movie_id = hits[0]["movie_id"]

    if movie_id is None:
        return jsonify({"error": "Provide movie_id or title."}), 400

    try:
        seed_meta = bundle.get("movie_lookup", {}).get(movie_id, {})
        items = recommender.recommend_by_movie(movie_id, top_k=top_k, excluded_movie_ids=excluded_ids)
        items = attach_imdb_ratings(items)
        return jsonify({
            "seed_movie_id": movie_id,
            "seed_title": seed_meta.get("title", f"Movie #{movie_id}"),
            "recommendations": items,
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/poster")
def get_poster():
    movie_id = request.args.get("movie_id", type=int)
    raw_title = request.args.get("title", default="", type=str)
    cache_key = str(movie_id) if movie_id is not None else raw_title.strip().lower()

    if not cache_key:
        return jsonify({"poster_url": None, "imdb_rating": None})

    cached = poster_cache.get(cache_key)
    cached_poster = cached.get("poster_url") if isinstance(cached, dict) else None
    cached_rating = cached.get("imdb_rating") if isinstance(cached, dict) else None

    if cached_poster and (cached_rating or not OMDB_API_KEY):
        return jsonify({"poster_url": cached_poster, "imdb_rating": cached_rating})

    clean_title, year = parse_title_and_year(raw_title)
    imdb_id = get_bundle_imdb_id(movie_id) if movie_id is not None else None
    poster_url = cached_poster
    imdb_rating = cached_rating

    if OMDB_API_KEY:
        omdb_res = fetch_from_omdb(clean_title, year, OMDB_API_KEY, imdb_id=imdb_id)
        if omdb_res["poster_url"]:
            poster_url = omdb_res["poster_url"]
        if omdb_res["imdb_rating"]:
            imdb_rating = omdb_res["imdb_rating"]

    if not poster_url:
        imdb_res = fetch_from_imdb_auto(clean_title, year)
        poster_url = imdb_res["poster_url"]

    if not poster_url and TMDB_API_KEY:
        poster_url = fetch_from_tmdb(clean_title, year, TMDB_API_KEY)

    payload = {"poster_url": poster_url, "imdb_rating": imdb_rating}
    if poster_url is not None or imdb_rating is not None:
        poster_cache[cache_key] = payload
        save_cache(poster_cache)

    return jsonify(payload)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)