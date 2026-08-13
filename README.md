# Job Search Agent

AI-assisted job search for **Staff/Senior Backend Engineer | Java | Spring Boot | Kafka | Distributed Systems | AWS | FinTech/Payments**.

## What’s included

| Path | Purpose |
|------|---------|
| `.cursor/agents/job-search.md` | Cursor subagent — invoke for searches, ranking, outreach |
| `.cursor/skills/job-search/` | Skill + profile + keywords the agent loads |
| `data/applications/tracker.md` | Application pipeline tracker |

## How to use

In Cursor chat, try:

- `Use the job-search agent to find Staff Java roles in Bengaluru this week`
- `Search FinTech Java Kafka openings and rank by fit`
- `Tailor my bullets for this JD: <paste>`
- `Add Visa Staff SWE to the tracker as to_apply`

Or mention job search / LinkedIn / Naukri keywords — the skill should kick in.

## Customize

- Edit `.cursor/skills/job-search/profile.md` for location, salary band, or new proof points
- Edit `keywords.md` to add/remove search strings
- Keep `data/applications/tracker.md` updated so searches don’t re-surface applied roles
