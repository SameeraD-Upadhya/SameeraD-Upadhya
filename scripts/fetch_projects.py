#!/usr/bin/env python3
"""scripts/fetch_projects.py — Dynamically fetch latest public repositories into data/projects.json.

Uses GitHub REST API with optional GITHUB_TOKEN / GH_TOKEN (stdlib only).
Selects non-fork, non-archived repositories (excluding the profile README repo itself),
sorted by most recently pushed (descending). If the API request fails (e.g. offline),
the existing data/projects.json is preserved.
"""
import json
import os
import urllib.request
from pathlib import Path

USER = os.environ.get("GITHUB_USER", "SameeraD-Upadhya")
MAX_PROJECTS = int(os.environ.get("MAX_PROJECTS", "3"))
OUT = Path(__file__).resolve().parent.parent / "data" / "projects.json"


def http_json(url, token=None):
    headers = {
        "User-Agent": "SameeraD-Upadhya-Projects-Fetcher",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        repos = http_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&sort=pushed", token)
    except Exception as exc:
        print(f"warning: could not fetch repositories ({exc}); keeping existing {OUT.name}")
        return

    if not isinstance(repos, list):
        print(f"warning: unexpected API response; keeping existing {OUT.name}")
        return

    eligible = [
        r for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and r.get("name", "").lower() != USER.lower()
    ]
    eligible.sort(key=lambda r: (r.get("pushed_at") or "", r.get("stargazers_count", 0)), reverse=True)
    selected = eligible[:MAX_PROJECTS]

    projects = [
        {
            "name": r["name"],
            "url": r["html_url"],
            "description": (r.get("description") or "").strip(),
            "language": r.get("language") or "",
            "stars": int(r.get("stargazers_count", 0)),
            "pushed_at": r.get("pushed_at") or "",
        }
        for r in selected
    ]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(projects, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    names = ", ".join(p["name"] for p in projects) or "(none)"
    print(f"Updated {OUT.name} with {len(projects)} of {len(eligible)} active public repos: {names}")


if __name__ == "__main__":
    main()
