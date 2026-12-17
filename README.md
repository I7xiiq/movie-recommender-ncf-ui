# REELIX

**REELIX** is a full-stack movie recommendation web application powered by a **PyTorch Neural Collaborative Filtering (NeuMF)** model paired with a **Flask** backend and a responsive dark dashboard frontend. It supports movie-to-movie similarity discovery, 7-category browsing, automatic poster/rating lookup with local caching, and live card replacement when skipping or marking movies as watched.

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
  <img src="https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white" alt="Git" />
  <img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" />
</p>

---

## Key Features

* **Movie-to-Movie Recommendations (`/api/recommend-by-movie`):** Combines normalized `NeuMF` item embeddings with genre overlap and title token signals to recommend closely related titles.
* **7 Interactive Categories (`/api/category`):** Instant filtering across **Action**, **Comedy**, **Drama**, **Thriller**, **Sci-Fi**, **Animation**, and **Horror**.
* **Dynamic Feed & Replenishment:** Clicking **Skip** or **Watched** excludes the movie from the current session, removes its card, and fetches a replacement card so the 5-card row stays full.
* **Metadata & Caching (`/api/poster`):** Fetches poster URLs and rating data on demand and caches results in `backend/posters_cache.json` to avoid repeated external requests.
* **Live Title Autocomplete (`/api/search`):** Instant search suggestions as you type a movie title.

---

## Project Structure

```text
movie-recommender-ncf-ui/
├── backend/
│   ├── app.py              # Flask server and REST API endpoints
│   ├── explainability.py   # Artifact loader, NeuMF similarity & category engine
│   ├── model.py            # NeuMF PyTorch architecture and device resolver
│   └── posters_cache.json  # Cached poster URLs and ratings (ignored in git)
├── frontend/
│   ├── index.html          # Main application layout
│   ├── style.css           # Dark theme and layout styles
│   └── app.js              # Client state, rendering, search, and actions
├── notebooks/
│   └── train_ncf_movielens_10m-v3.ipynb
├── weights/
│   ├── ncf_best_sample_100k.pt
│   └── ncf_bundle_sample_100k_v2.pkl
└── requirements.txt
```

---

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Backend Server
From the project root:
```bash
python backend/app.py
```
Or from inside `backend/`:
```bash
python app.py
```

Open **`http://127.0.0.1:5000`** in your browser.

---

## Optional Environment Variables

You can optionally configure external API keys before running `app.py`:

```powershell
# PowerShell
$env:OMDB_API_KEY="your_omdb_api_key"
$env:TMDB_API_KEY="your_tmdb_api_key"
python backend/app.py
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
| `/api/poster` | `GET` | Resolves and caches poster URL and rating metadata for a movie |

---

## Author

**BY | AHMED MAGD**
