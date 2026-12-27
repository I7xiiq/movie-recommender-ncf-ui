const API_BASE = (window.REELIX_API_BASE || "").replace(/\/+$/, "");
const state = { a: null, b: null };

const errorBox = document.getElementById("duoError");
const findBtn = document.getElementById("findDuoBtn");
const resultsGrid = document.getElementById("duoResults");

function apiUrl(path) {
  return `${API_BASE}${path}`;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function extractYear(title) {
  const matches = Array.from(String(title || "").matchAll(/\((\d{4})\)/g));
  return matches.length ? matches[matches.length - 1][1] : "";
}

function formatMetaLine(ratingVal, yearText, sourceText = "") {
  const hasRating =
    ratingVal !== null &&
    ratingVal !== undefined &&
    String(ratingVal).trim() !== "" &&
    ratingVal !== "N/A";
  const ratingPart = hasRating
    ? `<span class="tile-star">&#9733;</span> ${escapeHtml(ratingVal)}/10${sourceText ? ` <span class="muted">(${escapeHtml(sourceText)})</span>` : ""}`
    : `<span class="muted">No rating</span>`;
  return `${ratingPart}${yearText ? ` &bull; ${escapeHtml(yearText)}` : ""}`;
}

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.style.display = "block";
}

function clearError() {
  errorBox.textContent = "";
  errorBox.style.display = "none";
}

function updateButton() {
  findBtn.disabled = !(state.a && state.b && state.a.movie_id !== state.b.movie_id);
}

async function fetchPosterData(movieId, title) {
  try {
    const params = new URLSearchParams({
      movie_id: String(movieId ?? ""),
      title: String(title ?? ""),
    });
    const res = await fetch(apiUrl(`/api/poster?${params.toString()}`));
    if (!res.ok) return { poster_url: null, imdb_rating: null };
    return await res.json();
  } catch {
    return { poster_url: null, imdb_rating: null };
  }
}

async function renderSelectedPreview(previewEl, movie) {
  previewEl.classList.remove("hidden");
  previewEl.innerHTML = `
    <div class="duo-preview-thumb">
      <span class="poster-placeholder">Loading...</span>
    </div>
    <div class="duo-preview-info">
      <div class="duo-preview-title">${escapeHtml(movie.title)}</div>
      <div class="duo-preview-genres">${escapeHtml((movie.genres || []).slice(0, 3).join(", "))}</div>
    </div>
  `;

  const data = await fetchPosterData(movie.movie_id, movie.title);
  const thumb = previewEl.querySelector(".duo-preview-thumb");
  if (!thumb) return;

  if (data.poster_url) {
    thumb.innerHTML = `<img src="${escapeHtml(data.poster_url)}" alt="${escapeHtml(movie.title)}" loading="lazy" referrerpolicy="no-referrer" />`;
    const img = thumb.querySelector("img");
    if (img) {
      img.addEventListener(
        "error",
        () => {
          thumb.innerHTML = `<span class="poster-placeholder">No Poster</span>`;
        },
        { once: true }
      );
    }
  } else {
    thumb.innerHTML = `<span class="poster-placeholder">No Poster</span>`;
  }
}

function setupAutocomplete(inputId, listId, selectedId, previewId, slot) {
  const input = document.getElementById(inputId);
  const list = document.getElementById(listId);
  const selected = document.getElementById(selectedId);
  const preview = document.getElementById(previewId);
  let timer = null;

  input.addEventListener("input", () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (q.length < 2) {
      list.style.display = "none";
      return;
    }
    timer = setTimeout(async () => {
      try {
        const res = await fetch(apiUrl(`/api/search?q=${encodeURIComponent(q)}&limit=8`));
        const data = await res.json();
        const items = data.results || [];
        list.innerHTML = "";
        if (!items.length) {
          list.style.display = "none";
          return;
        }
        items.forEach((movie) => {
          const div = document.createElement("div");
          div.className = "duo-suggestion-item";
          div.textContent = movie.title;
          div.addEventListener("click", () => {
            state[slot] = movie;
            input.value = movie.title;
            selected.textContent = `Selected: ${movie.title}`;
            list.style.display = "none";
            clearError();
            updateButton();
            renderSelectedPreview(preview, movie);
          });
          list.appendChild(div);
        });
        list.style.display = "block";
      } catch {
        showError("Could not search movies. Make sure the backend server is running.");
      }
    }, 220);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(`#${listId}`) && e.target !== input) {
      list.style.display = "none";
    }
  });
}

async function hydrateCardPoster(cardEl, movie) {
  const frame = cardEl.querySelector("[data-poster-frame]");
  const metaLine = cardEl.querySelector("[data-meta-line]");
  const yearText = extractYear(movie.title);
  const initialRating = movie.imdb_rating || movie.rating || null;
  const initialSource = movie.rating_source || (movie.imdb_rating ? "IMDb" : "MovieLens");

  const data = await fetchPosterData(movie.movie_id, movie.title);
  const finalRating = data.imdb_rating || initialRating;
  const finalSource = data.imdb_rating ? "IMDb" : initialSource;

  if (metaLine) {
    metaLine.innerHTML = formatMetaLine(finalRating, yearText, finalSource);
  }

  if (!frame) return;
  const rankBadge = frame.querySelector(".rank-pill");
  const badgeHtml = rankBadge ? rankBadge.outerHTML : "";

  if (data.poster_url) {
    frame.innerHTML = `${badgeHtml}<img class="poster-img" src="${escapeHtml(data.poster_url)}" alt="${escapeHtml(movie.title)}" loading="lazy" referrerpolicy="no-referrer" />`;
    const img = frame.querySelector("img.poster-img");
    if (img) {
      img.addEventListener(
        "error",
        () => {
          frame.innerHTML = `${badgeHtml}<span class="poster-placeholder">No Poster Available</span>`;
        },
        { once: true }
      );
    }
  } else {
    frame.innerHTML = `${badgeHtml}<span class="poster-placeholder">No Poster Available</span>`;
  }
}

setupAutocomplete("movieAInput", "movieASuggestions", "movieASelected", "movieAPreview", "a");
setupAutocomplete("movieBInput", "movieBSuggestions", "movieBSelected", "movieBPreview", "b");

findBtn.addEventListener("click", async () => {
  if (!state.a || !state.b) return;
  clearError();
  resultsGrid.innerHTML = "";
  findBtn.disabled = true;
  findBtn.textContent = "Finding matches...";

  try {
    const res = await fetch(
      apiUrl(`/api/recommend-duo?movie_a=${state.a.movie_id}&movie_b=${state.b.movie_id}&top_k=6`)
    );
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "Failed to fetch recommendations.");
      return;
    }

    const movies = data.results || [];
    movies.forEach((m, index) => {
      const yearText = extractYear(m.title);
      const initialRating = m.imdb_rating || m.rating || null;
      const initialSource = m.rating_source || (m.imdb_rating ? "IMDb" : "MovieLens");

      const card = document.createElement("article");
      card.className = "duo-card";
      card.innerHTML = `
        <div class="poster-frame" data-poster-frame>
          <span class="rank-pill">${index + 1}</span>
          <span class="poster-placeholder">Loading poster...</span>
        </div>
        <div class="duo-card-body">
          <div class="tile-meta-line" data-meta-line>
            ${formatMetaLine(initialRating, yearText, initialSource)}
          </div>
          <h3>${escapeHtml(m.title)}</h3>
          <div class="duo-genres">${escapeHtml(Array.isArray(m.genres) ? m.genres.join(", ") : "")}</div>
          <div class="duo-bars">
            <span>Match with ${escapeHtml(state.a.title)}: <strong>${m.match_a}%</strong></span>
            <span>Match with ${escapeHtml(state.b.title)}: <strong>${m.match_b}%</strong></span>
          </div>
        </div>
      `;
      resultsGrid.appendChild(card);
      hydrateCardPoster(card, m);
    });
  } catch {
    showError("Network error: could not reach /api/recommend-duo.");
  } finally {
    findBtn.textContent = "Find Movies for Both";
    updateButton();
  }
});