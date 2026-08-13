#!/usr/bin/env python3
"""Live Job Search server — UI + /api/search.

Local:
  python3 scripts/live_job_server.py

Cloud (Render/Railway/Fly):
  binds 0.0.0.0:$PORT
"""

from __future__ import annotations

import json
import os
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
DATA = ROOT / "data" / "jobs.json"

sys.path.insert(0, str(SCRIPTS))
import live_search as ls  # noqa: E402
import search_jobs as sj  # noqa: E402

IS_CLOUD = bool(
    os.environ.get("RENDER")
    or os.environ.get("RAILWAY_ENVIRONMENT")
    or os.environ.get("FLY_APP_NAME")
    or os.environ.get("JOB_SEARCH_CLOUD")
)


def _json_response(handler: SimpleHTTPRequestHandler, payload: dict, status: int = 200) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.end_headers()
    handler.wfile.write(body)


def _read_json_body(handler: SimpleHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length") or 0)
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return {}


def _save_jobs(payload: dict) -> None:
    try:
        DATA.parent.mkdir(parents=True, exist_ok=True)
        DATA.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except OSError:
        # Ephemeral / read-only disks on some hosts — ignore cache write failures
        pass


def _search_kwargs(body_or_qs: dict, *, from_get: bool = False) -> dict:
    if from_get:
        family = (body_or_qs.get("family") or ["staff"])[0]
        location = (body_or_qs.get("location") or ["Bengaluru"])[0]
        query = (body_or_qs.get("q") or [None])[0]
        tier = (body_or_qs.get("tier") or ["priority"])[0]
        platforms = body_or_qs.get("platform") or None
        qpf = int((body_or_qs.get("queries_per_family") or [None])[0] or (1 if IS_CLOUD else 2))
        mpq = int((body_or_qs.get("max_per_query") or [None])[0] or (4 if IS_CLOUD else 6))
    else:
        family = body_or_qs.get("family") or "staff"
        location = body_or_qs.get("location") or "Bengaluru"
        query = body_or_qs.get("query") or body_or_qs.get("q")
        tier = body_or_qs.get("tier") or "priority"
        platforms = body_or_qs.get("platforms")
        qpf = int(body_or_qs.get("queries_per_family") or (1 if IS_CLOUD else 2))
        mpq = int(body_or_qs.get("max_per_query") or (4 if IS_CLOUD else 6))

    return {
        "family": None if family == "custom" else family,
        "location": location or None,
        "query": query,
        "tier": tier,
        "platforms": platforms,
        "queries_per_family": qpf,
        "max_per_query": mpq,
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        print(f"[live] {self.address_string()} - {fmt % args}", flush=True)

    def do_OPTIONS(self):  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self.path = "/ui/index.html"
            return super().do_GET()

        # Relative assets break when HTML is served from "/" — map them.
        if path in ("/styles.css", "/app.js"):
            self.path = f"/ui{path}"
            return super().do_GET()

        if path == "/api/health":
            return _json_response(
                self,
                {
                    "ok": True,
                    "live": True,
                    "cloud": IS_CLOUD,
                    "platforms": list(sj.DEFAULT_PLATFORMS),
                },
            )

        if path == "/api/platforms":
            meta = [
                {
                    "rank": p["rank"],
                    "id": p["id"],
                    "label": p["label"],
                    "stars": p["stars"],
                    "best_for": p["best_for"],
                }
                for p in sj.PLATFORM_META
                if p["id"] != "google"
            ]
            return _json_response(self, {"platforms": meta})

        if path == "/api/search":
            try:
                payload = ls.live_search(**_search_kwargs(parse_qs(parsed.query), from_get=True))
                _save_jobs(payload)
                return _json_response(self, payload)
            except Exception as exc:  # noqa: BLE001
                return _json_response(self, {"ok": False, "error": str(exc), "jobs": []}, 500)

        return super().do_GET()

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/search":
            self.send_error(404)
            return

        body = _read_json_body(self)
        try:
            payload = ls.live_search(**_search_kwargs(body))
            _save_jobs(payload)
            return _json_response(self, payload)
        except Exception as exc:  # noqa: BLE001
            return _json_response(self, {"ok": False, "error": str(exc), "jobs": []}, 500)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Live Job Search UI + API")
    parser.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0" if IS_CLOUD else "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    parser.add_argument("--no-open", action="store_true", default=IS_CLOUD)
    args = parser.parse_args()

    os.chdir(ROOT)
    ThreadingHTTPServer.allow_reuse_address = True
    with ThreadingHTTPServer((args.host, args.port), Handler) as httpd:
        url = f"http://{args.host}:{args.port}/"
        print(f"Live Job Search → {url}", flush=True)
        print(f"cloud={IS_CLOUD}  API: /api/search /api/platforms /api/health", flush=True)
        if not args.no_open and args.host in ("127.0.0.1", "localhost"):
            webbrowser.open(f"http://127.0.0.1:{args.port}/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.", flush=True)


if __name__ == "__main__":
    main()
