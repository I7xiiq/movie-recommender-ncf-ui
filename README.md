# REELIX

**REELIX** is a full-stack movie recommendation web application powered by a **PyTorch Neural Collaborative Filtering (NeuMF)** model trained on **MovieLens 32M**, a **Flask** backend, and a responsive dark dashboard frontend optimized for both desktop and mobile devices. It supports movie-to-movie similarity discovery, 7-category browsing, automatic poster/IMDb rating lookup with local caching, and live card replacement when skipping or marking movies as watched.

<!-- Add a screenshot: save it as docs/screenshot.png, then uncomment the next line -->
<!-- ![REELIX Dashboard](docs/screenshot.png) -->

---

## Tech Stack

<p align="left">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white" alt="PyTorch" />
  <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask" />
  <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white" alt="NumPy" />
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white" alt="HTML5" />
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white" alt="CSS3" />
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Git_LFS-F05032?style=for-the-badge&logo=git&logoColor=white" alt="Git LFS" />
  <img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" />
</p>

---

## Key Features

- **Movie-to-Movie Recommendations (`/api/recommend-by-movie`):** Combines normalized `NeuMF` item embeddings with genre overlap and title token signals to recommend closely related titles.
- **Explainable Results:** Each recommendation includes a clear reason, such as similarity to a movie you rated high or a matching preferred genre.
- **7 Interactive Categories (`/api/category`):** Instant filtering across **Action**, **Comedy**, **Drama**, **Thriller**, **Sci-Fi**, **Animation**, and **Horror**.
- **Dynamic Feed & Replenishment:** Clicking **Skip** or **Watched** excludes the movie from the current session, removes its card, and fetches a replacement so the 5-card row stays full.
- **Smart Ratings & Poster Caching (`/api/poster`):** Fetches poster URLs and IMDb ratings on demand and caches them in `backend/posters_cache.json`. Automatically distinguishes **IMDb (`X/10`)** ratings from **MovieLens (`ML X/5`)** fallbacks.
- **Live Title Autocomplete (`/api/search`):** Instant search suggestions as you type a movie title.
- **Mobile-Responsive Dark UI:** Adaptive layout featuring horizontal swipeable category/preset bars and responsive card grids across desktop, tablet, and mobile screens.

---

## How It Works

1. **Training (Google Colab):** The notebook trains a NeuMF model (GMF + MLP) on **MovieLens 32M** with a per-user chronological train / validation / test split, then exports the best checkpoint and a bundle with ID mappings, movie metadata, and each user's seen movies.
2. **Serving (Flask):** `explainability.py` loads the bundle, computes item similarity from the learned embeddings, and ranks candidates for a user, a movie, or a category.
3. **UI:** The frontend calls the REST API, renders movie cards with clear rating sources, and maintains a per-session exclusion list for skipped and watched movies.

> **Note:** The trained model weights (`weights/ncf_best_ml32m.pt` and `weights/ncf_bundle_ml32m_v2.pkl`) are tracked using **Git LFS**. Make sure Git LFS is installed before cloning.

---

## Project Structure

```text
movie-recommender-ncf-ui/
├── backend/
│   ├── app.py              # Flask server and REST API endpoints
│   ├── explainability.py   # Artifact loader, NeuMF similarity & category engine
│   ├── model.py            # NeuMF PyTorch architecture and device resolver
│   ├── prefetch_posters.py # Helper script to pre-populate poster cache
│   └── posters_cache.json  # Cached poster URLs and ratings
├── frontend/
│   ├── index.html          # Main application layout
│   ├── style.css           # Responsive dark lime-accent theme
│   └── app.js              # Client state, rendering, search, ratings & actions
├── notebooks/
│   └── train_ncf_movielens_32m_colab (1).ipynb
├── weights/
│   ├── ncf_best_ml32m.pt
│   └── ncf_bundle_ml32m_v2.pkl
├── Dockerfile              # Container setup for Hugging Face Spaces / Render
├── .gitattributes          # Git LFS tracking rules
└── requirements.txt
```

---

## Quick Start

### 1. Clone with Git LFS & Install Dependencies
```bash
git lfs install
git clone [https://github.com/I7xiiq/movie-recommender-ncf-ui.git](https://github.com/I7xiiq/movie-recommender-ncf-ui.git)
cd movie-recommender-ncf-ui
pip install -r requirements.txt
```

### 2. Run the Backend Server
From the project root:
```bash
python backend/app.py
```
Open **`http://127.0.0.1:5000`** in your browser.

### 3. Retrain the Model (optional)
Open `notebooks/train_ncf_movielens_32m_colab (1).ipynb` in **Google Colab** with a GPU, run all cells, and place the generated `.pt` and `.pkl` files inside `weights/`.

---

## Optional Environment Variables

IMDb ratings and posters require an API key. Without one, cards still display MovieLens ratings (`ML X/5`). Set one or both before running `app.py`:

```powershell
# PowerShell
$env:OMDB_API_KEY="your_omdb_api_key"
$env:TMDB_API_KEY="your_tmdb_api_key"
python backend/app.py
```

---

## Deployment & Public Sharing

Because **REELIX** runs a live PyTorch model and Flask backend, it cannot be hosted directly on static **GitHub Pages**. You can run or share it using:

### Option A: Docker (Hugging Face Spaces / Render / Local)
```bash
docker build -t reelix .
docker run -p 5000:5000 -e OMDB_API_KEY="your_omdb_api_key" reelix
```

### Option B: Temporary Public Link (Cloudflare Tunnel)
With `backend/app.py` running on port `5000`:
```powershell
cloudflared tunnel --url [http://127.0.0.1:5000](http://127.0.0.1:5000) --protocol http2
```

---

## API Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Serves the frontend dashboard |
| `/api/users` | `GET` | Returns bundle metadata, movie count, and available user IDs |
| `/api/search?q=...` | `GET` | Searches movies by title substring |
| `/api/recommend-by-movie` | `GET` | Returns similar movies for a given `movie_id` or `title` |
| `/api/category` | `GET` | Returns movies matching a selected category (`Action`, `Comedy`, etc.) |
| `/api/recommend` | `GET` | Returns personalized `NeuMF` recommendations for a `user_id` |
| `/api/poster` | `GET` | Resolves and caches poster URL and IMDb rating metadata for a movie |

---

## Data & Credits

- Dataset: [MovieLens 32M](https://grouplens.org/datasets/movielens/32m/) by GroupLens. Raw dataset files are not included in this repository.
- Poster and rating data may come from OMDb or TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.

---

## Author

**BY | AHMED MAGD**
