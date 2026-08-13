# Ranked job platforms (India-first)

| Rank | Platform | Best for you | Priority |
|------|----------|--------------|----------|
| 1 | Naukri | Recruiter calls, Java, BFSI, MNCs, senior engineering | ★★★★★ |
| 2 | LinkedIn Jobs | Staff/Senior roles, product companies, GCCs, referrals | ★★★★★ |
| 3 | Instahyre | Curated tech/product-company jobs | ★★★★ |
| 4 | Cutshort | Product/startup/engineering roles | ★★★★ |
| 5 | Hirist | Software engineering & IT jobs | ★★★★ |
| 6 | Indeed India | Broad coverage + company jobs | ★★★ |
| 7 | Foundit | MNC/IT hiring | ★★★ |
| 8 | Wellfound | Startups / remote tech | ★★★ |

## How the agent uses them

- **`--tier priority`** → ranks 1–5 (Naukri, LinkedIn, Instahyre, Cutshort, Hirist)
- **`--tier default`** → all 8 India boards (script default)
- **`--tier all`** → 8 boards + Google Jobs

```bash
python3 scripts/search_jobs.py --list-platforms
python3 scripts/search_jobs.py --tier priority --family staff --location "Bengaluru"
python3 scripts/search_jobs.py --platform naukri --platform linkedin --platform instahyre --platform cutshort --platform hirist
```

On every job-search request, run URL generation for at least the **priority** tier, then live-discover openings on those boards (plus career pages). Prefer Naukri + LinkedIn first for BFSI/MNC/Staff volume.
