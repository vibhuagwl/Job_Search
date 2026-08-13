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
  statusDot: document.getElementById("statusDot"),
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

function setStatus(stateName, text) {
  if (els.statusDot) els.statusDot.dataset.state = stateName;
  if (text) els.statusLine.textContent = text;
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
    els.empty.innerHTML = `
      <p class="empty-title">Ready when you are</p>
      <p>Run a live search to pull current Staff / Senior Java roles from your ranked boards.</p>
    `;
  } else if (rows.length === 0 && !state.searching) {
    els.empty.hidden = false;
    const hidden = state.jobs.length;
    els.empty.innerHTML = hidden
      ? `<p class="empty-title">Filtered out</p><p>Found <strong>${hidden}</strong> jobs, but none match Refine. Lower Min fit or set Priority to All.</p>`
      : `<p class="empty-title">No matches</p><p>Try another family, city, or All 8 boards.</p>`;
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
        <h3>${escapeHtml(job.title)}</h3>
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
        <span class="side-meta">${escapeHtml(job.family || "")}</span>
        <span class="side-meta">${escapeHtml(job.platform || "Board")}</span>
        <span class="side-meta">${escapeHtml(job.posted || "Just found")}</span>
      </div>
      <div class="actions">
        <a class="btn-link" href="${escapeAttr(job.url)}" target="_blank" rel="noopener">Open role</a>
        <a class="btn-link-secondary" href="${escapeAttr(job.url)}" target="_blank" rel="noopener">Apply</a>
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
    : "Results refresh from Naukri, LinkedIn, Instahyre, and more.";
  setStatus(on ? "searching" : "ready");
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
    setStatus("error", "Enter a custom query, or pick a family.");
    return;
  }

  if (state.selected.size === 0) {
    syncSelectedToTier();
  }
  if (state.selected.size === 0) {
    setStatus("error", "Select at least one board chip, then search.");
    return;
  }

  setSearching(true);
  setStatus("searching", `Live search · ${location} · ${family}`);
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
    let status = `Live · ${state.totalFound} openings · updated ${data.updated_at || "now"}`;
    if (errN) status += ` · ${errN} source warning(s)`;
    els.queryMeta.textContent = (data.query?.queries || []).slice(0, 2).join(" · ");

    if (state.jobs.length > 0 && filteredJobs().length === 0) {
      els.minFit.value = "0";
      els.priority.value = "all";
      status += " · filters auto-relaxed";
    }
    setStatus("ready", status);
    paint();
  } catch (err) {
    state.jobs = [];
    state.totalFound = 0;
    const msg =
      err && err.name === "AbortError"
        ? "Search timed out after 90s. Try Priority boards only, or one city."
        : err.message || "Live search failed";
    setStatus("error", msg);
    els.empty.hidden = false;
    els.empty.innerHTML = `<p class="empty-title">Search failed</p><p>Start the server with <code>python3 scripts/live_job_server.py</code> and open the URL it prints. Do not open the HTML file directly.</p>`;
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
  setStatus("ready", "Ready — click Search live.");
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
    if (!health.ok) {
      setStatus("error", "API responded unexpectedly.");
    } else if (state.cloud) {
      setStatus("ready", "Cloud online — Search live (wake may take ~30s after idle).");
    } else {
      setStatus("ready", "API online — click Search live.");
    }
    paint();
  })
  .catch(() => {
    setStatus("error", "API offline — run python3 scripts/live_job_server.py");
    els.empty.hidden = false;
    els.empty.innerHTML =
      '<p class="empty-title">API offline</p><p>From the Job_Search folder run <code>python3 scripts/live_job_server.py</code>, then open the printed URL.</p>';
  });
