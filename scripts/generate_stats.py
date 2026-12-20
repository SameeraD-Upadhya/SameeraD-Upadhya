#!/usr/bin/env python3
"""scripts/generate_stats.py — Live GitHub Stats, Top Languages, and Streak SVGs.

Fetches real-time data for USER from GitHub GraphQL API (when GITHUB_TOKEN /
GH_TOKEN is set, e.g. in GitHub Actions) or public GitHub REST + contributions
endpoints (fallback for local runs), and writes:
  - assets/stats.svg
  - assets/langs.svg
  - assets/streak.svg
"""
import datetime as dt
import html
import json
import os
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

USER = "SameeraD-Upadhya"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

C = dict(
    bg="#080B12",
    bg2="#0D1420",
    glass="#111827",
    elev="#182235",
    cyan="#36D9F5",
    violet="#9B8CFF",
    silver="#DCE5F2",
    muted="#8995A8",
    border="#1F2A3D",
)
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"
SANS = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Shell": "#89e051",
    "PowerShell": "#012456",
    "Java": "#b07219",
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "Dart": "#00B4AB",
    "Rust": "#dea584",
    "Go": "#00ADD8",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
}


def esc(s):
    return html.escape(str(s), quote=True)


def http_json(url, token=None, payload=None):
    headers = {
        "User-Agent": "SameeraD-Upadhya-Stats-Generator",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_text(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "SameeraD-Upadhya-Stats-Generator"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", "replace")


def fetch_graphql(token):
    query = """
    query($login: String!) {
      user(login: $login) {
        name
        createdAt
        followers { totalCount }
        pullRequests(first: 1) { totalCount }
        issues(first: 1) { totalCount }
        repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
          totalCount
        }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            name
            stargazerCount
            isArchived
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node {
                  name
                  color
                }
              }
            }
          }
        }
      }
    }
    """
    res = http_json("https://api.github.com/graphql", token=token, payload={"query": query, "variables": {"login": USER}})
    u = res["data"]["user"]
    cc = u["contributionsCollection"]
    days = []
    for w in cc["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            days.append((d["date"], int(d["contributionCount"])))

    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    lang_bytes = defaultdict(int)
    lang_colors = dict(LANG_COLORS)
    for r in u["repositories"]["nodes"]:
        if r.get("isArchived"):
            continue
        for edge in r["languages"]["edges"]:
            lname = edge["node"]["name"]
            lang_bytes[lname] += edge["size"]
            if edge["node"].get("color"):
                lang_colors[lname] = edge["node"]["color"]

    return {
        "name": u.get("name") or USER,
        "created_at": u["createdAt"][:10],
        "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": stars,
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": u["pullRequests"]["totalCount"],
        "issues": u["issues"]["totalCount"],
        "contributed_to": u["repositoriesContributedTo"]["totalCount"],
        "calendar_total": cc["contributionCalendar"]["totalContributions"],
        "days": sorted(days),
        "lang_bytes": dict(lang_bytes),
        "lang_colors": lang_colors,
    }


def fetch_public_fallback():
    user_info = http_json(f"https://api.github.com/users/{USER}")
    repos = http_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    non_fork = [r for r in repos if not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in non_fork)

    lang_bytes = defaultdict(int)
    for r in non_fork:
        if r.get("archived"):
            continue
        try:
            langs = http_json(r["languages_url"])
            for k, v in langs.items():
                lang_bytes[k] += v
        except Exception:
            pass

    # Contribution calendar from public contributions page
    html_page = http_text(f"https://github.com/users/{USER}/contributions")
    # Parse data-date="YYYY-MM-DD" and tooltip count or data-level
    # Format in GitHub HTML: <td ... data-date="2026-12-19" id="contribution-day-component-..." ...></td> followed by <tool-tip ...>3 contributions on December 19.</tool-tip>
    day_pairs = re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"[^>]*>.*?<tool-tip[^>]*for="\2"[^>]*>([^<]+)</tool-tip>',
        html_page,
        re.S,
    )
    days = []
    for date_str, _cid, tip in day_pairs:
        m = re.search(r"(\d+)\s+contribution", tip)
        cnt = int(m.group(1)) if m else 0
        days.append((date_str, cnt))

    if not days:
        # Simpler fallback: match data-date and data-level
        for date_str, lvl in re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d+)"', html_page):
            days.append((date_str, int(lvl)))

    total_m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html_page)
    cal_total = int(total_m.group(1).replace(",", "")) if total_m else sum(c for _, c in days)

    prs_res = http_json(f"https://api.github.com/search/issues?q=author:{USER}+type:pr")
    issues_res = http_json(f"https://api.github.com/search/issues?q=author:{USER}+type:issue")

    # Estimate commits from recent public events + calendar if GraphQL unavailable
    commits_est = cal_total

    return {
        "name": user_info.get("name") or USER,
        "created_at": user_info.get("created_at", "2025-10-20")[:10],
        "followers": user_info.get("followers", 0),
        "repos": len(non_fork),
        "stars": stars,
        "commits": commits_est,
        "prs": prs_res.get("total_count", 0),
        "issues": issues_res.get("total_count", 0),
        "contributed_to": len([r for r in non_fork if r.get("size", 0) > 0]),
        "calendar_total": cal_total,
        "days": sorted(days),
        "lang_bytes": dict(lang_bytes),
        "lang_colors": dict(LANG_COLORS),
    }


def compute_streaks(days):
    if not days:
        return 0, "", "", 0, "", "", 0, "", ""

    day_map = {d: c for d, c in days}
    all_dates = sorted(day_map.keys())
    today = dt.date.today()

    # Longest streak
    longest = 0
    l_start = l_end = ""
    cur = 0
    c_start = ""
    for d_str in all_dates:
        if day_map[d_str] > 0:
            if cur == 0:
                c_start = d_str
            cur += 1
            if cur >= longest:
                longest = cur
                l_start, l_end = c_start, d_str
        else:
            cur = 0

    # Current streak (ending today or yesterday if today has 0 so far)
    end_date = today
    if day_map.get(today.isoformat(), 0) == 0:
        yesterday = today - dt.timedelta(days=1)
        if day_map.get(yesterday.isoformat(), 0) > 0:
            end_date = yesterday
        else:
            end_date = None

    curr_streak = 0
    cs_start = cs_end = ""
    if end_date is not None:
        d = end_date
        cs_end = d.isoformat()
        while day_map.get(d.isoformat(), 0) > 0:
            curr_streak += 1
            cs_start = d.isoformat()
            d -= dt.timedelta(days=1)

    total = sum(c for _, c in days)
    first_active = next((d for d, c in days if c > 0), all_dates[0])
    return total, first_active, today.isoformat(), curr_streak, cs_start, cs_end, longest, l_start, l_end


def fmt_date(iso_str):
    if not iso_str:
        return "—"
    d = dt.date.fromisoformat(iso_str)
    return d.strftime("%b %-d") if os.name != "nt" else d.strftime("%b %#d")


def fmt_date_full(iso_str):
    if not iso_str:
        return "—"
    d = dt.date.fromisoformat(iso_str)
    return d.strftime("%b %-d, %Y") if os.name != "nt" else d.strftime("%b %#d, %Y")


def compute_rank(stats):
    score = (
        stats["commits"] * 1.0
        + stats["prs"] * 3.0
        + stats["issues"] * 1.5
        + stats["stars"] * 4.0
        + stats["followers"] * 2.0
        + stats["repos"] * 1.5
    )
    if score >= 1000:
        return "S+", 0.95
    if score >= 600:
        return "S", 0.88
    if score >= 350:
        return "A+", 0.78
    if score >= 200:
        return "A", 0.68
    if score >= 100:
        return "B+", 0.55
    if score >= 50:
        return "B", 0.42
    return "C+", 0.30


DEFS = f"""
<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{C['elev']}" stop-opacity=".72"/>
  <stop offset="1" stop-color="{C['glass']}" stop-opacity=".94"/>
</linearGradient>
<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{C['cyan']}" stop-opacity=".55"/>
  <stop offset=".5" stop-color="#fff" stop-opacity=".08"/>
  <stop offset="1" stop-color="{C['violet']}" stop-opacity=".55"/>
</linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".09"/>
  <stop offset="1" stop-color="#fff" stop-opacity="0"/>
</linearGradient>
<linearGradient id="ringg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{C['cyan']}"/>
  <stop offset="1" stop-color="{C['violet']}"/>
</linearGradient>
"""


def card_shell(w, h, title, desc, body):
    shell = (
        f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="16" fill="{C["bg2"]}"/>'
        f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="16" fill="url(#glass)"/>'
        f'<rect x="1.5" y="1.5" width="{w-3}" height="{round(h*0.42)}" rx="16" fill="url(#shine)"/>'
        f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="16" fill="none" stroke="url(#rim)" stroke-width="1.2"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title>'
        f'<desc id="d">{esc(desc)}</desc><defs>{DEFS}</defs>{shell}{body}</svg>'
    )


def render_stats_svg(stats):
    W, H = 420, 210
    rank, pct = compute_rank(stats)
    r = 34
    circ = 2 * 3.14159265 * r
    dash = circ * pct

    rows = [
        ("★", "Total Stars Earned", stats["stars"]),
        ("◷", "Total Commits (year)", stats["commits"]),
        ("⎇", "Public Repositories", stats["repos"]),
        ("!", "Total PRs & Issues", stats["prs"] + stats["issues"]),
        ("◈", "Contributed To", stats["contributed_to"]),
        ("◉", "Followers", stats["followers"]),
    ]
    rows_svg = []
    for i, (icon, label, val) in enumerate(rows):
        y = 66 + i * 23
        rows_svg.append(
            f'<text x="22" y="{y}" font-family="{MONO}" font-size="13" fill="{C["violet"]}">{esc(icon)}</text>'
            f'<text x="42" y="{y}" font-family="{SANS}" font-size="13" font-weight="600" fill="{C["silver"]}">{esc(label)}:</text>'
            f'<text x="255" y="{y}" text-anchor="end" font-family="{MONO}" font-size="13" font-weight="700" fill="{C["cyan"]}">{val:,}</text>'
        )

    cx, cy = 338, 118
    ring_svg = (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["elev"]}" stroke-width="6"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#ringg)" stroke-width="6" '
        f'stroke-linecap="round" stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>'
        f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" font-family="{SANS}" font-size="22" font-weight="800" fill="{C["silver"]}">{esc(rank)}</text>'
        f'<text x="{cx}" y="{cy + 52}" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{C["muted"]}">LIVE RANK</text>'
    )

    header = (
        f'<text x="22" y="34" font-family="{SANS}" font-size="16" font-weight="700" fill="{C["cyan"]}">'
        f'{esc(stats["name"])}\'s GitHub Stats</text>'
        f'<circle cx="386" cy="28" r="4" fill="#28c840"/>'
        f'<text x="376" y="32" text-anchor="end" font-family="{MONO}" font-size="10" fill="{C["muted"]}">LIVE</text>'
    )
    return card_shell(W, H, f"{USER} GitHub Stats", "Live GitHub statistics card", header + "".join(rows_svg) + ring_svg)


def render_langs_svg(stats):
    W, H = 420, 210
    total = sum(stats["lang_bytes"].values()) or 1
    top = sorted(stats["lang_bytes"].items(), key=lambda x: x[1], reverse=True)[:6]

    # Stacked progress bar
    bx, by, bw, bh = 22, 54, W - 44, 10
    bar_parts = [f'<clipPath id="barclip"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="5"/></clipPath><g clip-path="url(#barclip)">']
    cur_x = bx
    for idx, (lname, lbytes) in enumerate(top):
        seg_w = bw * (lbytes / total)
        if idx == len(top) - 1:
            seg_w = max(0, (bx + bw) - cur_x)
        col = stats["lang_colors"].get(lname, C["cyan"])
        bar_parts.append(f'<rect x="{cur_x:.2f}" y="{by}" width="{seg_w:.2f}" height="{bh}" fill="{col}"/>')
        cur_x += seg_w
    bar_parts.append("</g>")

    items_svg = []
    for idx, (lname, lbytes) in enumerate(top):
        col_i = idx % 2
        row_i = idx // 2
        ix = 26 + col_i * 192
        iy = 96 + row_i * 36
        pct = (lbytes / total) * 100
        col = stats["lang_colors"].get(lname, C["cyan"])
        items_svg.append(
            f'<circle cx="{ix}" cy="{iy - 4}" r="5" fill="{col}"/>'
            f'<text x="{ix + 13}" y="{iy}" font-family="{SANS}" font-size="13" font-weight="600" fill="{C["silver"]}">{esc(lname)}</text>'
            f'<text x="{ix + 170}" y="{iy}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{C["muted"]}">{pct:.1f}%</text>'
        )

    header = (
        f'<text x="22" y="34" font-family="{SANS}" font-size="16" font-weight="700" fill="{C["cyan"]}">Most Used Languages</text>'
        f'<text x="{W - 22}" y="34" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{C["muted"]}">NON-FORK REPOS</text>'
    )
    return card_shell(W, H, "Most Used Languages", "Top languages across repositories", header + "".join(bar_parts) + "".join(items_svg))


def render_streak_svg(stats):
    W, H = 560, 175
    total, t_start, t_end, curr, cs_start, cs_end, longest, l_start, l_end = compute_streaks(stats["days"])

    t_range = f"{fmt_date_full(t_start)} - Present" if t_start else "Present"
    c_range = f"{fmt_date(cs_start)} - {fmt_date(cs_end)}" if curr > 0 else "No active streak"
    l_range = f"{fmt_date(l_start)} - {fmt_date(l_end)}" if longest > 0 else "—"

    dividers = (
        f'<line x1="186" y1="28" x2="186" y2="{H - 28}" stroke="{C["border"]}" stroke-width="1.2"/>'
        f'<line x1="374" y1="28" x2="374" y2="{H - 28}" stroke="{C["border"]}" stroke-width="1.2"/>'
    )

    left = (
        f'<text x="93" y="74" text-anchor="middle" font-family="{SANS}" font-size="28" font-weight="800" fill="{C["silver"]}">{total:,}</text>'
        f'<text x="93" y="106" text-anchor="middle" font-family="{SANS}" font-size="13" font-weight="600" fill="{C["silver"]}">Total Contributions</text>'
        f'<text x="93" y="132" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{C["muted"]}">{esc(t_range)}</text>'
    )

    cx, cy, r = 280, 66, 36
    flame = (
        f'<circle cx="{cx}" cy="{cy - r}" r="10" fill="{C["bg2"]}"/>'
        f'<path d="M{cx} {cy-r-7} C{cx+5} {cy-r-2} {cx+6} {cy-r+3} {cx} {cy-r+6} C{cx-6} {cy-r+3} {cx-5} {cy-r-2} {cx} {cy-r-7} Z" fill="{C["violet"]}"/>'
    )
    center = (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#ringg)" stroke-width="4.5"/>'
        f'{flame}'
        f'<text x="{cx}" y="{cy + 9}" text-anchor="middle" font-family="{SANS}" font-size="26" font-weight="800" fill="{C["silver"]}">{curr}</text>'
        f'<text x="{cx}" y="128" text-anchor="middle" font-family="{SANS}" font-size="13.5" font-weight="700" fill="{C["cyan"]}">Current Streak</text>'
        f'<text x="{cx}" y="150" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{C["muted"]}">{esc(c_range)}</text>'
    )

    right = (
        f'<text x="467" y="74" text-anchor="middle" font-family="{SANS}" font-size="28" font-weight="800" fill="{C["silver"]}">{longest}</text>'
        f'<text x="467" y="106" text-anchor="middle" font-family="{SANS}" font-size="13" font-weight="600" fill="{C["silver"]}">Longest Streak</text>'
        f'<text x="467" y="132" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{C["muted"]}">{esc(l_range)}</text>'
    )

    return card_shell(W, H, "Contribution Streak", "Total contributions, current streak, and longest streak", dividers + left + center + right)


def main():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        stats = fetch_graphql(token)
        source = "graphql"
    else:
        stats = fetch_public_fallback()
        source = "public_fallback"

    (OUT / "stats.svg").write_text(render_stats_svg(stats), encoding="utf-8")
    (OUT / "langs.svg").write_text(render_langs_svg(stats), encoding="utf-8")
    (OUT / "streak.svg").write_text(render_streak_svg(stats), encoding="utf-8")
    print(f"Generated stats.svg, langs.svg, streak.svg via {source}: "
          f"commits={stats['commits']}, stars={stats['stars']}, repos={stats['repos']}, cal_total={stats['calendar_total']}")


if __name__ == "__main__":
    main()
