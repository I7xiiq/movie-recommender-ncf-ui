# Explainable Movie Recommender (NCF + Dark UI)

<p align="center">
  <img src="https://go-skill-icons.vercel.app/api/icons?i=py,pytorch,numpy,pandas,googlecolab,flask,html,css,js,git,github,vscode&theme=dark" alt="Tech Stack" />
</p>

A movie recommendation system built with **PyTorch Neural Collaborative Filtering (NCF)** on **MovieLens 10M**. It explains why each movie is recommended and runs locally through a **dark web UI** with instant **Not Interested / Already Watched** filtering.

## Key Features

- **Neural Collaborative Filtering:** learns user–movie interaction patterns instead of relying on fixed rules.
- **Explainable recommendations:** each card shows a reason (preferred genres, similar highly rated movies, or users with similar taste).
- **Instant filtering:** *Not Interested / Already Watched* hides the card, excludes the movie for the session and loads a replacement.
- **Dark UI:** sidebar for user selection and filters, with clean movie cards.

## Tech Stack

| Area | Tools |
|---|---|
| Training | Python, PyTorch (Embedding, GMF / MLP / NeuMF), Google Colab (T4 GPU) |
| Data & EDA | Pandas, NumPy |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Tools | VS Code, Git, GitHub |

## Dataset

**MovieLens 10M:** about 10M ratings, 71.5k users, 10.6k movies and 95.5k tags. It does not include movie posters.

## Notebook Pipeline

1. Setup and random seeds
2. Load dataset
3. EDA (missing values, rating distribution, sparsity)
4. Preprocessing and train/validation/test split
5. PyTorch Dataset and DataLoader
6. NCF model
7. Training with best-checkpoint saving
8. Evaluation on test data
9. Explainable recommendations

## Project Structure

```text
movie-recommender-ncf-ui/
├── notebooks/
│   └── train_ncf_movielens_10m.ipynb
├── backend/
│   ├── app.py
│   ├── model.py
│   └── explainability.py
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── weights/
├── requirements.txt
└── README.md
```

## How to Run

### 1. Train in Google Colab

Open `notebooks/train_ncf_movielens_10m.ipynb`, enable the GPU and run all cells. Test on a small sample first, then train on the full 10M. Download the checkpoint and ID mappings into `weights/`.

### 2. Run locally

```bash
git clone https://github.com/I7xiiq/movie-recommender-ncf-ui.git
cd movie-recommender-ncf-ui
pip install -r requirements.txt
python backend/app.py
```

Then open the local URL shown in the terminal.

## Notes

- Runs locally only; no cloud hosting is required.
- Raw MovieLens files and large checkpoints are not committed to Git.
