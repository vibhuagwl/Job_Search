# Job Search — Live UI

AI-assisted **live** job search for **Staff/Senior Backend Engineer | Java | Spring Boot | Kafka | Distributed Systems | AWS | FinTech/Payments**.

## Deploy (search anytime)

### One-click on Render (free)

1. Push this repo to GitHub (already: `vibhuagwl/Job_Search`)
2. Open: https://render.com/deploy?repo=https://github.com/vibhuagwl/Job_Search
3. Click **Apply** → wait for deploy
4. Open your `https://job-search-XXXX.onrender.com` URL anytime

Free tier sleeps after ~15 min idle; first search after sleep can take ~30–60s to wake.

### Docker (any host)

```bash
docker build -t job-search .
docker run -p 8765:8765 -e JOB_SEARCH_CLOUD=1 job-search
```

## Run locally

```bash
pip3 install -r requirements.txt
python3 scripts/live_job_server.py
```

Open **http://127.0.0.1:8765/** → **Search live**.

## Project layout

| Path | Purpose |
|------|---------|
| `scripts/live_job_server.py` | Live UI + search API |
| `scripts/live_search.py` | Multi-board live fetcher |
| `scripts/search_jobs.py` | Board URL builder |
| `ui/` | Frontend |
| `render.yaml` | Render Blueprint deploy |
| `Dockerfile` | Container deploy |
| `.cursor/agents/job-search.md` | Cursor subagent |
| `.cursor/skills/job-search/` | Profile, keywords, platforms |
