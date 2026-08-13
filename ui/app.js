const state = {
  jobs: [],
  platforms: [],
  selected: new Set(),
  lastQuery: null,
  searching: false,
  totalFound: 0,
  cloud: false,
};

const els = {
  statusLine: document.getElementById("statusLine"),
  stats: document.getElementById("stats"),
  q: document.getElementById("q"),
  location: document.getElementById("location"),
  family: document.getElementById("family"),
  tier: document.getElementById("tier"),
  platforms: document.getElementById("platforms"),
  searchBtn: document.getElementById("searchBtn"),
  clearBtn: document.getElementById("clearBtn"),
  filter: document.getElementById("filter"),
  minFit: document.getElementById("minFit"),
  priority: document.getElementById("priority"),
  count: document.getElementById("count"),
  queryMeta: document.getElementById("queryMeta"),
  jobs: document.getElementById("jobs"),
  empty: document.getElementById("empty"),
  loading: document.getElementById("loading"),
  hint: document.getElementById("hint"),
};

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(value) {
  return escapeHtml(value).replace(/'/g, "&#39;");
}

function pillClass(priority) {
  if (priority === "Apply now") return "apply";
  if (priority === "Strong match") return "strong";
  return "explore";
}

function filteredJobs() {
  const q = els.filter.value.trim().toLowerCase();
  const minFit = Number(els.minFit.value);
  const priority = els.priority.value;
  return state.jobs.filter((job) => {
    if ((job.fit || 0) < minFit) return false;
    if (priority !== "all" && job.priority !== priority) return false;
    if (!q) return true;
    const hay = [job.title, job.company, job.location, job.platform, job.why, ...(job.stack || [])]
      .join(" ")
      .toLowerCase();
    return hay.includes(q);
  });
}

function renderStats(rows) {
  const applyNow = rows.filter((j) => j.priority === "Apply now").length;
  const avg =
    rows.length === 0 ? 0 : Math.round(rows.reduce((s, j) => s + (j.fit || 0), 0) / rows.length);
  els.stats.innerHTML = `
    <div class="stat"><b>${rows.length}</b><span>Shown</span></div>
    <div class="stat"><b>${applyNow}</b><span>Apply now</span></div>
    <div class="stat"><b>${avg || "—"}%</b><span>Avg fit</span></div>
  `;
}

function renderJobs(rows) {
  const hasSearch = state.totalFound > 0 || state.jobs.length > 0 || state.searching;
  els.empty.hidden = rows.length > 0 || state.searching;

  if (!hasSearch) {
    els.empty.hidden = false;
    els.empty.innerHTML =
      'Hit <strong>Search live</strong> to pull current openings from your ranked boards.';
  } else if (rows.length === 0 && !state.searching) {
    els.empty.hidden = false;
    const hidden = state.jobs.length;
    els.empty.innerHTML = hidden
      ? `Found <strong>${hidden}</strong> live jobs, but none pass the current filters. Lower <strong>Min fit</strong> to 0 or 70 and set Priority to All.`
      : "No live jobs found for this query. Try another family, city, or All 8 boards.";
  }

  els.count.textContent = state.searching
    ? "Searching…"
    : `${rows.length} shown · ${state.jobs.length} fetched`;

  els.jobs.innerHTML = rows
    .map(
      (job, i) => `
    <li class="job" style="animation-delay: ${Math.min(i, 12) * 0.03}s">
      <div class="fit">${job.fit ?? "—"}%<small>fit</small></div>
      <div>
        <h2>${escapeHtml(job.title)}</h2>
        <p class="company">${escapeHtml(job.company)} · ${escapeHtml(job.location || "—")}</p>
        <p class="why">${escapeHtml(job.why || "")}</p>
        <div class="tags">
          ${(job.stack || [])
            .slice(0, 6)
            .map((t) => `<span class="tag">${escapeHtml(t)}</span>`)
            .join("")}
          <span class="tag">live</span>
        </div>
      </div>
      <div class="side">
        <span class="pill ${pillClass(job.priority)}">${escapeHtml(job.priority || "")}</span>
        <span>${escapeHtml(job.family || "")}</span>
        <span>${escapeHtml(job.platform || "Board")}</span>
        <span>${escapeHtml(job.posted || "Just found")}</span>
      </div>
      <div class="actions">
        <a class="btn" href="${escapeAttr(job.url)}" target="_blank" rel="noopener">Open role</a>
        <a class="btn secondary" href="${escapeAttr(job.url)}" target="_blank" rel="noopener">Apply</a>
      </div>
    </li>`
    )
    .join("");
}

function paint() {
  const rows = filteredJobs();
  renderStats(rows);
  renderJobs(rows);
}

function setSearching(on) {
  state.searching = on;
  els.loading.hidden = !on;
  els.searchBtn.disabled = on;
  els.searchBtn.textContent = on ? "Searching…" : "Search live";
  els.hint.textContent = on
    ? "Querying boards now — keep this tab open (10–40s)."
    : "Live results — not a static list.";
}

function renderPlatformChips() {
  const tier = els.tier.value;
  const priorityIds = new Set(["naukri", "linkedin", "instahyre", "cutshort", "hirist"]);
  els.platforms.innerHTML = state.platforms
    .map((p) => {
      const show = tier === "default" || priorityIds.has(p.id);
      if (!show) return "";
      const on = state.selected.has(p.id) ? "on" : "";
      return `<button type="button" class="chip ${on}" data-id="${escapeAttr(p.id)}">${escapeHtml(
        p.label
      )}</button>`;
    })
    .join("");
}

function syncSelectedToTier() {
  const tier = els.tier.value;
  const priorityIds = ["naukri", "linkedin", "instahyre", "cutshort", "hirist"];
  const allIds = state.platforms.map((p) => p.id);
  state.selected = new Set(tier === "priority" ? priorityIds : allIds);
  renderPlatformChips();
}

async function loadPlatforms() {
  const res = await fetch("/api/platforms");
  if (!res.ok) throw new Error(`platforms ${res.status}`);
  const data = await res.json();
  state.platforms = data.platforms || [];
  syncSelectedToTier();
}

async function runLiveSearch() {
  if (state.searching) return;

  const family = els.family.value;
  const location = els.location.value.trim() || "Bengaluru";
  const query = els.q.value.trim();
  if (family === "custom" && !query) {
    els.statusLine.textContent = "Enter a custom query, or pick a family.";
    return;
  }

  if (state.selected.size === 0) {
    syncSelectedToTier();
  }
  if (state.selected.size === 0) {
    els.statusLine.textContent = "Select at least one board chip, then search.";
    return;
  }

  setSearching(true);
  els.statusLine.textContent = `Live search · ${location} · ${family}`;
  els.empty.hidden = true;
  els.jobs.innerHTML = "";

  const body = {
    family,
    location,
    tier: els.tier.value,
    platforms: [...state.selected],
    queries_per_family: state.cloud ? 1 : 2,
    max_per_query: state.cloud ? 4 : 6,
  };
  if (query) body.query = query;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 90000);

  try {
    const res = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `Search failed (${res.status})`);

    state.jobs = Array.isArray(data.jobs) ? data.jobs : [];
    state.totalFound = data.count || state.jobs.length;
    state.lastQuery = data.query;
    const errN = (data.errors || []).length;
    els.statusLine.textContent = `Live · ${state.totalFound} openings · updated ${
      data.updated_at || "now"
    }${errN ? ` · ${errN} source warning(s)` : ""}`;
    els.queryMeta.textContent = (data.query?.queries || []).slice(0, 2).join(" · ");

    // If filters hide everything, auto-relax min fit once so the user sees results
    if (state.jobs.length > 0 && filteredJobs().length === 0) {
      els.minFit.value = "0";
      els.priority.value = "all";
      els.statusLine.textContent += " · filters auto-relaxed so results are visible";
    }
    paint();
  } catch (err) {
    state.jobs = [];
    state.totalFound = 0;
    const msg =
      err && err.name === "AbortError"
        ? "Search timed out after 90s. Try Priority boards only, or one city."
        : err.message || "Live search failed";
    els.statusLine.textContent = msg;
    els.empty.hidden = false;
    els.empty.innerHTML = `Live search failed.<br/>Use <code>http://127.0.0.1:8766/</code> (or the port shown in terminal) — do not open the HTML file directly.<br/>Start server: <code>python3 scripts/live_job_server.py</code>`;
    paint();
  } finally {
    clearTimeout(timer);
    setSearching(false);
  }
}

els.platforms.addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  const id = btn.dataset.id;
  if (state.selected.has(id)) state.selected.delete(id);
  else state.selected.add(id);
  renderPlatformChips();
});

els.tier.addEventListener("change", syncSelectedToTier);
els.searchBtn.addEventListener("click", runLiveSearch);
els.clearBtn.addEventListener("click", () => {
  state.jobs = [];
  state.totalFound = 0;
  els.q.value = "";
  els.filter.value = "";
  els.queryMeta.textContent = "";
  els.statusLine.textContent =
    "Search Naukri, LinkedIn, Instahyre, Cutshort, Hirist, Indeed, Foundit & Wellfound in real time.";
  paint();
});

["filter", "minFit", "priority"].forEach((id) => {
  els[id].addEventListener("input", paint);
  els[id].addEventListener("change", paint);
});

els.q.addEventListener("keydown", (e) => {
  if (e.key === "Enter") runLiveSearch();
});

loadPlatforms()
  .then(async () => {
    const health = await fetch("/api/health").then((r) => r.json());
    state.cloud = Boolean(health.cloud);
    els.statusLine.textContent = health.ok
      ? state.cloud
        ? "Cloud API online — click Search live (first request after idle may be slow)."
        : "API online — click Search live."
      : "API responded unexpectedly.";
    paint();
  })
  .catch(() => {
    els.statusLine.textContent = "API offline — start: python3 scripts/live_job_server.py";
    els.empty.hidden = false;
    els.empty.innerHTML =
      "Cannot reach the live API. From the Job_Search folder run:<br/><code>python3 scripts/live_job_server.py</code><br/>Then open the URL it prints (usually http://127.0.0.1:8765/).";
  });
