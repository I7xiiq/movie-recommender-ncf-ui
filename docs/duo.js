const API_BASE = (window.REELIX_API_BASE || "").replace(/\/+$/, "");
const state = { a: null, b: null };

const errorBox = document.getElementById("duoError");
const findBtn = document.getElementById("findDuoBtn");
const resultsGrid = document.getElementById("duoResults");

function apiUrl(path) {
  return `${API_BASE}${path}`;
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

function setupAutocomplete(inputId, listId, selectedId, slot) {
  const input = document.getElementById(inputId);
  const list = document.getElementById(listId);
  const selected = document.getElementById(selectedId);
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
        const items = data.results || data || [];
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

setupAutocomplete("movieAInput", "movieASuggestions", "movieASelected", "a");
setupAutocomplete("movieBInput", "movieBSuggestions", "movieBSelected", "b");

findBtn.addEventListener("click", async () => {
  if (!state.a || !state.b) return;
  clearError();
  resultsGrid.innerHTML = "";
  findBtn.disabled = true;
  findBtn.textContent = "Finding matches...";

  try {
    const url = apiUrl(`/api/recommend-duo?movie_a=${state.a.movie_id}&movie_b=${state.b.movie_id}&top_k=6`);
    const res = await fetch(url);
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "Failed to fetch recommendations.");
      return;
    }
    const movies = data.results || [];
    movies.forEach((m) => {
      const card = document.createElement("article");
      card.className = "duo-card";
      card.innerHTML = `
        <h3>${m.title}</h3>
        <div class="duo-genres">${Array.isArray(m.genres) ? m.genres.join(", ") : (m.genres || "")}</div>
        <div class="duo-bars">
          <span>Match with ${state.a.title}: <strong>${m.match_a}%</strong></span>
          <span>Match with ${state.b.title}: <strong>${m.match_b}%</strong></span>
        </div>
      `;
      resultsGrid.appendChild(card);
    });
  } catch {
    showError("Network error: could not reach /api/recommend-duo.");
  } finally {
    findBtn.textContent = "Find Movies for Both";
    updateButton();
  }
});
