const spotlight = document.getElementById("card-spotlight");
const authCard = document.getElementById("auth-card");
const form = document.getElementById("login-form");
const userInput = document.getElementById("username-input");
const passInput = document.getElementById("password-input");
const toggleBtn = document.getElementById("toggle-pass-btn");
const submitBtn = document.getElementById("submit-btn");
const btnText = submitBtn.querySelector(".btn-text");
const alertBox = document.getElementById("login-alert");
const strengthWrap = document.getElementById("strength-wrap");
const strengthText = document.getElementById("strength-text");
const bars = Array.from(document.querySelectorAll(".s-bar"));

let csrfToken = "";

document.addEventListener("mousemove", (e) => {
  const rect = spotlight.getBoundingClientRect();
  spotlight.style.setProperty("--mx", `${e.clientX - rect.left}px`);
  spotlight.style.setProperty("--my", `${e.clientY - rect.top}px`);
});

async function buildPosterWall() {
  const cols = [
    document.getElementById("col-1"),
    document.getElementById("col-2"),
    document.getElementById("col-3"),
    document.getElementById("col-4"),
  ];

  cols.forEach((col) => {
    for (let i = 0; i < 6; i++) {
      const tile = document.createElement("div");
      tile.className = "wall-tile";
      col.appendChild(tile);
    }
  });

  try {
    const [actRes, sciRes] = await Promise.all([
      fetch("/api/category?category=Action&top_k=12"),
      fetch("/api/category?category=Sci-Fi&top_k=12"),
    ]);
    const actData = actRes.ok ? await actRes.json() : { recommendations: [] };
    const sciData = sciRes.ok ? await sciRes.json() : { recommendations: [] };
    const movies = [...(actData.recommendations || []), ...(sciData.recommendations || [])].slice(0, 12);

    const posterUrls = await Promise.all(
      movies.map(async (m) => {
        try {
          const p = new URLSearchParams({ movie_id: String(m.movie_id), title: m.title });
          const r = await fetch(`/api/poster?${p.toString()}`);
          if (!r.ok) return null;
          const d = await r.json();
          return d.poster_url || null;
        } catch {
          return null;
        }
      })
    );

    const valid = posterUrls.filter(Boolean);
    if (!valid.length) return;

    cols.forEach((col, cIdx) => {
      const colTiles = Array.from(col.querySelectorAll(".wall-tile"));
      const half = 3;
      for (let i = 0; i < half; i++) {
        const url = valid[(cIdx * half + i) % valid.length];
        [colTiles[i], colTiles[i + half]].forEach((tile) => {
          if (!tile) return;
          const img = document.createElement("img");
          img.src = url;
          img.alt = "";
          img.loading = "lazy";
          img.referrerPolicy = "no-referrer";
          img.onload = () => img.classList.add("loaded");
          tile.appendChild(img);
        });
      }
    });
  } catch {
  }
}

async function fetchCsrfToken() {
  try {
    const res = await fetch("/api/csrf-token", { credentials: "same-origin" });
    if (res.ok) {
      const data = await res.json();
      csrfToken = data.csrf_token || "";
    }
  } catch {
    csrfToken = "";
  }
}

function showAlert(msg, isSuccess = false) {
  alertBox.textContent = msg;
  alertBox.classList.remove("hidden", "success");
  if (isSuccess) alertBox.classList.add("success");
}

function hideAlert() {
  alertBox.classList.add("hidden");
}

function triggerShake() {
  authCard.classList.remove("shake");
  void authCard.offsetWidth;
  authCard.classList.add("shake");
}

function getPasswordScore(pw) {
  let score = 0;
  if (pw.length >= 6) score++;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) score++;
  if (/\d/.test(pw)) score++;
  if (/[^A-Za-z0-9]/.test(pw)) score++;
  return score;
}

function evaluateStrength(pw) {
  if (!pw.length) {
    strengthWrap.classList.add("hidden");
    return 0;
  }
  strengthWrap.classList.remove("hidden");

  const score = getPasswordScore(pw);
  const levels = [
    { cls: "", label: "" },
    { cls: "weak", label: "Weak" },
    { cls: "fair", label: "Fair" },
    { cls: "good", label: "Good" },
    { cls: "strong", label: "Strong" },
  ];

  const active = Math.max(1, score);
  strengthText.textContent = levels[active].label;
  bars.forEach((bar, idx) => {
    bar.className = "s-bar";
    if (idx < active) bar.classList.add(levels[active].cls);
  });
  return score;
}

passInput.addEventListener("input", () => evaluateStrength(passInput.value));

toggleBtn.addEventListener("click", () => {
  const isPass = passInput.type === "password";
  passInput.type = isPass ? "text" : "password";
  toggleBtn.style.color = isPass ? "#a3e635" : "";
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideAlert();

  const username = userInput.value.trim();
  const password = passInput.value;

  if (!username || !password) {
    showAlert("Enter a username and password to continue.");
    triggerShake();
    return;
  }

  if (getPasswordScore(password) < 2) {
    showAlert("Password is too weak. Use at least 6+ chars with numbers, uppercase, or symbols.");
    triggerShake();
    return;
  }

  submitBtn.disabled = true;
  btnText.textContent = "Signing in...";

  try {
    if (!csrfToken) await fetchCsrfToken();

    const res = await fetch("/api/login", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": csrfToken,
      },
      body: JSON.stringify({ username, password }),
    });

    const data = await res.json();
    if (!res.ok) {
      showAlert(data.error || "Sign in failed.");
      triggerShake();
      submitBtn.disabled = false;
      btnText.textContent = "Start Exploring Movies";
      return;
    }

    showAlert(`Welcome back, ${data.user}`, true);
    btnText.textContent = "Opening REELIX...";
    setTimeout(() => {
      window.location.href = data.redirect || "/";
    }, 450);
  } catch {
    showAlert("Cannot reach backend server.");
    triggerShake();
    submitBtn.disabled = false;
    btnText.textContent = "Start Exploring Movies";
  }
});

fetchCsrfToken();
buildPosterWall();