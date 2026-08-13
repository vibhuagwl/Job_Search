---
name: job-search
description: >-
  Runs Vibhu Agarwal's Staff/Senior Java backend job search: keyword and Boolean
  searches, ranked openings, fit scoring, application tailoring, and tracker
  updates. Use when the user asks to find jobs, search LinkedIn/Naukri/Indeed,
  rank roles, tailor a resume to a JD, draft recruiter outreach, or track
  applications for Java, Kafka, FinTech, payments, or distributed-systems roles.
---

# Job Search Agent

## Quick start

1. Read [profile.md](profile.md) and [keywords.md](keywords.md).
2. Read `data/applications/tracker.md` to skip duplicates.
3. Confirm location/goal only if unknown.
4. Search → score → rank → present → offer tailor/track.

## Positioning

Always use:

**Staff/Senior Backend Engineer | Java | Spring Boot | Kafka | Distributed Systems | Microservices | AWS | FinTech/Payments**

Never lead with bare “Java Developer.”

## Four search families (rotate for volume)

1. Staff / Principal / Lead Software Engineer + Java
2. Senior Backend Engineer / SDE III + Java
3. Java + Kafka + Microservices / Distributed Systems
4. FinTech / Payments / Investment Banking / Trading + Java

Use Boolean strings from [keywords.md](keywords.md). Prefer postings from the last 7–14 days.

## Fit score (0–100)

| Factor | Weight |
|--------|--------|
| Title (Staff/Principal/Lead/SDE III/Senior Backend) | 25 |
| Stack (Java, Spring Boot, Kafka, microservices, AWS/GCP) | 30 |
| Domain (FinTech, payments, banking, trading) | 25 |
| Impact (scale, throughput, HA, tech leadership) | 20 |

Priorities: **Apply now** (≥90) · **Strong match** (80–89) · **Worth exploring** (70–79) · **Skip** (<70 or clear mismatch).

## Deliverables

- Ranked table: Fit | Role | Company | Location | Why | Link | Priority
- Optional canvas for 8+ roles
- Boolean + one-click search links on request
- Tailored bullets from profile metrics only (no invented claims)
- Tracker appends to `data/applications/tracker.md`

## Do not

- Submit applications unless explicitly asked
- Recommend generic junior “Java Developer” sprays as primary strategy
- Invent employers, metrics, or compensation
