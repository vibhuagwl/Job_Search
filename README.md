# Job Search — Live UI

AI-assisted **live** job search for **Staff/Senior Backend Engineer | Java | Spring Boot | Kafka | Distributed Systems | AWS | FinTech/Payments**.

## Deploy — FREE only ($0)

This project is set up for **Render Free** (`plan: free` in `render.yaml`).

1. Open: [https://dashboard.render.com/blueprint/new?repo=https%3A%2F%2Fgithub.com%2Fvibhuagwl%2FJob_Search  ](https://dashboard.render.com/web/srv-d9ulmj2jobas73b4t7a0)
2. Sign in with GitHub  
3. Keep instance type **Free** (do not choose Starter/Standard/Pro)  
4. Click **Apply**  
5. Use the real URL Render shows (not `xxxx`)

**Stay free — do not:**
- Upgrade the web service plan  
- Add a paid Postgres/Redis  
- Add a paid disk or cron  

Free tier sleeps after idle; first open after sleep can take 30–60s. Still $0.

### $0 local option (no cloud)

```bash
pip3 install -r requirements.txt
python3 scripts/live_job_server.py
```

Open http://127.0.0.1:8765/

## Project layout

| Path | Purpose |
|------|---------|
| `scripts/live_job_server.py` | Live UI + search API |
| `scripts/live_search.py` | Multi-board live fetcher |
| `scripts/search_jobs.py` | Board URL builder |
| `ui/` | Frontend |
| `render.yaml` | **Free** Render Blueprint |
| `Dockerfile` | Optional container run |
| `.cursor/agents/job-search.md` | Cursor subagent |
| `.cursor/skills/job-search/` | Profile, keywords, platforms |
