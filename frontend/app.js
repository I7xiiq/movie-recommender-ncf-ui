const API_BASE = (window.REELIX_API_BASE || "").replace(/\/+$/, "");

const categoryListEl = document.getElementById("category-list");
const seedPresetsEl = document.getElementById("seed-presets");
const newSessionBtn = document.getElementById("new-session-btn");
const quickPicksBtn = document.getElementById("quick-picks-btn");
const resetExcludedBtn = document.getElementById("reset-excluded-btn");
const excludedCountEl = document.getElementById("excluded-count");
const activeTopicTitleEl = document.getElementById("active-topic-title");
const statusBannerEl = document.getElementById("status-banner");
const feedStreamEl = document.getElementById("feed-stream");
const movieFormEl = document.getElementById("movie-form");
const movieInputEl = document.getElementById("movie-input");
const autocompleteBoxEl = document.getElementById("autocomplete-box");

const CATEGORIES = [
  "Action",
  "Comedy",
  "Drama",
  "Thriller",
  "Sci-Fi",
  "Animation",
  "Horror",
];

const PRESET_QUERIES = [
  "Terminator 2",
  "Matrix",
  "Jurassic Park",
  "Shawshank Redemption",
  "Silence of the Lambs",
  "Godfather",
];

let currentMode = "movie";
let currentSeedMovieId = null;
let currentSeedTitle = "";
let currentCategory = "";
let excludedMovieIds = new Set();
let searchTimer = null;

function apiUrl(path) {
  return `${API_BASE}${path}`;
}

function showStatus(msg) {
  statusBannerEl.textContent = msg;
  statusBannerEl.classList.remove("hidden");
}

function hideStatus() {
  statusBannerEl.textContent = "";
  statusBannerEl.classList.add("hidden");
}

function updateExcludedUI() {
  excludedCountEl.textContent = excludedMovieIds.size.toString();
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

function renderPosterFallback(boxEl, text = "No Poster Available") {
  const rankBadge = boxEl.querySelector(".rank-pill");
  const badgeHtml = rankBadge ? rankBadge.outerHTML : "";
  boxEl.innerHTML = `${badgeHtml}<span class="poster-placeholder">${escapeHtml(text)}</span>`;
}

async function loadPosterAndRating(item, boxEl, ratingEl) {
  const movieId = item.movie_id;
  const title = item.title;
  const yearText = extractYear(title);
  const initialRating = item.imdb_rating || item.rating || null;
  const initialSource = item.rating_source || (item.imdb_rating ? "IMDb" : "MovieLens");

  if (ratingEl) {
    ratingEl.innerHTML = formatMetaLine(initialRating, yearText, initialSource);
  }

  try {
    const params = new URLSearchParams({
      movie_id: String(movieId ?? ""),
      title: String(title ?? ""),
    });
    const res = await fetch(apiUrl(`/api/poster?${params.toString()}`));
    if (!res.ok) {
      renderPosterFallback(boxEl);
      return;
    }
    const data = await res.json();

    const finalRating = data.imdb_rating || initialRating;
    const finalSource = data.imdb_rating ? "IMDb" : initialSource;
    if (ratingEl) {
      ratingEl.innerHTML = formatMetaLine(finalRating, yearText, finalSource);
    }

    if (data.poster_url) {
      const rankBadge = boxEl.querySelector(".rank-pill");
      const badgeHtml = rankBadge ? rankBadge.outerHTML : "";
      boxEl.innerHTML = `${badgeHtml}<img class="poster-img" src="${escapeHtml(data.poster_url)}" alt="${escapeHtml(title)}" loading="lazy" referrerpolicy="no-referrer" />`;
      const imgEl = boxEl.querySelector("img.poster-img");
      if (imgEl) {
        imgEl.addEventListener("error", () => renderPosterFallback(boxEl), { once: true });
      }
    } else {
      renderPosterFallback(boxEl);
    }
  } catch {
    renderPosterFallback(boxEl);
  }
}

function reindexRow(rowEl) {
  const tiles = rowEl.querySelectorAll(".movie-tile");
  tiles.forEach((tile, idx) => {
    const badge = tile.querySelector(".rank-pill");
    if (badge) badge.textContent = String(idx + 1);
  });
}

function createMovieTile(item, rankNumber) {
  const tile = document.createElement("article");
  tile.className = "movie-tile";
  tile.dataset.movieId = item.movie_id;

  const yearText = extractYear(item.title);
  const initialRating = item.imdb_rating || item.rating || null;
  const initialSource = item.rating_source || (item.imdb_rating ? "IMDb" : "MovieLens");

  tile.innerHTML = `
    <div>
      <div class="poster-frame" data-poster-frame>
        <span class="rank-pill">${rankNumber}</span>
        <span class="poster-placeholder">Loading poster...</span>
      </div>
      <div class="tile-body">
        <div class="tile-meta-line" data-meta-line>
          ${formatMetaLine(initialRating, yearText, initialSource)}
        </div>
        <div class="tile-title">${escapeHtml(item.title)}</div>
        <div class="tile-reason">${escapeHtml(item.reason || "")}</div>
      </div>
    </div>
    <div class="tile-body" style="padding-top: 0;">
      <div class="tile-actions">
        <button class="tile-btn" type="button" data-action="skip" data-id="${item.movie_id}">Skip</button>
        <button class="tile-btn" type="button" data-action="watched" data-id="${item.movie_id}">Watched</button>
      </div>
    </div>
  `;

  const frame = tile.querySelector("[data-poster-frame]");
  const metaLine = tile.querySelector("[data-meta-line]");
  loadPosterAndRating(item, frame, metaLine);
  return tile;
}

function appendUserMessage(text) {
  const row = document.createElement("div");
  row.className = "user-bubble-row";
  row.innerHTML = `<div class="user-bubble">${escapeHtml(text)}</div>`;
  feedStreamEl.appendChild(row);
}

function appendRecommendationBlock({ mode, seedMovieId, seedTitle, category, leadText, items }) {
  const block = document.createElement("section");
  block.className = "assistant-block";
  block.dataset.mode = mode;
  if (seedMovieId !== null && seedMovieId !== undefined) block.dataset.seedMovieId = seedMovieId;
  if (seedTitle) block.dataset.seedTitle = seedTitle;
  if (category) block.dataset.category = category;

  const lead = document.createElement("div");
  lead.className = "assistant-lead";
  lead.textContent = leadText;
  block.appendChild(lead);

  const row = document.createElement("div");
  row.className = "horizontal-cards-row";

  items.forEach((item, index) => {
    const tile = createMovieTile(item, index + 1);
    row.appendChild(tile);
  });

  block.appendChild(row);

  const footer = document.createElement("div");
  footer.className = "assistant-footer-actions";
  footer.innerHTML = `
    <button class="inline-link-btn" type="button" data-copy-list="1">Copy list</button>
    <button class="inline-link-btn" type="button" data-retry-block="1">Try again</button>
  `;

  footer.querySelector("[data-copy-list]").addEventListener("click", async () => {
    const titles = Array.from(row.querySelectorAll(".tile-title")).map(
      (el, idx) => `${idx + 1}. ${el.textContent.trim()}`
    );
    try {
      await navigator.clipboard.writeText(titles.join("\n"));
    } catch {
    }
  });

  footer.querySelector("[data-retry-block]").addEventListener("click", async () => {
    if (mode === "category" && category) {
      await runCategoryRecommendation(category, { showBubble: false });
    } else {
      await runSeedRecommendation({ movieId: seedMovieId, titleQuery: seedTitle, showBubble: false });
    }
  });

  block.appendChild(footer);
  feedStreamEl.appendChild(block);
  feedStreamEl.scrollTop = feedStreamEl.scrollHeight;
}

async function fetchReplacementMovie(blockEl) {
  const rowEl = blockEl.querySelector(".horizontal-cards-row");
  if (!rowEl) return;

  const visibleIds = Array.from(rowEl.querySelectorAll(".movie-tile")).map((t) => Number(t.dataset.movieId));
  const combinedExcluded = new Set([...excludedMovieIds, ...visibleIds]);
  const blockMode = blockEl.dataset.mode || currentMode;

  try {
    let url = "";
    if (blockMode === "category") {
      const cat = blockEl.dataset.category || currentCategory;
      if (!cat) return;
      const params = new URLSearchParams({
        category: cat,
        top_k: "1",
        excluded: Array.from(combinedExcluded).join(","),
      });
      url = apiUrl(`/api/category?${params.toString()}`);
    } else {
      const seedId = blockEl.dataset.seedMovieId || currentSeedMovieId;
      const seedTitle = blockEl.dataset.seedTitle || currentSeedTitle;
      if (!seedId) return;
      const params = new URLSearchParams({
        movie_id: String(seedId),
        top_k: "1",
        excluded: Array.from(combinedExcluded).join(","),
      });
      if (seedTitle) params.set("title", seedTitle);
      url = apiUrl(`/api/recommend-by-movie?${params.toString()}`);
    }

    const res = await fetch(url);
    if (!res.ok) return;
    const data = await res.json();
    const newItem = (data.recommendations || [])[0];
    if (!newItem) return;

    const newTile = createMovieTile(newItem, rowEl.children.length + 1);
    rowEl.appendChild(newTile);
    reindexRow(rowEl);
  } catch {
  }
}

function setActiveCategoryButton(categoryName) {
  const buttons = categoryListEl.querySelectorAll(".category-btn");
  buttons.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.category === categoryName);
  });
}

async function runCategoryRecommendation(categoryName, { showBubble = true } = {}) {
  hideStatus();
  autocompleteBoxEl.classList.add("hidden");

  currentMode = "category";
  currentCategory = categoryName;
  setActiveCategoryButton(categoryName);

  const params = new URLSearchParams({
    category: categoryName,
    top_k: "5",
    excluded: Array.from(excludedMovieIds).join(","),
  });

  try {
    const res = await fetch(apiUrl(`/api/category?${params.toString()}`));
    const data = await res.json();
    if (!res.ok) {
      showStatus(data.error || `Could not load ${categoryName} movies.`);
      return;
    }

    activeTopicTitleEl.textContent = `Category: ${categoryName}`;
    if (showBubble) {
      appendUserMessage(`Category: ${categoryName}`);
    }
    appendRecommendationBlock({
      mode: "category",
      category: categoryName,
      leadText: `Top ${categoryName} picks for you:`,
      items: data.recommendations || [],
    });
  } catch (err) {
    showStatus(`Network error: ${err.message}`);
  }
}

async function runSeedRecommendation({ movieId = null, titleQuery = "", showBubble = true }) {
  hideStatus();
  autocompleteBoxEl.classList.add("hidden");
  currentMode = "movie";
  setActiveCategoryButton("");

  const params = new URLSearchParams({
    top_k: "5",
    excluded: Array.from(excludedMovieIds).join(","),
  });
  if (movieId !== null) params.set("movie_id", String(movieId));
  if (titleQuery) params.set("title", titleQuery);

  try {
    const res = await fetch(apiUrl(`/api/recommend-by-movie?${params.toString()}`));
    const data = await res.json();
    if (!res.ok) {
      showStatus(data.error || "Could not find matching recommendations.");
      return;
    }

    currentSeedMovieId = data.seed_movie_id;
    currentSeedTitle = data.seed_title;
    activeTopicTitleEl.textContent = `Similar to: ${currentSeedTitle}`;

    if (showBubble) {
      appendUserMessage(titleQuery || currentSeedTitle);
    }
    appendRecommendationBlock({
      mode: "movie",
      seedMovieId: currentSeedMovieId,
      seedTitle: currentSeedTitle,
      leadText: `Here are top picks similar to "${currentSeedTitle}":`,
      items: data.recommendations || [],
    });
  } catch (err) {
    showStatus(`Network error: ${err.message}`);
  }
}

async function handleSearchInput(val) {
  const q = val.trim();
  if (q.length < 2) {
    autocompleteBoxEl.classList.add("hidden");
    autocompleteBoxEl.innerHTML = "";
    return;
  }

  try {
    const res = await fetch(apiUrl(`/api/search?q=${encodeURIComponent(q)}&limit=7`));
    const data = await res.json();
    const results = data.results || [];
    if (!results.length) {
      autocompleteBoxEl.classList.add("hidden");
      return;
    }

    autocompleteBoxEl.innerHTML = results
      .map(
        (m) => `
        <button class="autocomplete-item" type="button" data-pick-id="${m.movie_id}" data-pick-title="${escapeHtml(m.title)}">
          <span>${escapeHtml(m.title)}</span>
          <span class="muted">${escapeHtml((m.genres || []).slice(0, 2).join(", "))}</span>
        </button>
      `
      )
      .join("");
    autocompleteBoxEl.classList.remove("hidden");
  } catch {
    autocompleteBoxEl.classList.add("hidden");
  }
}

function renderCategories() {
  categoryListEl.innerHTML = "";
  CATEGORIES.forEach((cat) => {
    const btn = document.createElement("button");
    btn.className = "category-btn";
    btn.type = "button";
    btn.dataset.category = cat;
    btn.textContent = cat;
    btn.addEventListener("click", async () => {
      await runCategoryRecommendation(cat, { showBubble: true });
    });
    categoryListEl.appendChild(btn);
  });
}

function renderPresets() {
  seedPresetsEl.innerHTML = "";
  PRESET_QUERIES.forEach((q) => {
    const btn = document.createElement("button");
    btn.className = "preset-btn";
    btn.type = "button";
    btn.textContent = q;
    btn.addEventListener("click", async () => {
      movieInputEl.value = q;
      await runSeedRecommendation({ titleQuery: q, showBubble: true });
    });
    seedPresetsEl.appendChild(btn);
  });
}

async function init() {
  renderCategories();
  renderPresets();
  await runSeedRecommendation({ titleQuery: "Fight Club", showBubble: true });
}

movieInputEl.addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  const val = e.target.value;
  searchTimer = setTimeout(() => handleSearchInput(val), 180);
});

autocompleteBoxEl.addEventListener("click", async (e) => {
  const itemBtn = e.target.closest("[data-pick-id]");
  if (!itemBtn) return;
  const pickId = Number(itemBtn.dataset.pickId);
  const pickTitle = itemBtn.dataset.pickTitle;
  movieInputEl.value = pickTitle;
  autocompleteBoxEl.classList.add("hidden");
  await runSeedRecommendation({ movieId: pickId, titleQuery: pickTitle, showBubble: true });
});

movieFormEl.addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = movieInputEl.value.trim();
  if (!q) return;
  movieInputEl.value = "";
  await runSeedRecommendation({ titleQuery: q, showBubble: true });
});

feedStreamEl.addEventListener("click", async (e) => {
  const actionBtn = e.target.closest("button[data-action]");
  if (!actionBtn) return;

  const mid = Number(actionBtn.dataset.id);
  const tile = actionBtn.closest(".movie-tile");
  const blockEl = actionBtn.closest(".assistant-block");
  const rowEl = actionBtn.closest(".horizontal-cards-row");

  excludedMovieIds.add(mid);
  updateExcludedUI();

  if (tile) tile.remove();
  if (rowEl) reindexRow(rowEl);
  if (blockEl) {
    await fetchReplacementMovie(blockEl);
  }
});

resetExcludedBtn.addEventListener("click", async () => {
  excludedMovieIds.clear();
  updateExcludedUI();
  if (currentMode === "category" && currentCategory) {
    await runCategoryRecommendation(currentCategory, { showBubble: false });
  } else if (currentSeedMovieId !== null) {
    await runSeedRecommendation({ movieId: currentSeedMovieId, titleQuery: currentSeedTitle, showBubble: false });
  }
});

newSessionBtn.addEventListener("click", () => {
  feedStreamEl.innerHTML = "";
  excludedMovieIds.clear();
  updateExcludedUI();
  setActiveCategoryButton("");
  currentMode = "movie";
  movieInputEl.value = "";
  movieInputEl.focus();
  activeTopicTitleEl.textContent = "Type a movie to start";
});

quickPicksBtn.addEventListener("click", async () => {
  await runSeedRecommendation({ titleQuery: "Matrix", showBubble: true });
});

init();