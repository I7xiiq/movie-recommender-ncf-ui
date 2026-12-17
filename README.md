# Explainable Movie Recommender (NCF + Dark UI)

<p>
  <img src="assets/icons/python.png" alt="Python" width="38" height="38" />
  <img src="assets/icons/pytorch.png" alt="PyTorch" width="38" height="38" />
  <img src="assets/icons/css3.png" alt="CSS3" width="38" height="38" />
  <img src="assets/icons/html5.png" alt="HTML5" width="38" height="38" />
  <img src="assets/icons/javascript.png" alt="JavaScript" width="38" height="38" />
  <img src="assets/icons/git.png" alt="Git" width="38" height="38" />
  <img src="assets/icons/vscode.png" alt="VS Code" width="38" height="38" />
</p>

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
├── assets/
│   └── icons/                          # Local icon images (python.png, pytorch.png, css3.png, html5.png, javascript.png, git.png, vscode.png)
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
