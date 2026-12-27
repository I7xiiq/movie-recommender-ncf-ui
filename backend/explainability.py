import os
import pickle
import re
import numpy as np
import torch
from model import NeuMF, resolve_device

MAIN_CATEGORIES = [
    "Action",
    "Comedy",
    "Drama",
    "Thriller",
    "Sci-Fi",
    "Animation",
    "Horror",
]


def _first_present(d, keys, default=None):
    if not isinstance(d, dict):
        return default
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def _build_reverse_map(forward_map):
    return {int(v): int(k) for k, v in forward_map.items()}


def _normalize_movie_lookup(bundle, movie_id_to_idx):
    raw_lookup = _first_present(bundle, ["movie_lookup", "movies", "movie_info", "items"], default={})
    raw_ratings = _first_present(
        bundle,
        ["movie_avg_rating", "movie_ratings", "item_ratings", "avg_rating"],
        default={},
    )
    lookup = {}

    if isinstance(raw_lookup, dict):
        for k, v in raw_lookup.items():
            try:
                mid = int(k)
            except (TypeError, ValueError):
                continue

            rating_val = None
            if isinstance(raw_ratings, dict) and mid in raw_ratings:
                try:
                    rating_val = round(float(raw_ratings[mid]), 1)
                except (TypeError, ValueError):
                    rating_val = None

            if isinstance(v, dict):
                title = v.get("title") or v.get("name") or f"Movie #{mid}"
                genres = v.get("genres") or []
                if isinstance(genres, str):
                    genres = [g.strip() for g in genres.split("|") if g.strip()]

                avg_from_meta = _first_present(v, ["avg_rating", "rating"])
                if rating_val is None and avg_from_meta is not None:
                    try:
                        rating_val = round(float(avg_from_meta), 1)
                    except (TypeError, ValueError):
                        rating_val = None

                imdb_id = _first_present(v, ["imdb_id", "imdbId", "tconst"])
                tmdb_id = _first_present(v, ["tmdb_id", "tmdbId"])

                lookup[mid] = {
                    "title": str(title),
                    "genres": list(genres),
                    "dataset_rating": rating_val,
                    "rating_count": int(_first_present(v, ["rating_count"], default=0) or 0),
                    "imdb_id": str(imdb_id).strip() if isinstance(imdb_id, str) and imdb_id.strip() else None,
                    "tmdb_id": tmdb_id,
                }
            else:
                lookup[mid] = {
                    "title": str(v),
                    "genres": [],
                    "dataset_rating": rating_val,
                    "rating_count": 0,
                    "imdb_id": None,
                    "tmdb_id": None,
                }

    for mid in movie_id_to_idx.keys():
        mid_int = int(mid)
        if mid_int not in lookup:
            lookup[mid_int] = {
                "title": f"Movie #{mid_int}",
                "genres": [],
                "dataset_rating": None,
                "rating_count": 0,
                "imdb_id": None,
                "tmdb_id": None,
            }

    return lookup


def _title_tokens(title):
    cleaned = re.sub(r"\(\d{4}\)", "", str(title or "")).lower()
    words = re.findall(r"[a-z0-9]{3,}", cleaned)
    stop = {"the", "and", "for", "with", "from", "into", "part", "episode"}
    return {w for w in words if w not in stop}


def _fallback_rating_for_movie(mid, meta):
    if meta.get("dataset_rating") is not None:
        val = float(meta["dataset_rating"])
        if val <= 5.0:
            val = val * 2.0
        return f"{min(9.9, max(1.0, val)):.1f}"
    return None


def _extract_state_dict(ckpt):
    if isinstance(ckpt, dict) and "model_state_dict" in ckpt and isinstance(ckpt["model_state_dict"], dict):
        return ckpt["model_state_dict"], ckpt.get("config") or {}
    if isinstance(ckpt, dict):
        return ckpt, {}
    raise ValueError(f"Unsupported checkpoint format: {type(ckpt)}")


def _remap_state_dict_if_needed(model, state_dict):
    model_keys = set(model.state_dict().keys())
    if "item_gmf_emb.weight" in model_keys and "gmf_item_emb.weight" in state_dict:
        remapped = {}
        key_map = {
            "gmf_user_emb.weight": "user_gmf_emb.weight",
            "gmf_item_emb.weight": "item_gmf_emb.weight",
            "mlp_user_emb.weight": "user_mlp_emb.weight",
            "mlp_item_emb.weight": "item_mlp_emb.weight",
        }
        for k, v in state_dict.items():
            remapped[key_map.get(k, k)] = v
        return remapped
    return state_dict


def load_recommender_artifacts(weights_dir):
    bundle_candidates = [
        os.path.join(weights_dir, "ncf_bundle_ml32m_v2.pkl"),
        os.path.join(weights_dir, "ncf_bundle_full_10m_v2.pkl"),
        os.path.join(weights_dir, "ncf_bundle_sample_100k_v2.pkl"),
    ]
    bundle_path = next((p for p in bundle_candidates if os.path.exists(p)), None)
    if bundle_path is None:
        raise FileNotFoundError(f"No NCF bundle found in {weights_dir}")

    with open(bundle_path, "rb") as f:
        bundle = pickle.load(f)

    ckpt_candidates = [
        os.path.join(weights_dir, "ncf_best_ml32m.pt"),
        os.path.join(weights_dir, "ncf_best_full_10m.pt"),
        os.path.join(weights_dir, "ncf_best_sample_100k.pt"),
    ]
    ckpt_path = next((p for p in ckpt_candidates if os.path.exists(p)), None)
    if ckpt_path is None:
        raise FileNotFoundError(f"No model checkpoint (.pt) found in {weights_dir}")

    device = resolve_device()
    raw_ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    state_dict, ckpt_cfg = _extract_state_dict(raw_ckpt)
    bundle_cfg = _first_present(bundle, ["model_config", "config"], default={}) or {}
    merged_cfg = {**ckpt_cfg, **bundle_cfg}

    num_users = _first_present(bundle, ["num_users", "n_users"])
    if num_users is None:
        u_map = _first_present(bundle, ["user_id_to_idx", "user2idx", "uid_to_idx"], default={})
        if u_map:
            num_users = len(u_map)
        else:
            u_w = _first_present(state_dict, ["user_gmf_emb.weight", "gmf_user_emb.weight"])
            num_users = u_w.shape[0]

    num_movies = _first_present(bundle, ["num_movies", "num_items", "n_movies", "n_items"])
    if num_movies is None:
        m_map = _first_present(bundle, ["movie_id_to_idx", "item_id_to_idx", "movie2idx", "item2idx"], default={})
        if m_map:
            num_movies = len(m_map)
        else:
            m_w = _first_present(state_dict, ["item_gmf_emb.weight", "gmf_item_emb.weight"])
            num_movies = m_w.shape[0]

    inferred_mf_dim = _first_present(merged_cfg, ["mf_dim", "gmf_dim", "latent_dim", "mf_size"])
    if inferred_mf_dim is None:
        m_w = _first_present(state_dict, ["item_gmf_emb.weight", "gmf_item_emb.weight"])
        inferred_mf_dim = m_w.shape[1] if m_w is not None else 32

    inferred_mlp_dims = _first_present(merged_cfg, ["mlp_dims", "mlp_layers", "layers"], default=(64, 32, 16))
    inferred_dropout = _first_present(merged_cfg, ["dropout"], default=0.2)

    model = NeuMF(
        num_users=int(num_users),
        num_items=int(num_movies),
        mf_dim=int(inferred_mf_dim),
        mlp_dims=tuple(int(d) for d in inferred_mlp_dims),
        dropout=float(inferred_dropout),
    ).to(device)

    remapped_state = _remap_state_dict_if_needed(model, state_dict)
    missing, unexpected = model.load_state_dict(remapped_state, strict=False)
    if missing or unexpected:
        print(f"[REELIX] Checkpoint load info -> missing: {len(missing)}, unexpected: {len(unexpected)}")
    model.eval()

    bundle_emb = bundle.get("item_embeddings")
    if bundle_emb is not None and np.asarray(bundle_emb).shape[0] == int(num_movies):
        item_embeddings = np.asarray(bundle_emb, dtype=np.float32)
    else:
        with torch.no_grad():
            gmf_layer = getattr(model, "item_gmf_emb", None) or getattr(model, "gmf_item_emb", None)
            mlp_layer = getattr(model, "item_mlp_emb", None) or getattr(model, "mlp_item_emb", None)
            if gmf_layer is not None and mlp_layer is not None:
                gmf_item = gmf_layer.weight.detach().cpu().numpy()
                mlp_item = mlp_layer.weight.detach().cpu().numpy()
                item_embeddings = np.concatenate([gmf_item, mlp_item], axis=1).astype(np.float32)
            else:
                item_embeddings = np.zeros((int(num_movies), 64), dtype=np.float32)

    norms = np.linalg.norm(item_embeddings, axis=1, keepdims=True) + 1e-12
    item_embeddings_norm = item_embeddings / norms

    return model, bundle, item_embeddings_norm, device, bundle_path


class ExplainableRecommender:
    def __init__(self, model, bundle, item_embeddings_norm, device):
        self.model = model
        self.bundle = bundle
        self.item_embeddings_norm = item_embeddings_norm
        self.device = device

        raw_user_map = _first_present(bundle, ["user_id_to_idx", "user2idx", "uid_to_idx"], default={})
        self.user_id_to_idx = {int(k): int(v) for k, v in raw_user_map.items()}
        raw_idx_to_user = _first_present(bundle, ["idx_to_user_id", "idx2user", "idx_to_uid"])
        self.idx_to_user_id = (
            {int(k): int(v) for k, v in raw_idx_to_user.items()}
            if isinstance(raw_idx_to_user, dict)
            else _build_reverse_map(self.user_id_to_idx)
        )

        raw_movie_map = _first_present(
            bundle, ["movie_id_to_idx", "item_id_to_idx", "movie2idx", "item2idx"], default={}
        )
        self.movie_id_to_idx = {int(k): int(v) for k, v in raw_movie_map.items()}
        raw_idx_to_movie = _first_present(
            bundle, ["idx_to_movie_id", "idx_to_item_id", "idx2movie", "idx2item"]
        )
        self.idx_to_movie_id = (
            {int(k): int(v) for k, v in raw_idx_to_movie.items()}
            if isinstance(raw_idx_to_movie, dict)
            else _build_reverse_map(self.movie_id_to_idx)
        )

        self.movie_lookup = _normalize_movie_lookup(bundle, self.movie_id_to_idx)
        self.user_liked_movies = _first_present(bundle, ["user_liked_movies", "liked_movies"], default={})
        self.user_seen_movies = _first_present(bundle, ["user_seen_movies", "seen_movies"], default={})

    def available_users(self, limit=50):
        users = sorted(int(u) for u in self.user_id_to_idx.keys())
        return users[:limit]

    def search_movies(self, query, limit=8):
        q = (query or "").strip().lower()
        if not q:
            return []
        matches = []
        for mid, meta in self.movie_lookup.items():
            title = str(meta.get("title", ""))
            if q in title.lower():
                matches.append({
                    "movie_id": int(mid),
                    "title": title,
                    "genres": meta.get("genres", []),
                })
        matches.sort(key=lambda x: (0 if x["title"].lower().startswith(q) else 1, len(x["title"])))
        return matches[:limit]

    def recommend_by_category(self, category, top_k=5, excluded_movie_ids=None):
        target = (category or "").strip()
        if not target:
            raise ValueError("Category is required.")

        excluded = set(int(x) for x in (excluded_movie_ids or []))
        target_lower = target.lower()

        matching_items = []
        for mid, meta in self.movie_lookup.items():
            mid_int = int(mid)
            if mid_int in excluded or mid_int not in self.movie_id_to_idx:
                continue
            genres = [str(g) for g in (meta.get("genres") or [])]
            lower_genres = {g.lower() for g in genres}
            if target_lower in lower_genres:
                rating_val = meta.get("dataset_rating")
                count_val = meta.get("rating_count", 0)
                matching_items.append((float(rating_val or 0.0), int(count_val), mid_int, meta, genres))

        matching_items.sort(key=lambda x: (x[0], x[1]), reverse=True)

        results = []
        for _, _, mid, meta, genres in matching_items[:top_k]:
            title = meta.get("title", f"Movie #{mid}")
            results.append({
                "movie_id": mid,
                "title": title,
                "genres": genres,
                "rating": _fallback_rating_for_movie(mid, meta),
                "reason": f"Category: {target} • {', '.join(genres[:3])}",
                "category": target,
            })

        return results

    def recommend(self, user_id, top_k=5, excluded_movie_ids=None):
        user_id = int(user_id)
        if user_id not in self.user_id_to_idx:
            raise ValueError(f"Unknown user_id: {user_id}")

        user_idx = self.user_id_to_idx[user_id]
        excluded = set(int(x) for x in (excluded_movie_ids or []))
        seen = set(int(x) for x in self.user_seen_movies.get(user_id, []))
        liked = [int(x) for x in self.user_liked_movies.get(user_id, []) if int(x) in self.movie_id_to_idx]

        candidate_movie_ids = [
            int(mid) for mid in self.movie_id_to_idx.keys()
            if int(mid) not in seen and int(mid) not in excluded
        ]
        if not candidate_movie_ids:
            return []

        cand_indices = [self.movie_id_to_idx[mid] for mid in candidate_movie_ids]
        chunk_size = 65536
        scores_parts = []
        with torch.no_grad():
            for start in range(0, len(cand_indices), chunk_size):
                chunk = cand_indices[start : start + chunk_size]
                user_tensor = torch.full((len(chunk),), user_idx, dtype=torch.long, device=self.device)
                item_tensor = torch.tensor(chunk, dtype=torch.long, device=self.device)
                scores_parts.append(self.model(user_tensor, item_tensor).detach().cpu().numpy())
        scores = np.concatenate(scores_parts, axis=0)

        top_order = np.argsort(-scores)[:top_k]
        liked_indices = [self.movie_id_to_idx[mid] for mid in liked[:20]]
        liked_vecs = self.item_embeddings_norm[liked_indices] if liked_indices else None

        results = []
        for pos in top_order:
            mid = candidate_movie_ids[int(pos)]
            item_idx = cand_indices[int(pos)]
            raw_score = float(scores[int(pos)])
            meta = self.movie_lookup.get(mid, {})
            title = meta.get("title", f"Movie #{mid}")
            genres = meta.get("genres", [])

            similar_to_liked = []
            if liked_vecs is not None and len(liked_vecs) > 0:
                sims = np.dot(liked_vecs, self.item_embeddings_norm[item_idx])
                best_k = np.argsort(-sims)[:2]
                for b_idx in best_k:
                    liked_mid = liked[int(b_idx)]
                    liked_title = self.movie_lookup.get(liked_mid, {}).get("title", f"Movie #{liked_mid}")
                    similar_to_liked.append({
                        "title": liked_title,
                        "similarity": float(np.clip(sims[int(b_idx)], -1.0, 1.0)),
                    })

            if similar_to_liked:
                top_ref = similar_to_liked[0]
                reason = f"Similar to '{top_ref['title']}' that you rated high (cosine sim: {top_ref['similarity']:.2f})"
            elif genres:
                reason = f"Recommended based on NCF collaborative patterns • Genres: {', '.join(genres[:2])}"
            else:
                reason = "Recommended based on NCF collaborative filtering score"

            results.append({
                "movie_id": mid,
                "title": title,
                "genres": genres,
                "score": round(raw_score, 4),
                "rating": _fallback_rating_for_movie(mid, meta),
                "reason": reason,
                "similar_to_liked": similar_to_liked,
            })

        return results

    def recommend_by_movie(self, seed_movie_id, top_k=5, excluded_movie_ids=None):
        seed_movie_id = int(seed_movie_id)
        if seed_movie_id not in self.movie_id_to_idx:
            raise ValueError(f"Unknown movie_id: {seed_movie_id}")

        excluded = set(int(x) for x in (excluded_movie_ids or []))
        excluded.add(seed_movie_id)

        seed_idx = self.movie_id_to_idx[seed_movie_id]
        seed_meta = self.movie_lookup.get(seed_movie_id, {})
        seed_title = seed_meta.get("title", f"Movie #{seed_movie_id}")
        seed_genres = set(seed_meta.get("genres", []))
        seed_tokens = _title_tokens(seed_title)

        is_family_or_anim = bool(seed_genres & {"Animation", "Children"})
        clashing_with_family = {"Horror", "Crime", "Film-Noir", "War", "Thriller"}

        seed_vec = self.item_embeddings_norm[seed_idx]
        emb_sims = np.dot(self.item_embeddings_norm, seed_vec)

        scored_candidates = []
        for idx in range(len(emb_sims)):
            cand_mid = int(self.idx_to_movie_id[int(idx)])
            if cand_mid in excluded:
                continue

            cand_meta = self.movie_lookup.get(cand_mid, {})
            cand_title = cand_meta.get("title", f"Movie #{cand_mid}")
            cand_genres = set(cand_meta.get("genres", []))
            emb_sim = float(np.clip(emb_sims[int(idx)], -1.0, 1.0))

            if is_family_or_anim and (cand_genres & clashing_with_family):
                continue

            if seed_genres and cand_genres:
                overlap = len(seed_genres & cand_genres)
                union = len(seed_genres | cand_genres)
                jaccard = (overlap / union) if union else 0.0
                coverage = overlap / max(len(seed_genres), 1)
                genre_sim = 0.65 * jaccard + 0.35 * coverage

                if overlap == 0:
                    genre_sim *= 0.25
                elif is_family_or_anim and ("Animation" in seed_genres and "Animation" in cand_genres):
                    genre_sim = min(1.0, genre_sim + 0.15)
            else:
                genre_sim = 0.0

            cand_tokens = _title_tokens(cand_title)
            title_bonus = 0.05 if (seed_tokens & cand_tokens) else 0.0

            blended_sim = 0.70 * emb_sim + 0.30 * genre_sim + title_bonus
            scored_candidates.append((blended_sim, emb_sim, cand_mid, cand_meta, list(cand_genres)))

        scored_candidates.sort(key=lambda x: x[0], reverse=True)

        results = []
        for blended_sim, emb_sim, cand_mid, cand_meta, cand_genres in scored_candidates[:top_k]:
            shared_genres = [g for g in cand_genres if g in seed_genres]
            reason = f"Matches '{seed_title}' style"
            if shared_genres:
                reason += f" • {', '.join(shared_genres[:3])}"
            reason += f" (cosine sim: {emb_sim:.2f})"

            results.append({
                "movie_id": cand_mid,
                "title": cand_meta.get("title", f"Movie #{cand_mid}"),
                "genres": cand_genres,
                "similarity": round(blended_sim, 3),
                "rating": _fallback_rating_for_movie(cand_mid, cand_meta),
                "reason": reason,
                "seed_movie": seed_title,
                "similar_to_liked": [{"title": seed_title, "similarity": round(emb_sim, 2)}],
            })

        return results

    def recommend_for_pair(self, movie_id_a, movie_id_b, top_k=6, excluded=None):
        movie_id_a = int(movie_id_a)
        movie_id_b = int(movie_id_b)
        if movie_id_a not in self.movie_id_to_idx or movie_id_b not in self.movie_id_to_idx:
            return []

        excluded_set = set(int(x) for x in (excluded or []))
        excluded_set.update([movie_id_a, movie_id_b])

        idx_a = self.movie_id_to_idx[movie_id_a]
        idx_b = self.movie_id_to_idx[movie_id_b]

        emb_a = self.item_embeddings_norm[idx_a]
        emb_b = self.item_embeddings_norm[idx_b]

        blend = emb_a + emb_b
        norm = float(np.linalg.norm(blend))
        if norm > 0.0:
            blend = blend / norm

        sim_a = np.clip(self.item_embeddings_norm @ emb_a, -1.0, 1.0)
        sim_b = np.clip(self.item_embeddings_norm @ emb_b, -1.0, 1.0)
        sim_blend = np.clip(self.item_embeddings_norm @ blend, -1.0, 1.0)

        min_sim = np.minimum(sim_a, sim_b)
        final_score = 0.6 * sim_blend + 0.4 * min_sim

        meta_a = self.movie_lookup.get(movie_id_a, {})
        meta_b = self.movie_lookup.get(movie_id_b, {})
        genres_a = set(meta_a.get("genres", []))
        genres_b = set(meta_b.get("genres", []))

        order = np.argsort(-final_score)
        results = []
        for idx in order:
            mid = int(self.idx_to_movie_id[int(idx)])
            if mid in excluded_set:
                continue
            meta = self.movie_lookup.get(mid, {})
            genres = list(meta.get("genres", []))
            genre_set = set(genres)
            shared_tags = []
            if genre_set & genres_a:
                shared_tags.append(next(iter(genre_set & genres_a)))
            if genre_set & genres_b and next(iter(genre_set & genres_b)) not in shared_tags:
                shared_tags.append(next(iter(genre_set & genres_b)))

            reason = "Closest bridge between both picks"
            if shared_tags:
                reason += f" • {', '.join(shared_tags[:2])}"

            results.append({
                "movie_id": mid,
                "title": meta.get("title", f"Movie #{mid}"),
                "genres": genres,
                "score": round(float(final_score[int(idx)]), 4),
                "match_a": round(float(max(0.0, sim_a[int(idx)]) * 100.0), 1),
                "match_b": round(float(max(0.0, sim_b[int(idx)]) * 100.0), 1),
                "rating": _fallback_rating_for_movie(mid, meta),
                "reason": reason,
            })
            if len(results) >= top_k:
                break

        return results