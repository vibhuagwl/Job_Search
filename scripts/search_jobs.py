#!/usr/bin/env python3
"""Build job-board search URLs from the profile keyword map.

Ranked India platforms (default):
  1 Naukri ★★★★★ · 2 LinkedIn ★★★★★ · 3 Instahyre ★★★★
  4 Cutshort ★★★★ · 5 Hirist ★★★★ · 6 Indeed India ★★★
  7 Foundit ★★★ · 8 Wellfound ★★★

Usage:
  python3 scripts/search_jobs.py
  python3 scripts/search_jobs.py --family staff --location "Bengaluru"
  python3 scripts/search_jobs.py --tier priority --top 5
  python3 scripts/search_jobs.py --platform naukri --platform linkedin --platform instahyre
  python3 scripts/search_jobs.py --boolean
  python3 scripts/search_jobs.py --list-platforms
  python3 scripts/search_jobs.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
from typing import Iterable

TOP_15 = [
    "Staff Software Engineer Java",
    "Senior Backend Engineer Java",
    "SDE III Java",
    "Senior Software Engineer Java Microservices",
    "Staff Backend Engineer",
    "Principal Software Engineer Java",
    "Java Distributed Systems Engineer",
    "Java Kafka Microservices",
    "Backend Engineer Java AWS",
    "Java Microservices Architect",
    "FinTech Java Backend Engineer",
    "Payment Systems Engineer Java",
    "Investment Banking Java Developer",
    "Trading Systems Java Engineer",
    "Staff Software Engineer Distributed Systems",
]

FAMILIES: dict[str, list[str]] = {
    "staff": [
        "Staff Software Engineer Java",
        "Staff Backend Engineer",
        "Principal Software Engineer Java",
        "Staff Software Engineer Distributed Systems",
        "Lead Software Engineer Java",
    ],
    "senior": [
        "Senior Backend Engineer Java",
        "SDE III Java",
        "Senior Software Engineer Java Microservices",
        "Senior Java Developer",
        "Java Backend Engineer",
    ],
    "distributed": [
        "Java Distributed Systems Engineer",
        "Java Kafka Microservices",
        "Backend Engineer Java AWS",
        "Java Microservices Architect",
        "Event Driven Architecture Java Kafka",
    ],
    "fintech": [
        "FinTech Java Backend Engineer",
        "Payment Systems Engineer Java",
        "Investment Banking Java Developer",
        "Trading Systems Java Engineer",
        "Banking Microservices Java Kafka",
    ],
}

BOOLEANS = [
    '("Staff Software Engineer" OR "Principal Software Engineer" OR "Staff Engineer") AND (Java OR "Java 17") AND ("Distributed Systems" OR Microservices)',
    '("Senior Backend Engineer" OR "Staff Backend Engineer" OR "SDE III") AND Java AND ("Spring Boot" OR Microservices) AND Kafka',
    '(Java AND Kafka AND Microservices) AND (AWS OR GCP) AND ("Distributed Systems" OR "Event Driven")',
    '(Java AND "Payment Systems") AND (FinTech OR Banking OR Payments) AND (Microservices OR Kafka)',
    '(Java AND "Investment Banking") AND (Kafka OR Microservices OR "Distributed Systems")',
]

# Rank · id · label · stars · best for · default tiers
PLATFORM_META: list[dict[str, object]] = [
    {
        "rank": 1,
        "id": "naukri",
        "label": "Naukri",
        "stars": 5,
        "best_for": "Recruiter calls, Java, BFSI, MNCs, senior engineering",
        "tiers": ("priority", "all"),
    },
    {
        "rank": 2,
        "id": "linkedin",
        "label": "LinkedIn Jobs",
        "stars": 5,
        "best_for": "Staff/Senior roles, product companies, GCCs, referrals",
        "tiers": ("priority", "all"),
    },
    {
        "rank": 3,
        "id": "instahyre",
        "label": "Instahyre",
        "stars": 4,
        "best_for": "Curated tech/product-company jobs",
        "tiers": ("priority", "all"),
    },
    {
        "rank": 4,
        "id": "cutshort",
        "label": "Cutshort",
        "stars": 4,
        "best_for": "Product/startup/engineering roles",
        "tiers": ("priority", "all"),
    },
    {
        "rank": 5,
        "id": "hirist",
        "label": "Hirist",
        "stars": 4,
        "best_for": "Software engineering & IT jobs",
        "tiers": ("priority", "all"),
    },
    {
        "rank": 6,
        "id": "indeed",
        "label": "Indeed India",
        "stars": 3,
        "best_for": "Broad coverage + company jobs",
        "tiers": ("all",),
    },
    {
        "rank": 7,
        "id": "foundit",
        "label": "Foundit",
        "stars": 3,
        "best_for": "MNC/IT hiring",
        "tiers": ("all",),
    },
    {
        "rank": 8,
        "id": "wellfound",
        "label": "Wellfound",
        "stars": 3,
        "best_for": "Startups / remote tech",
        "tiers": ("all",),
    },
    {
        "rank": 9,
        "id": "google",
        "label": "Google Jobs",
        "stars": 3,
        "best_for": "Cross-board discovery / past week filter",
        "tiers": ("all",),
    },
]

PLATFORMS = tuple(p["id"] for p in PLATFORM_META)  # type: ignore[misc]
PRIORITY_PLATFORMS = tuple(
    p["id"] for p in PLATFORM_META if "priority" in p["tiers"]  # type: ignore[operator]
)
DEFAULT_PLATFORMS = tuple(
    p["id"] for p in PLATFORM_META if p["id"] != "google"  # type: ignore[misc]
)


def q(s: str) -> str:
    return urllib.parse.quote_plus(s)


def slugify(s: str) -> str:
    s = s.lower().replace("–", " ").replace("/", " ")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def linkedin(query: str, location: str | None) -> str:
    url = f"https://www.linkedin.com/jobs/search/?keywords={q(query)}&f_TPR=r604800"
    if location:
        url += f"&location={q(location)}"
    return url


def naukri(query: str, location: str | None) -> str:
    url = f"https://www.naukri.com/{slugify(query)}-jobs"
    if location:
        url += f"?k={q(query)}&l={q(location)}"
    return url


def instahyre(query: str, location: str | None) -> str:
    # Candidate search UI is SPA; skills + optional location deep-link best-effort.
    url = f"https://www.instahyre.com/search-jobs/?search={q(query)}"
    if location:
        url += f"&location={q(location)}"
    return url


def cutshort(query: str, location: str | None) -> str:
    url = f"https://cutshort.io/profile/find-jobs?search={q(query)}"
    if location:
        url += f"&location={q(location)}"
    return url


def hirist(query: str, location: str | None) -> str:
    # Keyword landing pages work well for tech tokens; also pass full query.
    url = f"https://www.hirist.tech/k/{slugify(query)}-jobs"
    if location:
        url += f"?loc={q(location)}"
    return url


def indeed(query: str, location: str | None) -> str:
    # Indeed India for this profile's primary market
    url = f"https://in.indeed.com/jobs?q={q(query)}&fromage=7"
    if location:
        url += f"&l={q(location)}"
    return url


def foundit(query: str, location: str | None) -> str:
    url = f"https://www.foundit.in/srp/results?query={q(query)}"
    if location:
        url += f"&locations={q(location)}"
    return url


def wellfound(query: str, location: str | None) -> str:
    url = f"https://wellfound.com/jobs?keywords={q(query)}"
    if location:
        url += f"&location={q(location)}"
    return url


def google_jobs(query: str, location: str | None) -> str:
    terms = query if not location else f"{query} {location}"
    return f"https://www.google.com/search?q={q(terms)}&ibp=htl;jobs&chips=date_posted:week"


BUILDERS = {
    "naukri": naukri,
    "linkedin": linkedin,
    "instahyre": instahyre,
    "cutshort": cutshort,
    "hirist": hirist,
    "indeed": indeed,
    "foundit": foundit,
    "wellfound": wellfound,
    "google": google_jobs,
}


def pick_queries(family: str | None, top: int, boolean: bool) -> list[str]:
    if boolean:
        return BOOLEANS
    if family:
        return FAMILIES[family][:top]
    return TOP_15[:top]


def platforms_for_tier(tier: str) -> list[str]:
    if tier == "priority":
        return list(PRIORITY_PLATFORMS)
    if tier == "default":
        return list(DEFAULT_PLATFORMS)
    return list(PLATFORMS)


def build_rows(
    queries: Iterable[str], platforms: Iterable[str], location: str | None
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for query in queries:
        row: dict[str, str] = {"query": query}
        for platform in platforms:
            row[platform] = BUILDERS[platform](query, location)
        rows.append(row)
    return rows


def label_for(platform_id: str) -> str:
    for p in PLATFORM_META:
        if p["id"] == platform_id:
            return str(p["label"])
    return platform_id.title()


def print_platform_table() -> None:
    print("| Rank | Platform | Best for you | Priority |")
    print("| --- | --- | --- | --- |")
    for p in PLATFORM_META:
        if p["id"] == "google":
            continue
        stars = "★" * int(p["stars"])  # type: ignore[arg-type]
        print(f"| {p['rank']} | {p['label']} | {p['best_for']} | {stars} |")


def print_markdown(rows: list[dict[str, str]], platforms: list[str]) -> None:
    headers = ["Query", *[label_for(p) for p in platforms]]
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        cells = [row["query"]] + [f"[open]({row[p]})" for p in platforms]
        print("| " + " | ".join(cells) + " |")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate job-search URLs")
    parser.add_argument(
        "--family",
        choices=sorted(FAMILIES),
        help="Search family: staff, senior, distributed, fintech",
    )
    parser.add_argument("--top", type=int, default=15, help="How many keyword searches")
    parser.add_argument(
        "--platform",
        choices=PLATFORMS,
        action="append",
        help="Limit platforms (repeatable). Default: ranked India boards",
    )
    parser.add_argument(
        "--tier",
        choices=("priority", "default", "all"),
        default="default",
        help="priority=top5 ★★★★+, default=8 India boards, all=+Google Jobs",
    )
    parser.add_argument("--location", default="", help='e.g. "Bengaluru" or "India"')
    parser.add_argument("--boolean", action="store_true", help="Emit Boolean queries")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument(
        "--list-platforms",
        action="store_true",
        help="Print ranked platform table and exit",
    )
    args = parser.parse_args()

    if args.list_platforms:
        print_platform_table()
        return

    platforms = args.platform or platforms_for_tier(args.tier)
    location = args.location or None
    queries = pick_queries(args.family, args.top, args.boolean)
    rows = build_rows(queries, platforms, location)

    if args.json:
        print(
            json.dumps(
                {
                    "location": location,
                    "tier": args.tier,
                    "platforms": platforms,
                    "platform_meta": [
                        p for p in PLATFORM_META if p["id"] in platforms
                    ],
                    "rows": rows,
                },
                indent=2,
            )
        )
    else:
        label = args.family or ("boolean" if args.boolean else "top")
        print(f"# Job search URLs ({label})" + (f" · {location}" if location else ""))
        print(f"Platforms: {', '.join(label_for(p) for p in platforms)}")
        print()
        print_markdown(rows, platforms)


if __name__ == "__main__":
    main()
