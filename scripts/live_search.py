#!/usr/bin/env python3
"""Live multi-board job search (Naukri → Wellfound).

Uses DuckDuckGo (ddgs) site-scoped queries across ranked India boards.
"""

from __future__ import annotations

import hashlib
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

try:
    from ddgs import DDGS
except ImportError:  # pragma: no cover
    from duckduckgo_search import DDGS  # type: ignore

import search_jobs as sj

PLATFORM_DOMAINS: dict[str, list[str]] = {
    "naukri": ["naukri.com"],
    "linkedin": ["linkedin.com"],
    "instahyre": ["instahyre.com"],
    "cutshort": ["cutshort.io"],
    "hirist": ["hirist.tech", "hirist.com"],
    "indeed": ["indeed.co.in", "in.indeed.com", "indeed.com"],
    "foundit": ["foundit.in"],
    "wellfound": ["wellfound.com", "angel.co"],
}

JOB_PATH_HINTS = (
    "job",
    "jobs",
    "listing",
    "view",
    "opening",
    "career",
    "position",
    "/j/",
    "srp",
    "role",
)

TITLE_BOOST = [
    (r"\bstaff\b", 18),
    (r"\bprincipal\b", 16),
    (r"\blead\b", 12),
    (r"\bsde\s*iii\b|\bsde\s*3\b", 14),
    (r"\bsenior\b|\bsr\.?\b", 10),
    (r"\barchitect\b", 10),
    (r"\bjava\b", 14),
    (r"\bkafka\b", 12),
    (r"\bmicroservice", 8),
    (r"\bdistributed\b", 8),
    (r"\bspring\b", 6),
    (r"\bpayment|\bfintech|\bbanking|\btrading\b", 12),
    (r"\bbackend\b|\bback-end\b", 8),
]

TITLE_PENALTY = [
    (r"\bintern\b|\bfresher\b|\bjunior\b|\bgraduate\b", 35),
    (r"\bfront\s*end\b|\breact native\b|\bui\/ux\b", 25),
    (r"\bphp\b|\bwordpress\b", 20),
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _job_id(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]


def _label(platform: str) -> str:
    for p in sj.PLATFORM_META:
        if p["id"] == platform:
            return str(p["label"])
    return platform


def _family_for_query(query: str, family: str | None) -> str:
    if family == "staff":
        return "Staff / Principal"
    if family == "senior":
        return "SDE III / Senior Backend"
    if family == "distributed":
        return "Kafka / Distributed"
    if family == "fintech":
        return "FinTech / Payments"
    q = query.lower()
    if any(k in q for k in ("payment", "fintech", "banking", "trading")):
        return "FinTech / Payments"
    if any(k in q for k in ("kafka", "distributed", "microservice")):
        return "Kafka / Distributed"
    if any(k in q for k in ("staff", "principal", "lead")):
        return "Staff / Principal"
    return "SDE III / Senior Backend"


def score_text(title: str, body: str = "") -> tuple[int, str]:
    text = f"{title} {body}".lower()
    score = 45
    for pattern, pts in TITLE_BOOST:
        if re.search(pattern, text, re.I):
            score += pts
    for pattern, pts in TITLE_PENALTY:
        if re.search(pattern, text, re.I):
            score -= pts
    score = max(0, min(99, score))
    if score >= 90:
        priority = "Apply now"
    elif score >= 80:
        priority = "Strong match"
    elif score >= 70:
        priority = "Worth exploring"
    else:
        priority = "Skip"
    return score, priority


def _guess_company(title: str, href: str) -> str:
    for pat in (
        r"\bat\s+([A-Z][\w.&+\- ]{1,40})$",
        r"^([A-Z][\w.&+\- ]{1,40})\s[-–|]\s+",
        r"\s[-–|]\s+([A-Z][\w.&+\- ]{1,40})$",
    ):
        m = re.search(pat, title.strip())
        if m:
            return m.group(1).strip(" -|")[:60]
    # Naukri slug often embeds company
    if "naukri.com/job-listings" in href:
        slug = urlparse(href).path.split("/")[-1]
        parts = [p for p in slug.split("-") if p and not p.isdigit()]
        if len(parts) > 4:
            return " ".join(parts[-6:-3]).title()[:60]
    host = urlparse(href).netloc.replace("www.", "")
    return host.split(".")[0].title() if host else "Unknown"


def _clean_title(title: str) -> str:
    title = re.sub(r"\s+", " ", title).strip()
    title = re.sub(
        r"\s*[\|\-–]\s*(Naukri|LinkedIn|Indeed|Instahyre|Cutshort|Hirist|Foundit|Wellfound|Monster).*$",
        "",
        title,
        flags=re.I,
    )
    title = re.sub(r"^Link to\s+", "", title, flags=re.I)
    # Naukri sometimes returns raw slug-ish titles
    if title.lower().startswith("naukri.com/job-listings"):
        slug = title.split("job-listings-", 1)[-1]
        slug = re.sub(r"[-_]+", " ", slug)
        slug = re.sub(r"\s+", " ", slug).strip(" .")
        title = slug.title()
    return title[:160]


def _is_job_url(href: str, domains: list[str]) -> bool:
    try:
        parsed = urlparse(href)
    except Exception:  # noqa: BLE001
        return False
    host = (parsed.netloc or "").lower()
    path = (parsed.path or "/").lower()
    href_l = href.lower()
    if not any(d.split("/")[0].lower() in host for d in domains):
        return False
    if path in ("", "/"):
        return False

    # Reject content / marketing pages
    deny = (
        "/blog",
        "/career-guidance",
        "/salary",
        "/recruiters",
        "/campus",
        "/articles",
        "/howto",
        "/how-to",
        "/resume",
        "/interview",
        "/courses",
        "/learning",
        "salary-in-",
        "become-a-",
    )
    if any(x in href_l for x in deny):
        return False

    # Category / city aggregate pages — not a single role
    if re.search(r"-jobs-in-[a-z0-9-]+/?$", path):
        return False
    if re.search(r"/\d+-jobs-in-", path):
        return False

    # Platform-specific: prefer real job detail URLs
    if "naukri.com" in host:
        return "job-listings" in path or "/job/" in path
    if "linkedin.com" in host:
        return "/jobs/view/" in href_l
    if "instahyre.com" in host:
        return "/job-" in href_l or "/jobs/" in path or "/job/" in path
    if "cutshort.io" in host:
        return "/job/" in path or "/jobs/" in path or "/profile/job" in href_l
    if "hirist." in host:
        return "/j/" in path or bool(re.search(r"/job/", path))
    if "indeed." in host:
        return "/viewjob" in href_l or "/rc/clk" in href_l or "jk=" in href_l
    if "foundit.in" in host:
        return "/job/" in path or "jobId=" in href_l or "/srp/" in path
    if "wellfound.com" in host or "angel.co" in host:
        return "/jobs/" in path or "/role/" in path

    if any(h in path or h in href_l for h in JOB_PATH_HINTS):
        return True
    return len(path) > 20


def _extract_stack(text: str) -> list[str]:
    keys = [
        "Java",
        "Spring Boot",
        "Spring",
        "Kafka",
        "Microservices",
        "AWS",
        "GCP",
        "Kubernetes",
        "Terraform",
        "Redis",
        "Distributed Systems",
    ]
    found = []
    low = text.lower()
    for k in keys:
        if k.lower() in low:
            found.append(k)
    return found[:6]


def _ddg_text(query: str, max_results: int) -> list[dict[str, Any]]:
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            with DDGS() as ddgs:
                return list(ddgs.text(query, max_results=max_results))
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    if last_err:
        raise last_err
    return []


def search_ddg_platform(
    platform: str,
    query: str,
    location: str | None,
    max_results: int,
    family: str | None,
) -> list[dict[str, Any]]:
    domains = PLATFORM_DOMAINS.get(platform, [])
    if not domains:
        return []
    loc = location or ""
    # Prefer job intent keywords for better ranking
    if platform == "naukri":
        q = f"{query} {loc} site:naukri.com/job-listings".strip()
    elif platform == "linkedin":
        q = f"{query} {loc} site:linkedin.com/jobs/view".strip()
    elif platform == "hirist":
        q = f"{query} {loc} site:hirist.tech/j".strip()
    elif platform == "instahyre":
        q = f"{query} {loc} site:instahyre.com/job".strip()
    elif platform == "indeed":
        q = f"{query} {loc} (site:in.indeed.com OR site:indeed.co.in) viewjob".strip()
    else:
        site_clause = " OR ".join(f"site:{d}" for d in domains[:2])
        q = f"{query} {loc} (job OR hiring) ({site_clause})".strip()
    try:
        raw = _ddg_text(q, max_results=max(max_results * 2, 8))
    except Exception as exc:  # noqa: BLE001
        return [
            {
                "id": _job_id(f"error:{platform}:{query}"),
                "title": f"{_label(platform)} search failed",
                "company": "—",
                "location": location or "—",
                "family": _family_for_query(query, family),
                "fit": 0,
                "priority": "Skip",
                "platform": _label(platform),
                "stack": [],
                "why": str(exc)[:180],
                "url": sj.BUILDERS[platform](query, location),
                "posted": "",
                "status": "to_apply",
                "source": "error",
                "live": True,
            }
        ]

    fam = _family_for_query(query, family)
    rows: list[dict[str, Any]] = []
    for item in raw:
        href = (item.get("href") or item.get("link") or "").strip()
        title = _clean_title(item.get("title") or "Untitled role")
        body = item.get("body") or item.get("snippet") or ""
        if not href or not _is_job_url(href, domains):
            continue
        # Skip generic board homepage titles
        if title.lower() in {d.split("/")[0] for d in domains}:
            continue
        if re.search(r"\b\d{2,}\s+jobs?\b", title, re.I):
            continue
        fit, priority = score_text(title, body)
        rows.append(
            {
                "id": _job_id(href),
                "title": title,
                "company": _guess_company(title, href),
                "location": location or "—",
                "family": fam,
                "fit": fit,
                "priority": priority,
                "platform": _label(platform),
                "stack": _extract_stack(f"{title} {body}"),
                "why": (body or title)[:220],
                "url": href,
                "posted": "",
                "status": "to_apply",
                "source": "ddgs",
                "live": True,
                "query": query,
            }
        )
        if len(rows) >= max_results:
            break
    return rows


def resolve_queries(family: str | None, query: str | None, top: int) -> list[str]:
    if query:
        return [query]
    if family and family in sj.FAMILIES:
        return sj.FAMILIES[family][: max(1, top)]
    return sj.TOP_15[: max(1, top)]


def resolve_platforms(tier: str, platforms: list[str] | None) -> list[str]:
    if platforms:
        return [p for p in platforms if p in sj.BUILDERS and p != "google"]
    return [p for p in sj.platforms_for_tier(tier) if p != "google"]


def live_search(
    *,
    family: str | None = "staff",
    location: str | None = "Bengaluru",
    query: str | None = None,
    tier: str = "priority",
    platforms: list[str] | None = None,
    queries_per_family: int = 2,
    max_per_query: int = 6,
) -> dict[str, Any]:
    queries = resolve_queries(family, query, queries_per_family)
    plats = resolve_platforms(tier, platforms)
    jobs: list[dict[str, Any]] = []
    errors: list[str] = []

    # Limit concurrency — DDGS rate-limits aggressive parallel traffic
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            pool.submit(search_ddg_platform, platform, q, location, max_per_query, family)
            for q in queries
            for platform in plats
        ]
        for fut in as_completed(futs):
            try:
                jobs.extend(fut.result())
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))

    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for job in jobs:
        key = job.get("url") or job.get("id")
        if not key or key in seen:
            continue
        if job.get("source") == "error":
            errors.append(f"{job.get('platform')}: {job.get('why')}")
            continue
        seen.add(str(key))
        unique.append(job)

    unique.sort(key=lambda j: (-int(j.get("fit") or 0), j.get("title") or ""))

    return {
        "updated_at": _now_iso(),
        "live": True,
        "positioning": (
            "Staff/Senior Backend Engineer | Java | Spring Boot | Kafka | "
            "Distributed Systems | Microservices | AWS | FinTech/Payments"
        ),
        "query": {
            "family": family,
            "location": location,
            "queries": queries,
            "platforms": plats,
            "tier": tier,
        },
        "count": len(unique),
        "errors": errors[:8],
        "jobs": unique,
    }


if __name__ == "__main__":
    import json
    import sys

    loc = sys.argv[1] if len(sys.argv) > 1 else "Bengaluru"
    fam = sys.argv[2] if len(sys.argv) > 2 else "staff"
    result = live_search(
        family=fam,
        location=loc,
        tier="priority",
        queries_per_family=1,
        max_per_query=5,
        platforms=["naukri", "linkedin", "hirist"],
    )
    print(
        json.dumps(
            {
                "count": result["count"],
                "errors": result["errors"],
                "sample": [
                    {"fit": j["fit"], "title": j["title"], "platform": j["platform"], "url": j["url"]}
                    for j in result["jobs"][:5]
                ],
            },
            indent=2,
        )
    )
