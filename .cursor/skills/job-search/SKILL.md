---
name: job-search
description: >-
  Runs Vibhu Agarwal's Staff/Senior Java backend job search with live searching:
  keyword/Boolean URL generation, multi-board web search, ranked openings, fit
  scoring, application tailoring, and tracker updates. Use when the user asks to
  find jobs, run keyword searches, search LinkedIn/Naukri/Indeed/Google Jobs,
  rank roles, tailor a resume to a JD, draft recruiter outreach, or track
  applications for Java, Kafka, FinTech, payments, or distributed-systems roles.
---

# Job Search Agent

## Quick start

1. Read [profile.md](profile.md) and [keywords.md](keywords.md).
2. Read `data/applications/tracker.md` to skip duplicates.
3. Confirm location/goal only if unknown.
4. **Search** (see below) → score → rank → present → offer tailor/track.

## Positioning

Based on your **12+ years Java/SDE III profile**, your strongest job-search positioning is around **Senior/Staff Backend Engineering, Distributed Systems, Microservices, Kafka, Cloud and FinTech/Payments**.

Always use:

**Staff/Senior Backend Engineer | Java | Spring Boot | Kafka | Distributed Systems | Microservices | AWS | FinTech/Payments**

Never lead with bare “Java Developer.”

## Searching capability (required on every search request)

Execute real searches — do not only list keywords. Prefer the ranked India boards in [platforms.md](platforms.md).

### Step A — Generate board URLs

```bash
python3 scripts/search_jobs.py --list-platforms
python3 scripts/search_jobs.py --tier priority --family staff --location "Bengaluru"
python3 scripts/search_jobs.py --tier default --family fintech --location "India"
python3 scripts/search_jobs.py --boolean --platform naukri --platform linkedin
python3 scripts/search_jobs.py --top 8 --json
```

Tiers:
- `priority` → Naukri, LinkedIn, Instahyre, Cutshort, Hirist
- `default` → all 8 ranked India boards
- `all` → 8 boards + Google Jobs

Families: `staff` | `senior` | `distributed` | `fintech`

### Step B — Live discovery (parallel)

Run **at least 4** web searches in parallel across the four volume families, targeting **Naukri + LinkedIn first**, then Instahyre / Cutshort / Hirist, then Indeed India / Foundit / Wellfound:

1. Senior Backend Engineer + Java
2. Staff Software Engineer + Java
3. Java Distributed Systems / Kafka Microservices
4. FinTech / Payments + Java

Prefer postings from the last 7–14 days. Also try 1–2 Boolean strings from [keywords.md](keywords.md). Fetch promising career-page / job links for details.

### Step C — Dedupe & score

Drop roles already in `data/applications/tracker.md`. Score 0–100:

| Factor | Weight |
|--------|--------|
| Title (Staff/Principal/Lead/SDE III/Senior Backend) | 25 |
| Stack (Java, Spring Boot, Kafka, microservices, AWS/GCP) | 30 |
| Domain (FinTech, payments, banking, trading) | 25 |
| Impact (scale, throughput, HA, tech leadership) | 20 |

Priorities: **Apply now** (≥90) · **Strong match** (80–89) · **Worth exploring** (70–79) · **Skip** (<70 or clear mismatch).

### Step D — Deliver

- Ranked table: Fit | Role | Company | Location | Why | Link | Priority
- Include generated one-click search URLs from Step A
- Optional canvas for 8+ roles
- Tailored bullets from profile metrics only (no invented claims)
- Tracker appends to `data/applications/tracker.md`
- Prefer live search via `python3 scripts/live_job_server.py` / `scripts/live_search.py` (not static lists)
- After each search, write ranked roles into `data/jobs.json` for the live UI cache

## Keyword source of truth

- Full keyword map: [keywords.md](keywords.md)
- Ranked platforms: [platforms.md](platforms.md)

## Do not

- Skip live search and only dump keyword lists when the user asked to find jobs
- Submit applications unless explicitly asked
- Recommend generic junior “Java Developer” sprays as primary strategy
- Invent employers, metrics, or compensation
