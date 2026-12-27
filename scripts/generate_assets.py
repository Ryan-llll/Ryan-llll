#!/usr/bin/env python3
"""Generate modular dark-terminal SVGs for Ryan-llll GitHub profile README."""

import html
import os
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
AVATAR_PATH = ROOT / "scripts" / "avatar.jpg"

FONT = "'JetBrains Mono', 'Fira Code', 'SF Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

BG = "#0d1117"
SURFACE = "#11161d"
BORDER = "#262626"
RED = "#3b82f6"
RED_DARK = "#2563eb"
RED_DIM = "#1e3a8a"
RED_SOFT = "#60a5fa"
WHITE = "#f4f4f5"
GREY = "#a1a1aa"
MUTED = "#71717a"


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def terminal_chrome(width: int, left_cmd: str, right_label: str = "") -> str:
    """Render a crisp 34px terminal top bar."""
    # Parse "$ section   command" styling if starts with "$ "
    left_el = ""
    if left_cmd.startswith("$ "):
        rest = left_cmd[2:]
        parts = rest.split("   ", 1)
        if len(parts) == 2:
            sec, cmd = parts
            left_el = (
                f'<text x="58" y="21" font-family="{FONT}" font-size="12" font-weight="600">'
                f'<tspan fill="{RED}">$</tspan>'
                f'<tspan fill="{WHITE}"> {esc(sec)}</tspan>'
                f'<tspan fill="{MUTED}">   {esc(cmd)}</tspan>'
                f'</text>'
            )
        else:
            left_el = (
                f'<text x="58" y="21" font-family="{FONT}" font-size="12" font-weight="600">'
                f'<tspan fill="{RED}">$</tspan>'
                f'<tspan fill="{WHITE}"> {esc(rest)}</tspan>'
                f'</text>'
            )
    else:
        left_el = f'<text x="58" y="21" font-family="{FONT}" font-size="12" fill="{GREY}">{esc(left_cmd)}</text>'

    right_el = ""
    if right_label:
        right_el = (
            f'<text x="{width - 18}" y="21" text-anchor="end" font-family="{FONT}" '
            f'font-size="11" fill="{MUTED}">{right_label}</text>'
        )

    return f"""  <rect x="0.5" y="0.5" width="{width - 1}" height="34" rx="6" fill="{SURFACE}"/>
  <rect x="0.5" y="20" width="{width - 1}" height="14.5" fill="{SURFACE}"/>
  <line x1="1" y1="34.5" x2="{width - 1}" y2="34.5" stroke="{BORDER}" stroke-width="1"/>
  <circle cx="18" cy="17" r="4" fill="{RED}"/>
  <circle cx="32" cy="17" r="4" fill="#3f3f46"/>
  <circle cx="46" cy="17" r="4" fill="{BORDER}"/>
  {left_el}
  {right_el}"""


# 5x7 pixel font for "RAYAN"
PIXEL_FONT = {
    "R": [
        "11110",
        "10001",
        "10001",
        "11110",
        "10100",
        "10010",
        "10001",
    ],
    "A": [
        "01110",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "10001",
    ],
    "Y": [
        "10001",
        "10001",
        "01010",
        "00100",
        "00100",
        "00100",
        "00100",
    ],
    "N": [
        "10001",
        "11001",
        "10101",
        "10011",
        "10001",
        "10001",
        "10001",
    ],
}


def generate_halftone_portrait(x0: int, y0: int, size: int, grid: int = 34) -> str:
    """Convert avatar.jpg into a moody crimson-red halftone dot-matrix portrait."""
    img = Image.open(AVATAR_PATH).convert("L")
    w, h = img.size
    # Crop slightly to center the glowing figure and dark forest framing
    crop_box = (int(w * 0.08), int(h * 0.12), int(w * 0.92), int(h * 0.96))
    img = img.crop(crop_box).resize((grid, grid), Image.Resampling.LANCZOS)

    pitch = size / grid
    dots = []
    for row in range(grid):
        for col in range(grid):
            lum = img.getpixel((col, row)) / 255.0
            # Boost midtones slightly so the dark forest texture shows subtly
            val = lum ** 0.78
            if val < 0.03:
                continue
            cx = x0 + (col + 0.5) * pitch
            cy = y0 + (row + 0.5) * pitch
            r = 0.55 + val * (pitch * 0.43)

            if val > 0.85:
                color = RED_SOFT
                opacity = 0.98
            elif val > 0.50:
                color = RED
                opacity = 0.92
            elif val > 0.22:
                color = RED_DARK
                opacity = 0.82
            else:
                color = RED_DIM
                opacity = 0.65

            dots.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.2f}" '
                f'fill="{color}" fill-opacity="{opacity:.2f}"/>'
            )
    return "\n    ".join(dots)


def generate_header() -> None:
    w, h = 900, 266
    px, py, psize = 26, 52, 192

    # Corner bracket helper for portrait frame
    b = 10
    brackets = f"""
    <path d="M {px} {py+b} L {px} {py} L {px+b} {py}" fill="none" stroke="{RED}" stroke-width="1.5"/>
    <path d="M {px+psize-b} {py} L {px+psize} {py} L {px+psize} {py+b}" fill="none" stroke="{RED}" stroke-width="1.5"/>
    <path d="M {px} {py+psize-b} L {px} {py+psize} L {px+b} {py+psize}" fill="none" stroke="{RED}" stroke-width="1.5"/>
    <path d="M {px+psize-b} {py+psize} L {px+psize} {py+psize} L {px+psize} {py+psize-b}" fill="none" stroke="{RED}" stroke-width="1.5"/>"""

    portrait_dots = generate_halftone_portrait(px + 6, py + 6, psize - 12, grid=34)

    # Pixel wordmark "RAYAN"
    word = "RAYAN"
    cell = 11
    gap = 2
    step = cell + gap
    wx0, wy0 = 250, 74
    word_rects = []
    cur_x = wx0
    for ch in word:
        glyph = PIXEL_FONT[ch]
        for r_idx, row_str in enumerate(glyph):
            for c_idx, bit in enumerate(row_str):
                if bit == "1":
                    rx = cur_x + c_idx * step
                    ry = wy0 + r_idx * step
                    # Subtle dark-red shadow + crisp crimson block
                    word_rects.append(
                        f'<rect x="{rx + 2}" y="{ry + 2}" width="{cell}" height="{cell}" rx="1.5" fill="{RED_DIM}" fill-opacity="0.55"/>'
                    )
                    fill = RED_SOFT if r_idx == 0 else (RED if r_idx < 5 else RED_DARK)
                    word_rects.append(
                        f'<rect x="{rx}" y="{ry}" width="{cell}" height="{cell}" rx="1.5" fill="{fill}"/>'
                    )
        cur_x += 5 * step + 16

    tags = ["PERN STACK", "AI SYSTEMS", "BUG BOUNTY"]
    tag_svg = []
    tx = 250
    for t in tags:
        tw = len(t) * 7.2 + 20
        tag_svg.append(
            f'<rect x="{tx}" y="220" width="{tw:.0f}" height="24" rx="4" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
            f'<text x="{tx + tw/2:.1f}" y="236" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{GREY}">{esc(t)}</text>'
        )
        tx += int(tw) + 10

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Rayan Amlal Terminal Header">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
{terminal_chrome(w, "ryan@aui:~ — bash", f'<tspan fill="{RED}">●</tspan> ONLINE · IFRANE, MA')}

  <!-- Left: Halftone Crimson Portrait -->
  <rect x="{px}" y="{py}" width="{psize}" height="{psize}" rx="4" fill="#080b10" stroke="{BORDER}" stroke-width="1"/>
  <g>
    {portrait_dots}
  </g>
  {brackets}

  <!-- Right: Prompt + Pixel Wordmark + Bio -->
  <text x="250" y="62" font-family="{FONT}" font-size="11.5" fill="{MUTED}">
    <tspan fill="{RED}">$</tspan> whoami --verbose
  </text>

  <g>
    {"".join(word_rects)}
  </g>

  <text x="250" y="184" font-family="{FONT}" font-size="13.5" font-weight="600" fill="{WHITE}">
    CS student at Al Akhawayn University (Honors, 3.65 GPA)
  </text>
  <text x="250" y="205" font-family="{FONT}" font-size="12.5" fill="{GREY}">
    Full-stack web &amp; AI  <tspan fill="{RED}">·</tspan>  Ifrane / Casablanca, MA
  </text>

  <g>
    {"".join(tag_svg)}
  </g>
</svg>
"""
    (ASSETS / "header.svg").write_text(svg, encoding="utf-8")


def generate_about() -> None:
    w, h = 900, 310
    milestones = [
        ("2026", "a8f3c1d", "Shipped Rhythm (PERN habit tracker), Aperta (hackathon study app), Gym Planner", True),
        ("2026", "7b2e904", "Student Librarian at Al Akhawayn University Library", False),
        ("2025", "4d91a52", "Built Point Noir (real-time community incident map) & started CS @ AUI", False),
        ("2024", "2c60f18", "Built BrockOnline (campus student marketplace)", False),
        ("2022", "0e14b9a", "Freelance Web Dev & Bug Bounty Security Researcher (Upwork)", False),
    ]

    gx = 42
    y_start = 74
    step = 48
    y_end = y_start + (len(milestones) - 1) * step

    rows = [
        f'<line x1="{gx}" y1="{y_start}" x2="{gx}" y2="{y_end}" stroke="{RED_DARK}" stroke-width="2"/>'
    ]
    for idx, (year, sha, desc, is_head) in enumerate(milestones):
        cy = y_start + idx * step
        if is_head:
            rows.append(
                f'<circle cx="{gx}" cy="{cy}" r="7" fill="{RED}" fill-opacity="0.22"/>'
                f'<circle cx="{gx}" cy="{cy}" r="4.5" fill="{RED}" stroke="{BG}" stroke-width="1.5"/>'
            )
        else:
            rows.append(
                f'<circle cx="{gx}" cy="{cy}" r="4" fill="{BG}" stroke="{RED}" stroke-width="2"/>'
            )

        # Year pill
        rows.append(
            f'<rect x="64" y="{cy - 11}" width="48" height="22" rx="4" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
            f'<text x="88" y="{cy + 4}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{RED if is_head else WHITE}">{year}</text>'
        )
        # Short hash
        rows.append(
            f'<text x="124" y="{cy + 4}" font-family="{FONT}" font-size="11.5" fill="{MUTED}">{sha}</text>'
        )
        # Description
        rows.append(
            f'<text x="190" y="{cy + 4}" font-family="{FONT}" font-size="12.5" fill="{WHITE if is_head else GREY}">{esc(desc)}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="About Git Log Timeline">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
{terminal_chrome(w, "$ about   git log --graph", f'5 commits · <tspan fill="{RED}">HEAD -&gt; main</tspan>')}
  <g>
    {"".join(rows)}
  </g>
</svg>
"""
    (ASSETS / "about.svg").write_text(svg, encoding="utf-8")


def generate_stack() -> None:
    w, h = 900, 294

    # 12 crisp icon definitions inside a 24x24 viewBox translated to tile icon slot
    items = [
        ("JavaScript", "Language", f'<rect x="3" y="3" width="18" height="18" rx="2.5" fill="none" stroke="{RED}" stroke-width="1.6"/><text x="12" y="16" text-anchor="middle" font-family="{FONT}" font-size="9.5" font-weight="700" fill="{WHITE}">JS</text>'),
        ("Python", "Language", f'<path d="M12 3c-3 0-3 1.5-3 3v2h5v1H7c-2 0-3.5 1.5-3.5 3.5S5 16 7 16h1.5v-2c0-1.5 1-2.5 2.5-2.5h4c1.2 0 2-0.8 2-2V6c0-1.5-1.2-3-5-3z" fill="none" stroke="{RED}" stroke-width="1.5"/><circle cx="10" cy="5.8" r="0.8" fill="{WHITE}"/><path d="M12 21c3 0 3-1.5 3-3v-2h-5v-1h7c2 0 3.5-1.5 3.5-3.5S19 8 17 8h-1.5v2c0 1.5-1 2.5-2.5 2.5H9c-1.2 0-2 .8-2 2V18c0 1.5 1.2 3 5 3z" fill="none" stroke="{GREY}" stroke-width="1.5"/>'),
        ("Node.js", "Runtime", f'<polygon points="12,2.5 20.5,7.2 20.5,16.8 12,21.5 3.5,16.8 3.5,7.2" fill="none" stroke="{RED}" stroke-width="1.6"/><text x="12" y="15" text-anchor="middle" font-family="{FONT}" font-size="8" font-weight="700" fill="{WHITE}">JS</text>'),
        ("Express", "Backend", f'<text x="12" y="16" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="{WHITE}">e<tspan fill="{RED}">x</tspan></text>'),
        ("React", "Frontend", f'<circle cx="12" cy="12" r="2" fill="{RED}"/><ellipse cx="12" cy="12" rx="9" ry="3.5" fill="none" stroke="{WHITE}" stroke-width="1.3"/><ellipse cx="12" cy="12" rx="9" ry="3.5" transform="rotate(60 12 12)" fill="none" stroke="{GREY}" stroke-width="1.3"/><ellipse cx="12" cy="12" rx="9" ry="3.5" transform="rotate(120 12 12)" fill="none" stroke="{GREY}" stroke-width="1.3"/>'),
        ("PostgreSQL", "Database", f'<ellipse cx="12" cy="6.5" rx="7" ry="2.8" fill="none" stroke="{RED}" stroke-width="1.5"/><path d="M5 6.5v11c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8v-11" fill="none" stroke="{WHITE}" stroke-width="1.5"/><path d="M5 12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8" fill="none" stroke="{GREY}" stroke-width="1.3"/>'),
        ("Tailwind CSS", "Styling", f'<path d="M6.5 10.5c1-2.5 2.7-3.5 5-3.5 3 0 3.4 2.2 4.8 2.6 1 .3 1.9-.1 2.7-1.1-.9 2.5-2.6 3.5-5 3.5-3 0-3.4-2.2-4.8-2.6-1-.3-1.9.1-2.7 1.1zM3.5 16.5c1-2.5 2.7-3.5 5-3.5 3 0 3.4 2.2 4.8 2.6 1 .3 1.9-.1 2.7-1.1-.9 2.5-2.6 3.5-5 3.5-3 0-3.4-2.2-4.8-2.6-1-.3-1.9.1-2.7 1.1z" fill="none" stroke="{RED}" stroke-width="1.5" stroke-linejoin="round"/>'),
        ("Shadcn UI", "Components", f'<rect x="3.5" y="3.5" width="17" height="17" rx="3" fill="none" stroke="{BORDER}" stroke-width="1.4"/><line x1="15.5" y1="7" x2="7" y2="15.5" stroke="{WHITE}" stroke-width="1.8" stroke-linecap="round"/><line x1="17" y1="12" x2="12" y2="17" stroke="{RED}" stroke-width="1.8" stroke-linecap="round"/>'),
        ("Git", "VCS", f'<circle cx="7.5" cy="6.5" r="2.2" fill="none" stroke="{WHITE}" stroke-width="1.5"/><circle cx="7.5" cy="17.5" r="2.2" fill="none" stroke="{WHITE}" stroke-width="1.5"/><circle cx="16.5" cy="9.5" r="2.2" fill="none" stroke="{RED}" stroke-width="1.5"/><path d="M7.5 8.7v6.6M7.5 11.5c0-2 9-0.5 9-2" fill="none" stroke="{RED}" stroke-width="1.5"/>'),
        ("Prisma", "ORM", f'<polygon points="12,3 20,17.5 11.5,20.5 4.5,16" fill="none" stroke="{WHITE}" stroke-width="1.5" stroke-linejoin="round"/><line x1="12" y1="3" x2="11.5" y2="20.5" stroke="{RED}" stroke-width="1.5"/>'),
        ("Vite", "Bundler", f'<polygon points="13.5,2.5 5.5,13.5 11.5,13.5 10,21.5 18.5,10 12.5,10" fill="none" stroke="{RED}" stroke-width="1.6" stroke-linejoin="round"/>'),
        ("TypeScript", "Language", f'<rect x="3" y="3" width="18" height="18" rx="2.5" fill="none" stroke="{RED}" stroke-width="1.6"/><text x="12" y="16" text-anchor="middle" font-family="{FONT}" font-size="9.5" font-weight="700" fill="{WHITE}">TS</text>'),
    ]

    cols = 4
    tw, th = 202, 66
    gx, gy = 14, 14
    x0, y0 = 24, 54

    tiles = []
    for i, (name, cat, icon_paths) in enumerate(items):
        r = i // cols
        c = i % cols
        x = x0 + c * (tw + gx)
        y = y0 + r * (th + gy)
        tiles.append(f"""  <g>
    <rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="5" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>
    <rect x="{x + 12}" y="{y + 13}" width="40" height="40" rx="5" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
    <g transform="translate({x + 20}, {y + 21})">
      {icon_paths}
    </g>
    <text x="{x + 64}" y="{y + 30}" font-family="{FONT}" font-size="13" font-weight="600" fill="{WHITE}">{esc(name)}</text>
    <text x="{x + 64}" y="{y + 47}" font-family="{FONT}" font-size="11" fill="{MUTED}">{esc(cat)}</text>
  </g>""")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Tech Stack">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
{terminal_chrome(w, "$ stack   ls ~/stack | wc -l", f'<tspan fill="{RED}" font-weight="700">12</tspan> tools')}
{"".join(tiles)}
</svg>
"""
    (ASSETS / "stack.svg").write_text(svg, encoding="utf-8")


def generate_projects() -> None:
    # Header bar
    w, h = 900, 36
    hdr = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Pinned Projects Header">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
{terminal_chrome(w, "$ projects   gh repo list --pinned", f'<tspan fill="{RED}">5</tspan> repositories')}
</svg>
"""
    (ASSETS / "projects-header.svg").write_text(hdr, encoding="utf-8")

    projects = [
        {
            "file": "project-rhythm.svg",
            "name": "Rhythm",
            "badge": "PERN",
            "line1": "Full-stack habit tracker with daily streaks,",
            "line2": "analytics, and progress check-ins.",
            "tags": ["React", "Node.js", "Express", "PostgreSQL"],
        },
        {
            "file": "project-aperta.svg",
            "name": "Aperta",
            "badge": "HACKATHON",
            "line1": "Hackathon study app built for fast",
            "line2": "collaborative learning and review.",
            "tags": ["TypeScript", "React", "Tailwind", "AI"],
        },
        {
            "file": "project-gym-planner.svg",
            "name": "Gym Planner",
            "badge": "LIVE ↗",
            "line1": "Workout &amp; split planner with progressive",
            "line2": "overload tracking deployed on Vercel.",
            "tags": ["TypeScript", "React", "Vite", "Vercel"],
        },
        {
            "file": "project-point-noir.svg",
            "name": "Point Noir",
            "badge": "REAL-TIME",
            "line1": "Real-time community incident map for",
            "line2": "live local safety &amp; event reporting.",
            "tags": ["JavaScript", "Maps", "Node.js", "PostgreSQL"],
        },
        {
            "file": "project-brockonline.svg",
            "name": "BrockOnline",
            "badge": "MARKETPLACE",
            "line1": "Campus student marketplace for buying,",
            "line2": "selling, and trading student gear.",
            "tags": ["JavaScript", "React", "Express", "SQL"],
        },
    ]

    cw, ch = 440, 162
    for p in projects:
        bw = len(p["badge"].replace("&amp;", "&")) * 7 + 18
        tag_els = []
        tx = 20
        for t in p["tags"]:
            tw = len(t) * 6.8 + 18
            tag_els.append(
                f'<rect x="{tx}" y="120" width="{tw:.0f}" height="22" rx="4" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
                f'<text x="{tx + tw/2:.1f}" y="135" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{GREY}">{esc(t)}</text>'
            )
            tx += int(tw) + 8

        card = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} {ch}" width="100%" role="img" aria-label="{esc(p['name'])} Project Card">
  <rect x="0.5" y="0.5" width="{cw - 1}" height="{ch - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
  <rect x="0.5" y="0.5" width="3" height="{ch - 1}" rx="1.5" fill="{RED}"/>

  <!-- Repo icon + Title -->
  <path d="M22 23h9v13H22z" fill="none" stroke="{RED}" stroke-width="1.4"/>
  <line x1="22" y1="32" x2="31" y2="32" stroke="{RED}" stroke-width="1.2"/>
  <text x="40" y="34" font-family="{FONT}" font-size="15.5" font-weight="700" fill="{WHITE}">{esc(p['name'])}</text>

  <!-- Badge -->
  <rect x="{cw - 18 - bw}" y="19" width="{bw}" height="21" rx="4" fill="{RED}" fill-opacity="0.12" stroke="{RED_DIM}" stroke-width="1"/>
  <text x="{cw - 18 - bw/2:.1f}" y="33" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="600" fill="{RED_SOFT}">{p['badge']}</text>

  <!-- Description -->
  <text x="20" y="68" font-family="{FONT}" font-size="12" fill="{GREY}">{p['line1']}</text>
  <text x="20" y="88" font-family="{FONT}" font-size="12" fill="{GREY}">{p['line2']}</text>

  <!-- Tech tags -->
  <g>
    {"".join(tag_els)}
  </g>
</svg>
"""
        (ASSETS / p["file"]).write_text(card, encoding="utf-8")


def generate_footer() -> None:
    pills = [
        ("footer-github.svg", "GitHub", "Ryan-llll"),
        ("footer-linkedin.svg", "LinkedIn", "rayan-amlal"),
        ("footer-email.svg", "Email", "r.amlal@aui.ma"),
    ]
    pw, ph = 210, 40
    for fname, label, sub in pills:
        pill = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {pw} {ph}" width="100%" role="img" aria-label="{esc(label)}">
  <rect x="0.5" y="0.5" width="{pw - 1}" height="{ph - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
  <circle cx="20" cy="20" r="3.5" fill="{RED}"/>
  <text x="32" y="24" font-family="{FONT}" font-size="12.5" font-weight="600" fill="{WHITE}">{esc(label)}</text>
  <text x="{pw - 14}" y="24" text-anchor="end" font-family="{FONT}" font-size="11" fill="{MUTED}">{esc(sub)}</text>
</svg>
"""
        (ASSETS / fname).write_text(pill, encoding="utf-8")

    # Bottom prompt bar
    w, h = 900, 38
    prompt = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="git push origin main">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
  <text x="20" y="23" font-family="{FONT}" font-size="12.5">
    <tspan fill="{RED}" font-weight="700">$</tspan>
    <tspan fill="{GREY}"> git push origin main</tspan>
  </text>
  <rect x="192" y="13" width="8" height="14" rx="1" fill="{RED}"/>
  <text x="{w - 20}" y="23" text-anchor="end" font-family="{FONT}" font-size="11" fill="{MUTED}">Ryan-llll/Ryan-llll</text>
</svg>
"""
    (ASSETS / "footer-prompt.svg").write_text(prompt, encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    generate_header()
    generate_about()
    generate_stack()
    generate_projects()
    generate_footer()
    print("Generated static profile SVGs in", ASSETS)


if __name__ == "__main__":
    main()
