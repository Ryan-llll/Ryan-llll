#!/usr/bin/env python3
"""Fetch real GitHub stats for Ryan-llll and generate dark crimson-red terminal SVGs."""

from __future__ import annotations

import html
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

USER = os.environ.get("GITHUB_USER", "Ryan-llll")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

FONT = "'JetBrains Mono', 'Fira Code', 'SF Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

BG = "#0d1117"
SURFACE = "#11161d"
BORDER = "#262626"
RED = "#3b82f6"
RED_DARK = "#2563eb"
RED_MID = "#1e3a8a"
RED_DIM = "#172554"
RED_SOFT = "#60a5fa"
WHITE = "#f4f4f5"
GREY = "#a1a1aa"
MUTED = "#71717a"

HEAT_COLORS = {
    0: "#161b22",
    1: RED_DIM,
    2: RED_MID,
    3: RED_DARK,
    4: RED,
}

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def http_get(url: str, headers: dict | None = None) -> bytes:
    req_headers = {"User-Agent": f"{USER}-profile-stats"}
    if TOKEN:
        req_headers["Authorization"] = f"Bearer {TOKEN}"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def http_graphql(query: str, variables: dict) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "User-Agent": f"{USER}-profile-stats",
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]


def fetch_via_graphql() -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node {
                  name
                }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    data = http_graphql(query, {"login": USER})
    u = data["user"]
    repos = u["repositories"]
    stars = sum(n["stargazerCount"] for n in repos["nodes"])
    lang_bytes: dict[str, int] = {}
    for node in repos["nodes"]:
        for edge in node["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = []
    for w in cal["weeks"]:
        days = []
        for d in w["contributionDays"]:
            days.append(
                {
                    "date": d["date"],
                    "count": d["contributionCount"],
                    "level": LEVEL_MAP.get(d["contributionLevel"], 0),
                }
            )
        weeks.append(days)

    return {
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": stars,
        "repos": repos["totalCount"],
        "total_contributions": cal["totalContributions"],
        "languages": lang_bytes,
        "weeks": weeks,
    }


def fetch_via_rest() -> dict:
    user_info = json.loads(http_get(f"https://api.github.com/users/{USER}").decode("utf-8"))
    repos_info = json.loads(
        http_get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner").decode("utf-8")
    )

    own_repos = [r for r in repos_info if not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    lang_bytes: dict[str, int] = {}
    for r in own_repos:
        lang_url = r.get("languages_url")
        if not lang_url:
            continue
        try:
            langs = json.loads(http_get(lang_url).decode("utf-8"))
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
        except Exception:
            if r.get("language"):
                lang_bytes[r["language"]] = lang_bytes.get(r["language"], 0) + 1000

    # PRs and Issues via search API
    prs = 0
    issues = 0
    try:
        pr_res = json.loads(
            http_get(f"https://api.github.com/search/issues?q=author:{USER}+type:pr").decode("utf-8")
        )
        prs = int(pr_res.get("total_count", 0))
        iss_res = json.loads(
            http_get(f"https://api.github.com/search/issues?q=author:{USER}+type:issue").decode("utf-8")
        )
        issues = int(iss_res.get("total_count", 0))
    except Exception:
        pass

    # Public contribution calendar HTML
    cal_html = http_get(f"https://github.com/users/{USER}/contributions").decode("utf-8", errors="replace")

    # Parse cells: data-date="YYYY-MM-DD" id="contribution-day-component-X-Y" ... data-level="N"
    cell_re = re.compile(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-\d+-\d+)"[^>]*data-level="(\d)"'
    )
    tip_re = re.compile(
        r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]+)<'
    )

    tips = {}
    for cid, text in tip_re.findall(cal_html):
        m = re.search(r"(\d+)\s+contribution", text)
        tips[cid] = int(m.group(1)) if m else 0

    days_by_date: dict[str, dict] = {}
    for date_str, cid, lvl in cell_re.findall(cal_html):
        count = tips.get(cid, 0)
        days_by_date[date_str] = {
            "date": date_str,
            "count": count,
            "level": int(lvl),
        }

    sorted_days = [days_by_date[d] for d in sorted(days_by_date.keys())]
    total_contrib = sum(d["count"] for d in sorted_days)
    if total_contrib == 0:
        m_tot = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", cal_html)
        if m_tot:
            total_contrib = int(m_tot.group(1).replace(",", ""))

    # Group sorted_days into weeks of 7 (Sunday..Saturday)
    weeks = []
    if sorted_days:
        first_dt = datetime.strptime(sorted_days[0]["date"], "%Y-%m-%d")
        # GitHub Sunday=0..Saturday=6
        pad = (first_dt.weekday() + 1) % 7
        padded = [None] * pad + sorted_days
        for i in range(0, len(padded), 7):
            weeks.append([d for d in padded[i : i + 7] if d is not None])

    return {
        "commits": total_contrib,
        "prs": prs,
        "issues": issues,
        "stars": stars,
        "repos": int(user_info.get("public_repos", len(own_repos))),
        "total_contributions": total_contrib,
        "languages": lang_bytes,
        "weeks": weeks,
    }


def compute_streaks(weeks: list[list[dict]]) -> tuple[int, int]:
    days = [d for w in weeks for d in w]
    days.sort(key=lambda x: x["date"])
    if not days:
        return 0, 0

    longest = 0
    cur = 0
    for d in days:
        active = d["count"] > 0 or d["level"] > 0
        if active:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0

    # Current streak: walk backwards from today (allow today to be 0 if yesterday was active)
    current_streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0 and days[idx]["level"] == 0:
        idx -= 1
    while idx >= 0 and (days[idx]["count"] > 0 or days[idx]["level"] > 0):
        current_streak += 1
        idx -= 1

    return current_streak, longest


def terminal_chrome(width: int, left_cmd: str, right_label: str = "") -> str:
    rest = left_cmd[2:]
    sec, cmd = rest.split("   ", 1)
    return f"""  <rect x="0.5" y="0.5" width="{width - 1}" height="34" rx="6" fill="{SURFACE}"/>
  <rect x="0.5" y="20" width="{width - 1}" height="14.5" fill="{SURFACE}"/>
  <line x1="1" y1="34.5" x2="{width - 1}" y2="34.5" stroke="{BORDER}" stroke-width="1"/>
  <circle cx="18" cy="17" r="4" fill="{RED}"/>
  <circle cx="32" cy="17" r="4" fill="#3f3f46"/>
  <circle cx="46" cy="17" r="4" fill="{BORDER}"/>
  <text x="58" y="21" font-family="{FONT}" font-size="12" font-weight="600">
    <tspan fill="{RED}">$</tspan>
    <tspan fill="{WHITE}"> {esc(sec)}</tspan>
    <tspan fill="{MUTED}">   {esc(cmd)}</tspan>
  </text>
  <text x="{width - 18}" y="21" text-anchor="end" font-family="{FONT}" font-size="11" fill="{MUTED}">{right_label}</text>"""


def render_stats_svg(stats: dict) -> str:
    w, h = 900, 244
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    metrics = [
        ("Commits (1y)", stats["commits"]),
        ("Pull Requests", stats["prs"]),
        ("Issues", stats["issues"]),
        ("Total Stars", stats["stars"]),
        ("Public Repos", stats["repos"]),
    ]

    metric_rows = []
    y0 = 76
    for idx, (label, val) in enumerate(metrics):
        ry = y0 + idx * 30
        metric_rows.append(
            f'<rect x="26" y="{ry - 16}" width="394" height="24" rx="4" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
            f'<circle cx="40" cy="{ry - 4}" r="3" fill="{RED if idx == 0 else MUTED}"/>'
            f'<text x="52" y="{ry}" font-family="{FONT}" font-size="12" fill="{GREY}">{esc(label)}</text>'
            f'<text x="406" y="{ry}" text-anchor="end" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{WHITE}">{val}</text>'
        )

    # Top languages (up to 5)
    langs = sorted(stats["languages"].items(), key=lambda x: x[1], reverse=True)[:5]
    total_bytes = sum(v for _, v in langs) or 1
    bar_colors = [RED, RED_DARK, RED_SOFT, "#d4d4d8", "#71717a"]

    lang_rows = []
    bar_w = 408
    for idx, (lang, sz) in enumerate(langs):
        pct = (sz / total_bytes) * 100.0
        ly = 72 + idx * 31
        fill_w = max(6.0, (pct / 100.0) * bar_w)
        col = bar_colors[idx % len(bar_colors)]
        lang_rows.append(
            f'<text x="456" y="{ly}" font-family="{FONT}" font-size="11.5" fill="{WHITE}">{esc(lang)}</text>'
            f'<text x="864" y="{ly}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{GREY}">{pct:.1f}%</text>'
            f'<rect x="456" y="{ly + 6}" width="{bar_w}" height="7" rx="3.5" fill="#161b22"/>'
            f'<rect x="456" y="{ly + 6}" width="{fill_w:.1f}" height="7" rx="3.5" fill="{col}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="GitHub Stats and Languages">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
{terminal_chrome(w, f"$ stats   gh api /users/{USER}", f'synced {updated}')}

  <text x="26" y="51" font-family="{FONT}" font-size="11" font-weight="600" fill="{RED}">GITHUB METRICS</text>
  <line x1="438" y1="48" x2="438" y2="222" stroke="{BORDER}" stroke-width="1"/>
  <text x="456" y="51" font-family="{FONT}" font-size="11" font-weight="600" fill="{RED}">TOP LANGUAGES</text>

  <g>
    {"".join(metric_rows)}
  </g>
  <g>
    {"".join(lang_rows)}
  </g>
</svg>
"""


def render_contributions_svg(stats: dict) -> str:
    w, h = 900, 214
    weeks = stats["weeks"][-53:]
    cur_streak, longest_streak = compute_streaks(weeks)

    cell = 12
    gap = 3
    pitch = cell + gap
    grid_w = len(weeks) * pitch - gap
    x0 = (w - grid_w) // 2
    y0 = 56

    rects = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            cx = x0 + wi * pitch
            cy = y0 + di * pitch
            lvl = max(0, min(4, int(day.get("level", 0))))
            col = HEAT_COLORS[lvl]
            rects.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="2.5" fill="{col}"/>'
            )

    # Legend
    lx0 = w - 150
    legend = [f'<text x="{lx0 - 8}" y="191" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{MUTED}">Less</text>']
    for i in range(5):
        legend.append(
            f'<rect x="{lx0 + i * 15}" y="181" width="11" height="11" rx="2" fill="{HEAT_COLORS[i]}"/>'
        )
    legend.append(
        f'<text x="{lx0 + 80}" y="191" font-family="{FONT}" font-size="10.5" fill="{MUTED}">More</text>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="GitHub Contribution Heatmap">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
{terminal_chrome(w, "$ activity   git log --oneline --all", f'<tspan fill="{RED}" font-weight="700">{stats["total_contributions"]}</tspan> contributions (1y)')}

  <g>
    {"".join(rects)}
  </g>

  <line x1="26" y1="168" x2="{w - 26}" y2="168" stroke="{BORDER}" stroke-width="1"/>
  <text x="26" y="191" font-family="{FONT}" font-size="11.5" fill="{GREY}">
    Current streak: <tspan fill="{WHITE}" font-weight="700">{cur_streak}d</tspan>
    <tspan fill="{MUTED}">  ·  </tspan>
    Longest streak: <tspan fill="{RED}" font-weight="700">{longest_streak}d</tspan>
  </text>
  <g>
    {"".join(legend)}
  </g>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    if TOKEN:
        stats = fetch_via_graphql()
    else:
        stats = fetch_via_rest()

    (ASSETS / "stats.svg").write_text(render_stats_svg(stats), encoding="utf-8")
    (ASSETS / "contributions.svg").write_text(render_contributions_svg(stats), encoding="utf-8")
    print("Generated stats.svg and contributions.svg:", {k: v for k, v in stats.items() if k != "weeks"})


if __name__ == "__main__":
    main()
