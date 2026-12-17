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

- **Deep Learning & Training:** Python, PyTorch (`nn.Embedding`, `MLP` / `GMF` / `NeuMF`), Google Colab (GPU)
- **Data & EDA:** Pandas, NumPy, MovieLens 10M (~10M ratings, ~71.5k users, ~10.6k movies, ~95.5k tags)
- **Explainability Layer:** Genre preference matching, highly rated similar movies, and similar-taste user signals
- **Local UI & Runtime:** VS Code, HTML / CSS / JavaScript + lightweight Python backend (Flask)
- **Version Control:** Git & GitHub

---

## Key Features

1. **Neural Collaborative Filtering (NCF):** Learns user–movie interaction patterns from MovieLens 10M in Google Colab without heavy local laptop training.
2. **Explainable Recommendations:** Displays a clear reason alongside each recommended movie (e.g., preferred genres like *Sci-Fi*, high ratings on similar movies, or similar user taste).
3. **Interactive Dark UI:** Dark card-based layout with a sidebar for user selection and filters.
4. **Instant "Not Interested / Already Watched" Action:** Hides the card, adds the movie ID to the session exclusion list, and pulls the next candidate without restarting.

---

## Notebook Pipeline

1. Setup, GPU and random seeds
2. Load MovieLens 10M
3. EDA (missing values, rating distribution, sparsity)
4. ID mapping and train / validation / test split
5. PyTorch `Dataset` and `DataLoader`
6. NCF model
7. Training with best-checkpoint saving
8. Evaluation on test data
9. Explainable recommendations

---

## Project Structure

```text
movie-recommender-ncf-ui/
├── notebooks/
│   └── train_ncf_movielens_10m.ipynb   # Data loading, EDA, preprocessing, training & evaluation
├── backend/
│   ├── model.py                        # PyTorch NCF model definition
│   ├── explainability.py               # Generates a reason for each recommendation
│   └── app.py                          # Local Flask server for recommendations & actions
├── frontend/
│   ├── index.html                      # Dark UI layout & movie cards
│   ├── style.css                       # Dark theme styling & card animations
│   └── app.js                          # "Not Interested / Watched" & live card replacement
├── weights/                            # Trained model weights (if tracked)
├── requirements.txt
└── README.md
```

---

## Workflow & How to Run Locally

### 1. Train & Export in Google Colab

1. Open `notebooks/train_ncf_movielens_10m.ipynb` in **Google Colab** and enable GPU acceleration.
2. Run the notebook on a sample or 1M subset first to verify the pipeline, then train on the full 10M.
3. Save the model checkpoint and ID mappings, then download them into `weights/`.

### 2. Run the UI Locally in VS Code

```bash
git clone https://github.com/I7xiiq/movie-recommender-ncf-ui.git
cd movie-recommender-ncf-ui
pip install -r requirements.txt
python backend/app.py
```

Open the local URL shown in the terminal to test recommendations, explanation tags and the **Not Interested / Already Watched** buttons.

---

## Notes

- **Local Only:** Runs on your machine with no cloud hosting required.
- **Large Files:** Keep raw MovieLens files and large checkpoints out of Git, and document the download and reproduction steps.
- **Posters:** MovieLens 10M does not include movie posters.
