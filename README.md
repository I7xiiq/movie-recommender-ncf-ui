<div align="center">

# REELIX

**Neural Movie Recommendation Engine — Built for Solo Discovery & Duo Match**

A full-stack movie recommender powered by Neural Collaborative Filtering (**NeuMF**), trained on **MovieLens 32M**, featuring explainable recommendations, two-person taste blending, and a live poster/rating resolution pipeline.

![Python](https://img.shields.io/badge/Python-3.10+-111111?style=flat-square&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-NeuMF-111111?style=flat-square&logo=pytorch&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-REST%20API-111111?style=flat-square&logo=flask&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-111111?style=flat-square&logo=javascript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-111111?style=flat-square&logo=docker&logoColor=white)

[Features](#features) &bull; [Architecture](#architecture) &bull; [Quick Start](#quick-start) &bull; [API Reference](#api-reference) &bull; [Docker](#docker) &bull; [Author](#author)

</div>

---

<!-- Add screenshots to docs/ and uncomment:
![Login](docs/login.png)
![Dashboard](docs/dashboard.png)
![Duo Match](docs/duo.png)
-->

## Features

| Feature | Description |
| :--- | :--- |
| **Movie-to-Movie Recommendations** | Ranks similar titles using L2-normalized NeuMF item embeddings blended with genre overlap and title token signals. |
| **Duo Match (2 Movies)** | Accepts one pick from each of two viewers, blends both vectors, and returns the closest middle-ground films with per-movie match percentages and live poster previews. |
| **Explainable Picks** | Every recommendation includes a clear reason, shared genre context, or cosine similarity score. |
| **Category Explorer** | Curated top picks across Action, Comedy, Drama, Thriller, Sci-Fi, Animation, and Horror. |
| **Live Interactive Feed** | Mark any title as **Skip** or **Watched** to exclude it and automatically slide in a fresh replacement. |
| **Instant Autocomplete** | Real-time title search with genre hints while typing. |
| **Verified Poster & Rating Pipeline** | Resolves posters and ratings on demand via TMDB, OMDb, and IMDb with ID-first lookup, strict Jaccard title matching (`>= 0.75`), release-year validation (`±1 year`), and local JSON caching (`posters_cache_v2.json`). |
| **Authenticated Entry** | Responsive 3D poster-wall login interface backed by signed `HttpOnly` Flask sessions, CSRF tokens, IP rate limiting, and client/server password strength enforcement (Sandbox Mode enabled by default). |

---

## Architecture

```mermaid
flowchart LR
    A[MovieLens 32M] --> B[NeuMF Training<br/>Google Colab]
    B --> C[Model Weights + Metadata Bundle]
    C --> D[Flask Backend API]
    D --> E[Web Interface<br/>Explore / Duo Match / Login]
    F[TMDB / OMDb / IMDb] --> D
    D --> G[Local Cache<br/>posters_cache_v2.json]
```

**NeuMF** combines two complementary neural branches:
- **GMF (Generalized Matrix Factorization):** Element-wise product of user and item embeddings to capture linear latent interactions.
- **MLP (Multi-Layer Perceptron):** Deep non-linear layers over a parallel set of user and item embeddings.

For **Similar Movies** and **Duo Match**, REELIX operates directly on the concatenated, normalized item embeddings, computing cosine similarity and vector blending in real time.

---

## Quick Start

**Prerequisites:** Python 3.10+ and [Git LFS](https://git-lfs.com/).

```bash
git lfs install
git clone [https://github.com/I7xiiq/movie-recommender-ncf-ui.git](https://github.com/I7xiiq/movie-recommender-ncf-ui.git)
cd movie-recommender-ncf-ui
pip install -r requirements.txt requests
python backend/app.py
```

Open `http://127.0.0.1:5000` in your browser.

- **Sandbox Login:** Any username is accepted along with a password of at least **Fair** strength (e.g., 6+ characters including a number, uppercase letter, or symbol).
- **Note on GitHub ZIP downloads:** Downloading the repository as a ZIP file may leave Git LFS pointer files in `weights/` instead of the actual model weights. Clone with `git lfs install` as shown above.

---

## Configuration

All environment variables are optional.

| Variable | Purpose |
| :--- | :--- |
| `TMDB_API_KEY` | Enables TMDB poster lookup (ID-based and title search) and `prefetch_posters.py`. |
| `OMDB_API_KEY` | Enables OMDb poster lookup and live IMDb ratings. |
| `REELIX_SECRET_KEY` | Persistent Flask session signing key across server restarts. |
| `REELIX_HTTPS` | Set to `1` to enforce `Secure` flag on session cookies over HTTPS. |

```powershell
# PowerShell example
$env:TMDB_API_KEY="your_tmdb_key"
$env:OMDB_API_KEY="your_omdb_key"
$env:REELIX_SECRET_KEY="your_strong_secret"
python backend/app.py
```

Without API keys, REELIX falls back to IMDb's suggestion endpoint for posters and displays MovieLens dataset averages scaled to `/10`.

---

## Docker

```bash
docker build -t reelix .
docker run -p 10000:10000 -e REELIX_SECRET_KEY="change_me" reelix
```

Then open `http://127.0.0.1:10000`.

---

## API Reference

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/api/csrf-token` | `GET` | Issues a session-bound CSRF token for authentication. |
| `/api/login` | `POST` | Validates CSRF token, rate limit, and credentials; starts session. |
| `/api/logout` | `POST` | Clears the active user session. |
| `/api/users` | `GET` | Returns sample dataset user IDs and catalog statistics. |
| `/api/search?q=` | `GET` | Searches movies by title. |
| `/api/recommend?user_id=` | `GET` | Generates NeuMF recommendations for a dataset user. |
| `/api/recommend-by-movie?movie_id=` | `GET` | Returns similar movies for a given `movie_id` or `title`. |
| `/api/recommend-duo?movie_a=&movie_b=` | `GET` | Returns blended recommendations for two selected movies. |
| `/api/category?category=` | `GET` | Returns top movies for a specific genre category. |
| `/api/poster?movie_id=&title=` | `GET` | Resolves and caches poster URL and rating metadata. |

---

## Project Structure

```text
├── backend/
│   ├── app.py                # Flask server, auth, REST API, poster pipeline
│   ├── explainability.py     # NeuMF inference, similarity & Duo Match engine
│   ├── model.py              # PyTorch NeuMF architecture
│   └── prefetch_posters.py   # Batch TMDB poster cache builder
├── frontend/
│   ├── login.html / .css / .js   # 3D poster-wall login UI
│   ├── index.html / app.js / style.css
│   └── duo.html / duo.js         # Duo Match interface
├── notebooks/                # Google Colab training notebook (MovieLens 32M)
├── weights/                  # Trained model checkpoint & bundle (Git LFS)
├── w2/                       # Lightweight 100k sample artifacts
├── Dockerfile
└── requirements.txt
```

To retrain the model, run the notebook in `notebooks/` on Google Colab with GPU enabled, then place the exported `.pt` and `.pkl` files inside `weights/`.

---

## Security & Limitations

- `DEMO_AUTH_MODE = True` is enabled by default for evaluation; set it to `False` in `backend/app.py` to enforce hashed credential verification against `USERS_DB`.
- Recommendation API endpoints are publicly accessible without requiring an active login session.
- Running `python backend/app.py` directly starts Flask in debug mode — use a production WSGI server (e.g., Gunicorn) for public deployment.
- Titles without a strict title/year match intentionally render a placeholder rather than displaying an incorrect poster.

---

## Credits

- **Dataset:** [MovieLens 32M](https://grouplens.org/datasets/movielens/) by GroupLens Research.
- **Metadata:** This product uses the TMDB API but is not endorsed or certified by TMDB.

---

<div align="center">

## Author

**Ahmed Magd**  
[GitHub (@I7xiiq)](https://github.com/I7xiiq)

</div>
