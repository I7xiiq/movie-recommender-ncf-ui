# Explainable Movie Recommender (NCF + Dark UI)

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)
![VS Code](https://img.shields.io/badge/VS%20Code-007ACC?style=for-the-badge&logo=visual-studio-code&logoColor=white)

Movie recommendation system built with **PyTorch Neural Collaborative Filtering (NCF)** trained on **MovieLens 10M** in **Google Colab**, featuring **Explainable Recommendations** and a **Dark Web UI** run locally via **VS Code** with instant **"Not Interested / Already Watched"** filtering.

---

## Tech Stack & Tools

- **Deep Learning & Training:** Python, PyTorch (`NN.Embedding`, `MLP` / `GMF` / `NeuMF`), Google Colab (GPU)
- **Data & EDA:** Pandas, NumPy, MovieLens 10M Dataset (~10M ratings, ~71.5k users, ~10.6k movies)
- **Explainability Layer:** Genre preference matching, high-rated similar movies, and similar-taste user signals
- **Local UI & Runtime:** VS Code, HTML / CSS / JavaScript + lightweight Python backend (Flask / FastAPI)
- **Version Control:** Git & GitHub (`https://github.com/I7xiiq/movie-recommender-ncf-ui.git`)

---

## Key Features

1. **Neural Collaborative Filtering (NCF):** Learns user–movie interaction patterns from MovieLens 10M in Google Colab without heavy local laptop training.
2. **Explainable Recommendations:** Displays a clear reason alongside each recommended movie (e.g., preferred genres like *Sci-Fi*, high ratings on similar movies, or similar user taste).
3. **Interactive Dark UI (VS Code):** Dark card-based layout inspired by chat/discovery interfaces, tailored for browsing recommendations cleanly.
4. **Instant "Not Interested / Already Watched" Action:** Removing or marking a movie as watched immediately hides the card, adds the movie ID to the session exclusion list, and pulls the next candidate without restarting or hitting external hosting.

---

## Project Structure

movie-recommender-ncf-ui/
├── notebooks/
│   └── train_ncf_movielens_10m.ipynb   # Data loading, EDA, preprocessing, NCF training & evaluation
├── backend/
│   ├── model.py                        # PyTorch NCF model definition
│   ├── explainability.py               # Generates clear reasons for each recommended movie
│   └── app.py                          # Local API / server serving recommendations & actions
├── frontend/
│   ├── index.html                      # Dark UI layout & movie cards
│   ├── style.css                       # Dark theme styling & card animations
│   └── app.js                          # Handles "Not Interested / Watched" & live card replacement
├── weights/                            # Trained model weights / sample artifacts (if tracked)
├── requirements.txt
└── README.md

---

## Workflow & How to Run Locally

### 1. Train & Export in Google Colab
1. Open `notebooks/train_ncf_movielens_10m.ipynb` in **Google Colab** and enable GPU acceleration.
2. Load **MovieLens 10M**, run EDA and ID mapping / train-test split, and train the PyTorch **NCF** model (start with a sample or 1M subset to verify the pipeline before full 10M training).
3. Save the trained model checkpoint and mappings, then download them to your local project folder.

### 2. Run the UI Locally in VS Code
1. Clone the repository:
   git clone https://github.com/I7xiiq/movie-recommender-ncf-ui.git
   cd movie-recommender-ncf-ui
2. Install dependencies:
   pip install -r requirements.txt
3. Start the local server from **VS Code** terminal and open the local URL in your browser to test user recommendations, explanation tags, and the **Not Interested / Already Watched** buttons.

---

## Notes

- **GitHub-Only Setup:** Designed to run locally on your machine from VS Code with no live cloud hosting required.
- **Large Files:** Raw **MovieLens 10M** files and large checkpoints should be kept out of Git if they exceed GitHub file limits, with dataset download links and reproduction steps documented clearly.
