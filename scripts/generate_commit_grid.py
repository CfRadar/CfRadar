#!/usr/bin/env python3
"""
Self-hosted Commit-Grid GitHub Profile SVG Generator for @CfRadar.
Generates crisp dark-terminal contribution-grid SVG cards directly from
live GitHub API data with zero external dependencies (Python 3 stdlib only).
"""

import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = os.environ.get("GITHUB_USERNAME", "CfRadar")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.environ.get("OUT_DIR", "assets")

# Warm Peach-Coral & Cozy Cocoa-Dark palette (matched to @CfRadar's GitHub PFP)
BG_CARD = "#16100e"
BG_INNER = "#100b0a"
BORDER = "#38241e"
BORDER_SUBTLE = "#2b1b17"
TEXT_PRIMARY = "#fff5f0"
TEXT_SECONDARY = "#ebd0c8"
TEXT_MUTED = "#b08e84"
GREEN_LEVELS = ["#261916", "#592b24", "#9c473d", "#e37268", "#ffa499"]
AVATAR_GREEN_8 = [
    "#1c1210",
    "#3b1d19",
    "#5e2c25",
    "#873d34",
    "#b35147",
    "#dc6b61",
    "#f5897f",
    "#ffb3a8",
]
LANG_SHADES = ["#ffa499", "#e37268", "#9c473d", "#592b24", "#b08e84"]

LANG_DOT_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Python": "#3572A5",
    "Dart": "#00B4AB",
}

# High-detail 38x38 8-level luminance grid of @CfRadar's LinkedIn portrait
AVATAR_GRID = [
    "45233322233333443322205422442113543213",
    "44334212345443433323216513332012444323",
    "34443222334554433334116413432113444324",
    "23432223332353434334336322233113554434",
    "23322223333364544345445312233213444454",
    "23323222345575555455555423333344445554",
    "23222232244675564344432354322455544432",
    "21212322234575333100001135442354333322",
    "23322323223563100000001002444433322223",
    "23323322243542002421000000234433321123",
    "11112223235422037776533100012333332222",
    "22112222344300167777776510101355454221",
    "22212213554200167777777740111234333222",
    "22211123223200266777776540011024442222",
    "12201113223200332136621331001003355413",
    "11111212222100455326633452000002456433",
    "11111112100002432457754343000014545422",
    "11112234200004766777777777200123433423",
    "11112333320005777777777777500023223432",
    "11111111320005777753447777500012133322",
    "11121001320003777753457777420012112221",
    "21121010110013677545543576330121100122",
    "21122111111002465257763465201322111122",
    "01221111111100355653356654002234312332",
    "11111100001420145565565542001222223322",
    "00001100111310112343344211012332233222",
    "00001211222430120011111022002333322332",
    "00001212221473251000000163012221122221",
    "00001101110575465321123575111110111121",
    "00000100012441777655556777412211121122",
    "00012222333211677776677777401234333333",
    "03133353321110277776677777101112321111",
    "34433322111111037777777772000111122323",
    "44422111111100002777777720000110111235",
    "42111101111100000147763000000100010111",
    "31110000000000000000000000000100000111",
    "20010000000100000000000000000000000010",
    "11010000010000000000000000000000000000",
]

# 5x7 dot-matrix pixel font for "Anurag Yadav"
PIXEL_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "g": ["00000", "00000", "01111", "10001", "01111", "00001", "01110"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "v": ["00000", "00000", "10001", "10001", "10001", "01010", "00100"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}

FEATURED_REPOS = [
    {
        "name": "NovaCPP",
        "desc": "A reactive C++17 web & agentic AI framework with declarative components and session isolation.",
        "lang": "C",
        "stars": 11,
    },
    {
        "name": "Smriti",
        "desc": "Culturally-attuned cognitive care & memory assistance ecosystem (Flutter, React, Node.js, FastAPI).",
        "lang": "Dart",
        "stars": 0,
    },
    {
        "name": "InkBook",
        "desc": "Paper-notebook notes & exam-prep platform with Excalidraw sketches, KaTeX math & live sharing.",
        "lang": "TypeScript",
        "stars": 0,
    },
    {
        "name": "backend-basic-login-Signup",
        "desc": "Maintained open-source WebOS starter with CONTRIBUTING.md, 50+ scoped issues & active PR reviews.",
        "lang": "TypeScript",
        "stars": 0,
    },
]


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def gh_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "CfRadar-Commit-Grid",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_contributions(username: str):
    """Fetch last-year daily contributions from public contributions JSON API."""
    try:
        url = f"https://github-contributions-api.jogruber.de/v4/{username}?y=last"
        req = urllib.request.Request(url, headers={"User-Agent": "CfRadar-Commit-Grid"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        contribs = payload.get("contributions", [])
        if contribs:
            return contribs
    except Exception:
        pass

    # Fallback: synthetic empty 365-day array if offline
    today = datetime.now(timezone.utc).date()
    return [
        {"date": (today - timedelta(days=364 - i)).isoformat(), "count": 0, "level": 0}
        for i in range(365)
    ]


def compute_streaks(contribs: list):
    total = sum(d.get("count", 0) for d in contribs)
    longest = 0
    longest_range = ("", "")
    cur_run = 0
    cur_start = ""

    for d in contribs:
        if d.get("count", 0) > 0:
            if cur_run == 0:
                cur_start = d["date"]
            cur_run += 1
            if cur_run >= longest:
                longest = cur_run
                longest_range = (cur_start, d["date"])
        else:
            cur_run = 0

    # Current streak ending today or yesterday
    current = 0
    curr_end = ""
    curr_start = ""
    for d in reversed(contribs):
        if d.get("count", 0) > 0:
            if current == 0:
                curr_end = d["date"]
            curr_start = d["date"]
            current += 1
        elif current > 0:
            break
        else:
            # Allow today = 0 if yesterday > 0
            continue

    # If last two days are 0, current streak is 0
    if len(contribs) >= 2 and contribs[-1].get("count", 0) == 0 and contribs[-2].get("count", 0) == 0:
        current = 0
        curr_start = curr_end = ""

    return {
        "total": total,
        "longest": longest,
        "longest_range": longest_range,
        "current": current,
        "current_range": (curr_start, curr_end),
    }


def fetch_github_stats(username: str):
    stats = {
        "name": "Anurag Yadav",
        "location": "Indore",
        "repos": 38,
        "stars": 11,
        "prs": 15,
        "issues": 54,
        "commits": 563,
        "languages": [
            ("C", 66),
            ("C++", 10),
            ("Python", 9),
            ("JavaScript", 8),
            ("TypeScript", 7),
        ],
        "projects": list(FEATURED_REPOS),
    }

    try:
        user = gh_get(f"https://api.github.com/users/{username}")
        stats["name"] = user.get("name") or stats["name"]
        stats["location"] = user.get("location") or stats["location"]
        stats["repos"] = user.get("public_repos", stats["repos"])

        repos = gh_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
        own_repos = [r for r in repos if not r.get("fork") and r.get("name") != username]
        stats["stars"] = sum(r.get("stargazers_count", 0) for r in own_repos)
        repo_map = {r["name"]: r for r in own_repos}

        # Update featured repo live star counts / descriptions
        for proj in stats["projects"]:
            r = repo_map.get(proj["name"])
            if r:
                proj["stars"] = r.get("stargazers_count", proj["stars"])
                if r.get("language"):
                    proj["lang"] = r["language"]
                if r.get("description"):
                    proj["desc"] = r["description"]

        # Exact language bytes across top 18 original repos
        ranked = sorted(
            own_repos,
            key=lambda r: (r.get("stargazers_count", 0) * 50 + r.get("forks_count", 0) * 20, r.get("pushed_at", "")),
            reverse=True,
        )
        ignored = {"Batchfile", "CSS", "SCSS", "Makefile", "CMake", "Dockerfile", "HTML"}
        lang_bytes = {}
        for r in ranked[:18]:
            try:
                langs = gh_get(r["languages_url"])
            except Exception:
                langs = {}
            for k, v in langs.items():
                if k not in ignored and v > 0:
                    lang_bytes[k] = lang_bytes.get(k, 0) + v

        top5 = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
        if top5:
            tot = sum(v for _, v in top5) or 1
            langs_pct = [[k, max(1, round(100 * v / tot))] for k, v in top5]
            diff = 100 - sum(p for _, p in langs_pct)
            langs_pct[0][1] = max(1, langs_pct[0][1] + diff)
            stats["languages"] = [(k, p) for k, p in langs_pct]

        # PRs & Issues count via GitHub Search API
        try:
            pr_res = gh_get(f"https://api.github.com/search/issues?q=author:{username}+type:pr&per_page=1")
            stats["prs"] = pr_res.get("total_count", stats["prs"])
        except Exception:
            pass
        try:
            iss_res = gh_get(f"https://api.github.com/search/issues?q=author:{username}+type:issue&per_page=1")
            stats["issues"] = iss_res.get("total_count", stats["issues"])
        except Exception:
            pass
    except Exception:
        pass

    return stats


def mini_grid_icon(x: float, y: float) -> str:
    cols = [GREEN_LEVELS[2], GREEN_LEVELS[4], GREEN_LEVELS[4], GREEN_LEVELS[3]]
    rects = []
    for i in range(4):
        rx = x + (i % 2) * 7
        ry = y + (i // 2) * 7
        rects.append(f'<rect x="{rx}" y="{ry}" width="5.5" height="5.5" rx="1.2" fill="{cols[i]}" />')
    return "".join(rects)


def render_header_svg(stats: dict) -> str:
    w, h = 920, 275
    # High-detail 38x38 8-level avatar mosaic on left (fits cleanly in 236x236 box)
    cell = 5.2
    gap = 1.0
    step = cell + gap
    ax0, ay0 = 26, 20
    mosaic_size = len(AVATAR_GRID) * step - gap
    mosaic = []
    for r, row in enumerate(AVATAR_GRID):
        for c, ch in enumerate(row):
            lvl = int(ch)
            anim_attr = ""
            if lvl >= 2:
                # Smooth diagonal shimmer wave sweeping across the portrait
                delay = (r + c) * 0.055
                cls = "px-bright" if lvl >= 5 else "px-mid"
                anim_attr = f' class="{cls}" style="animation-delay:{delay:.2f}s"'
            mosaic.append(
                f'<rect x="{ax0 + c * step:.1f}" y="{ay0 + r * step:.1f}" '
                f'width="{cell}" height="{cell}" rx="1.2" fill="{AVATAR_GREEN_8[lvl]}"{anim_attr} />'
            )

    # Pixel-font "Anurag Yadav" on right
    name_str = "Anurag Yadav"
    px_cols = []
    for ch in name_str:
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        gw = len(glyph[0])
        for col_idx in range(gw):
            px_cols.append([glyph[row_idx][col_idx] == "1" for row_idx in range(7)])
        px_cols.append([False] * 7)  # 1-col letter spacing

    # Fit pixel-font name cleanly inside [bx0 .. w - 28] with zero overflow
    total_cols = len(px_cols)
    bx0, by0 = 300, 48
    avail_w = (w - 28) - bx0
    bstep = avail_w / max(total_cols, 1)
    bcell = round(bstep * 0.78, 2)
    banner_cells = []
    for c in range(total_cols):
        for r in range(7):
            lit = px_cols[c][r]
            if lit:
                # Subtle bright variation across rows + wave shimmer
                fill = GREEN_LEVELS[4] if (r + c) % 3 != 0 else GREEN_LEVELS[3]
                delay = (c * 0.045) + (r * 0.03)
                banner_cells.append(
                    f'<rect x="{bx0 + c * bstep:.1f}" y="{by0 + r * bstep:.1f}" '
                    f'width="{bcell}" height="{bcell}" rx="1.4" fill="{fill}" '
                    f'class="name-wave" style="animation-delay:{delay:.2f}s" />'
                )
            else:
                banner_cells.append(
                    f'<rect x="{bx0 + c * bstep:.1f}" y="{by0 + r * bstep:.1f}" '
                    f'width="{bcell}" height="{bcell}" rx="1.4" fill="#241714" />'
                )

    # Legend cleanly right-aligned inside card margin
    right_edge = bx0 + total_cols * bstep
    lx = right_edge - 92
    ly = by0 + 7 * bstep + 14
    legend = [f'<text x="{lx - 28}" y="{ly + 7}" fill="{TEXT_MUTED}" font-family="monospace" font-size="10">Less</text>']
    for i, col in enumerate(GREEN_LEVELS):
        legend.append(f'<rect x="{lx + i * 11}" y="{ly}" width="8" height="8" rx="1.5" fill="{col}" />')
    legend.append(f'<text x="{lx + 58}" y="{ly + 7}" fill="{TEXT_MUTED}" font-family="monospace" font-size="10">More</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{esc(stats['name'])}, @{esc(USERNAME.lower())}">
  <defs>
    <clipPath id="portraitClip">
      <rect x="{ax0}" y="{ay0}" width="{mosaic_size:.1f}" height="{mosaic_size:.1f}" rx="8" />
    </clipPath>
    <linearGradient id="portraitSheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#fff5f0" stop-opacity="0" />
      <stop offset="45%" stop-color="#ffb3a8" stop-opacity="0.22" />
      <stop offset="50%" stop-color="#fff5f0" stop-opacity="0.34" />
      <stop offset="55%" stop-color="#ffb3a8" stop-opacity="0.22" />
      <stop offset="100%" stop-color="#fff5f0" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="scanLine" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffa499" stop-opacity="0" />
      <stop offset="50%" stop-color="#ffa499" stop-opacity="0.28" />
      <stop offset="100%" stop-color="#ffa499" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style>
    @keyframes nameWave {{ 0%, 100% {{ opacity: 0.72; }} 50% {{ opacity: 1; }} }}
    @keyframes pxBright {{ 0%, 100% {{ opacity: 0.62; }} 35%, 65% {{ opacity: 1; }} }}
    @keyframes pxMid {{ 0%, 100% {{ opacity: 0.72; }} 50% {{ opacity: 1; }} }}
    @keyframes frameGlow {{ 0%, 100% {{ stroke-opacity: 0.35; }} 50% {{ stroke-opacity: 0.9; }} }}
    .name-wave {{ animation: nameWave 2.8s ease-in-out infinite; }}
    .px-bright {{ animation: pxBright 4.2s ease-in-out infinite; }}
    .px-mid {{ animation: pxMid 4.2s ease-in-out infinite; }}
    .frame-glow {{ animation: frameGlow 3.8s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  <g clip-path="url(#portraitClip)">
    <g id="avatarMosaic">{"".join(mosaic)}</g>
    <!-- Diagonal warm holographic light sweep -->
    <g transform="rotate(24 {ax0 + mosaic_size/2:.1f} {ay0 + mosaic_size/2:.1f})">
      <rect x="{ax0 - 120}" y="{ay0 - 80}" width="96" height="{mosaic_size + 160:.1f}" fill="url(#portraitSheen)">
        <animateTransform attributeName="transform" type="translate"
          values="0,0; 460,0; 460,0" keyTimes="0; 0.55; 1"
          dur="4.8s" repeatCount="indefinite" />
      </rect>
    </g>
    <!-- Subtle vertical CRT warm scanline -->
    <rect x="{ax0}" y="{ay0 - 24}" width="{mosaic_size:.1f}" height="22" fill="url(#scanLine)">
      <animateTransform attributeName="transform" type="translate"
        values="0,0; 0,{mosaic_size + 48:.1f}" dur="5.5s" repeatCount="indefinite" />
    </rect>
  </g>
  <rect x="{ax0 - 2}" y="{ay0 - 2}" width="{mosaic_size + 4:.1f}" height="{mosaic_size + 4:.1f}" rx="8" fill="none" stroke="{GREEN_LEVELS[3]}" stroke-width="1.2" class="frame-glow" />
  <g id="pixelName">{"".join(banner_cells)}</g>
  <g id="legend">{"".join(legend)}</g>
  <text x="300" y="178" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif" font-size="23" font-weight="700">C++ Framework &amp; ML Developer</text>
  <g transform="translate(300, 198)">
    <path d="M7 0C3.7 0 1 2.7 1 6c0 4.5 6 10 6 10s6-5.5 6-10c0-3.3-2.7-6-6-6zm0 8.2c-1.2 0-2.2-1-2.2-2.2S5.8 3.8 7 3.8s2.2 1 2.2 2.2S8.2 8.2 7 8.2z" fill="none" stroke="{GREEN_LEVELS[3]}" stroke-width="1.4" />
    <text x="20" y="12" fill="{TEXT_SECONDARY}" font-family="'JetBrains Mono',monospace" font-size="14">{esc(stats['location'])}</text>
  </g>
</svg>
"""


def tech_icon_svg(name: str, x: float, y: float) -> str:
    """Crisp 18x18 pure-vector SVG icons (self-contained, GitHub-safe)."""
    icons = {
        "C++17": f'<polygon points="9,1 16,5 16,13 9,17 2,13 2,5" fill="none" stroke="#f34b7d" stroke-width="1.6" /><text x="9" y="12.2" text-anchor="middle" fill="#f34b7d" font-family="monospace" font-size="7.5" font-weight="700">C++</text>',
        "C": f'<polygon points="9,1 16,5 16,13 9,17 2,13 2,5" fill="none" stroke="#a8b9cc" stroke-width="1.6" /><text x="9" y="12.5" text-anchor="middle" fill="#a8b9cc" font-family="monospace" font-size="9.5" font-weight="700">C</text>',
        "CMake": '<polygon points="9,1.5 16.5,15.5 1.5,15.5" fill="none" stroke="#ffa499" stroke-width="1.5" stroke-linejoin="round" /><line x1="9" y1="1.5" x2="9" y2="11" stroke="#e37268" stroke-width="1.4" /><line x1="9" y1="11" x2="16.5" y2="15.5" stroke="#ff8a52" stroke-width="1.4" />',
        "Linux": '<rect x="2" y="2.5" width="14" height="13" rx="2.5" fill="none" stroke="#ffa499" stroke-width="1.4" /><path d="M5.5 7 L8.5 9.5 L5.5 12" fill="none" stroke="#ffa499" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /><line x1="10" y1="12" x2="13.2" y2="12" stroke="#fff5f0" stroke-width="1.4" stroke-linecap="round" />',
        "Python": '<rect x="3" y="2.5" width="8" height="6" rx="2" fill="#3776ab" /><rect x="7" y="9.5" width="8" height="6" rx="2" fill="#ffd43b" /><circle cx="5.5" cy="5" r="0.9" fill="#070f09" /><circle cx="12.5" cy="13" r="0.9" fill="#070f09" />',
        "TypeScript": '<rect x="2" y="2" width="14" height="14" rx="2.5" fill="#3178c6" /><text x="9" y="12.5" text-anchor="middle" fill="#ffffff" font-family="monospace" font-size="8.2" font-weight="700">TS</text>',
        "PyTorch": '<path d="M12.5 4.2 A5.8 5.8 0 1 1 6.2 4.8 L9 2" fill="none" stroke="#ee4c2c" stroke-width="1.8" stroke-linecap="round" /><circle cx="12.2" cy="4.2" r="1.4" fill="#ee4c2c" />',
        "FastAPI": '<circle cx="9" cy="9" r="7.2" fill="none" stroke="#009688" stroke-width="1.6" /><polygon points="9.8,4 5.5,9.8 8.8,9.8 8.2,14 12.5,8.2 9.2,8.2" fill="#009688" />',
        "React": '<circle cx="9" cy="9" r="1.7" fill="#61dafb" /><ellipse cx="9" cy="9" rx="7.2" ry="2.8" fill="none" stroke="#61dafb" stroke-width="1.1" /><ellipse cx="9" cy="9" rx="7.2" ry="2.8" fill="none" stroke="#61dafb" stroke-width="1.1" transform="rotate(60 9 9)" /><ellipse cx="9" cy="9" rx="7.2" ry="2.8" fill="none" stroke="#61dafb" stroke-width="1.1" transform="rotate(120 9 9)" />',
        "Node.js": '<polygon points="9,1.5 15.8,5.2 15.8,12.8 9,16.5 2.2,12.8 2.2,5.2" fill="none" stroke="#5fa04e" stroke-width="1.6" /><text x="9" y="12" text-anchor="middle" fill="#5fa04e" font-family="monospace" font-size="7.5" font-weight="700">JS</text>',
        "Express": '<rect x="2" y="3" width="14" height="12" rx="2.5" fill="none" stroke="#b8c7bc" stroke-width="1.3" /><text x="9" y="11.8" text-anchor="middle" fill="#f0f6fc" font-family="monospace" font-size="8" font-weight="700">ex</text>',
        "Flutter": '<polygon points="10.2,1.5 3.5,8.2 5.8,10.5 14.8,1.5" fill="#54c5f8" /><polygon points="10.2,8.8 6.8,12.2 10.2,15.8 14.8,15.8 11.4,12.2 14.8,8.8" fill="#01579b" />',
        "MongoDB": '<path d="M9 1.8 C12.5 5.5 13 10.5 9 15.8 C5 10.5 5.5 5.5 9 1.8 Z" fill="#47a248" /><line x1="9" y1="6" x2="9" y2="16.5" stroke="#070f09" stroke-width="1.1" />',
        "Redis": '<polygon points="9,2.5 16,6 9,9.5 2,6" fill="#dc382d" /><polyline points="2,9.2 9,12.7 16,9.2" fill="none" stroke="#dc382d" stroke-width="1.4" /><polyline points="2,12.2 9,15.7 16,12.2" fill="none" stroke="#ff6b6b" stroke-width="1.3" />',
        "SQLite": '<ellipse cx="9" cy="4.8" rx="6" ry="2.2" fill="none" stroke="#4ea8de" stroke-width="1.4" /><path d="M3 4.8 V13.2 A6 2.2 0 0 0 15 13.2 V4.8" fill="none" stroke="#4ea8de" stroke-width="1.4" /><path d="M3 9 A6 2.2 0 0 0 15 9" fill="none" stroke="#4ea8de" stroke-width="1.1" />',
        "Docker": '<rect x="4" y="6" width="3" height="2.6" rx="0.4" fill="#2496ed" /><rect x="7.6" y="6" width="3" height="2.6" rx="0.4" fill="#2496ed" /><rect x="11.2" y="6" width="3" height="2.6" rx="0.4" fill="#2496ed" /><rect x="7.6" y="2.8" width="3" height="2.6" rx="0.4" fill="#2496ed" /><path d="M2 10.2 H15.5 C15.2 13.6 12.6 15.5 8.5 15.5 C4.6 15.5 2.4 13.6 2 10.2 Z" fill="#2496ed" />',
        "Git": '<circle cx="5.2" cy="4.8" r="2" fill="none" stroke="#f05032" stroke-width="1.5" /><circle cx="5.2" cy="13.5" r="2" fill="none" stroke="#f05032" stroke-width="1.5" /><circle cx="13" cy="8.5" r="2" fill="none" stroke="#f05032" stroke-width="1.5" /><line x1="5.2" y1="6.8" x2="5.2" y2="11.5" stroke="#f05032" stroke-width="1.5" /><path d="M5.2 11.5 C5.2 8.8 8.5 8.5 11 8.5" fill="none" stroke="#f05032" stroke-width="1.5" />',
        "Vercel": '<polygon points="9,2.8 16,14.8 2,14.8" fill="#f0f6fc" />',
    }
    inner = icons.get(name, f'<circle cx="9" cy="9" r="5" fill="{GREEN_LEVELS[3]}" />')
    return f'<g transform="translate({x:.1f}, {y:.1f})">{inner}</g>'


def render_tech_stack_svg() -> str:
    w, h = 920, 238
    rows = [
        ("SYSTEMS", ["C++17", "C", "CMake", "Linux", "Python", "TypeScript"]),
        ("ML & WEB", ["PyTorch", "FastAPI", "React", "Node.js", "Express", "Flutter"]),
        ("DATA & OPS", ["MongoDB", "Redis", "SQLite", "Docker", "Git", "Vercel"]),
    ]

    tiles = []
    start_x = 128
    pill_w = 120
    pill_h = 42
    gap_x = 10
    row_ys = [64, 120, 176]

    for r_idx, (cat, items) in enumerate(rows):
        ry = row_ys[r_idx]
        # Category label on left with subtle animated green square
        tiles.append(
            f'<rect x="24" y="{ry + 16}" width="7" height="7" rx="1.5" fill="{GREEN_LEVELS[4 - r_idx]}" '
            f'class="cat-dot" style="animation-delay:{r_idx * 0.55:.2f}s" />'
            f'<text x="38" y="{ry + 24}" fill="{TEXT_MUTED}" font-family="\'JetBrains Mono\',monospace" '
            f'font-size="11" font-weight="600" letter-spacing="0.8">{esc(cat)}</text>'
        )
        for c_idx, name in enumerate(items):
            px = start_x + c_idx * (pill_w + gap_x)
            delay = (r_idx * 0.35) + (c_idx * 0.14)
            tiles.append(
                f'<g class="tech-tile" style="animation-delay:{delay:.2f}s">'
                f'<rect x="{px}" y="{ry}" width="{pill_w}" height="{pill_h}" rx="8" '
                f'fill="{BG_INNER}" stroke="{BORDER_SUBTLE}" stroke-width="1.2" />'
                f'{tech_icon_svg(name, px + 11, ry + 12)}'
                f'<text x="{px + 37}" y="{ry + 25.5}" fill="{TEXT_PRIMARY}" '
                f'font-family="\'JetBrains Mono\',monospace" font-size="11.8" font-weight="600">{esc(name)}</text>'
                f'</g>'
            )

    # Subtle scanning green squares top-right
    scan = []
    for i, lvl in enumerate([1, 2, 3, 4, 3, 2, 1]):
        scan.append(
            f'<rect x="{798 + i * 13}" y="24" width="8.5" height="8.5" rx="2" fill="{GREEN_LEVELS[lvl]}" '
            f'class="cat-dot" style="animation-delay:{i * 0.15:.2f}s" />'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Tech Stack">
  <style>
    @keyframes tileBreath {{ 0%, 100% {{ opacity: 0.86; }} 50% {{ opacity: 1; }} }}
    @keyframes dotPulse {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 1; }} }}
    .tech-tile {{ animation: tileBreath 3.6s ease-in-out infinite; }}
    .cat-dot {{ animation: dotPulse 2.4s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  {mini_grid_icon(24, 22)}
  <text x="46" y="34" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="16" font-weight="700">Tech Stack</text>
  {"".join(scan)}
  {"".join(tiles)}
</svg>
"""


def render_stats_svg(stats: dict, streaks: dict) -> str:
    w, h = 452, 286
    commits_val = max(streaks["total"] - stats["prs"] - stats["issues"], stats["commits"])
    items = [
        ("Commits", commits_val),
        ("PRs", stats["prs"]),
        ("Issues", stats["issues"]),
        ("Stars", stats["stars"]),
        ("Repos", stats["repos"]),
    ]

    max_log = max(math.log10(max(v, 1) + 1) for _, v in items) or 1.0
    max_rows = 10
    sq = 9.5
    gap = 2.5
    step = sq + gap
    base_y = 224
    col_centers = [62, 144, 226, 308, 390]

    bars = []
    # Dotted baseline
    for bx in range(30, w - 30, 8):
        bars.append(f'<rect x="{bx}" y="{base_y + 4}" width="4" height="4" rx="1" fill="#172c1c" />')

    for col_idx, ((label, val), cx) in enumerate(zip(items, col_centers)):
        ratio = math.log10(max(val, 1) + 1) / max_log
        rows = max(2, min(max_rows, round(ratio * max_rows)))
        x0 = cx - (3 * sq + 2 * gap) / 2.0
        for r in range(rows):
            ry = base_y - (r + 1) * step
            # Gradient from dark green at bottom to bright green at top
            lvl_idx = min(4, 1 + int(3.5 * r / max(rows - 1, 1)))
            fill = GREEN_LEVELS[lvl_idx]
            delay = col_idx * 0.28 + r * 0.12
            for c in range(3):
                bars.append(
                    f'<rect x="{x0 + c * step:.1f}" y="{ry:.1f}" width="{sq}" height="{sq}" rx="2" fill="{fill}" '
                    f'class="bar-cell" style="animation-delay:{delay:.2f}s" />'
                )
        top_y = base_y - rows * step - 10
        bars.append(
            f'<text x="{cx}" y="{top_y:.1f}" text-anchor="middle" fill="{TEXT_PRIMARY}" '
            f'font-family="\'JetBrains Mono\',monospace" font-size="14" font-weight="700">{val}</text>'
        )
        bars.append(
            f'<text x="{cx}" y="{base_y + 24}" text-anchor="middle" fill="{TEXT_MUTED}" '
            f'font-family="\'JetBrains Mono\',monospace" font-size="11.5">{label}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="GitHub Stats">
  <style>
    @keyframes barWave {{ 0%, 100% {{ opacity: 0.72; }} 45% {{ opacity: 1; }} }}
    .bar-cell {{ animation: barWave 3.2s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  {mini_grid_icon(22, 22)}
  <text x="44" y="34" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="16" font-weight="700">Stats</text>
  <text x="98" y="34" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12.5">last 12 months</text>
  {"".join(bars)}
  <text x="{w / 2}" y="272" text-anchor="middle" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="10.5">log scale</text>
</svg>
"""


def render_langs_svg(stats: dict) -> str:
    w, h = 452, 286
    langs = stats["languages"][:5]

    # Build 100-square 10x10 waffle array
    cells_color = []
    for idx, (_, pct) in enumerate(langs):
        col = LANG_SHADES[min(idx, len(LANG_SHADES) - 1)]
        cells_color.extend([col] * pct)
    while len(cells_color) < 100:
        cells_color.append(LANG_SHADES[-1])
    cells_color = cells_color[:100]

    sq = 13.5
    gap = 3.2
    step = sq + gap
    gx0, gy0 = 24, 64
    grid_rects = []
    for i, col in enumerate(cells_color):
        r = i // 10
        c = i % 10
        delay = (r + c) * 0.11
        grid_rects.append(
            f'<rect x="{gx0 + c * step:.1f}" y="{gy0 + r * step:.1f}" '
            f'width="{sq}" height="{sq}" rx="2.5" fill="{col}" '
            f'class="waffle-cell" style="animation-delay:{delay:.2f}s" />'
        )

    # Right-side legend
    legend_rows = []
    lx = 224
    ly0 = 84
    for idx, (lang, pct) in enumerate(langs):
        col = LANG_SHADES[min(idx, len(LANG_SHADES) - 1)]
        y = ly0 + idx * 32
        legend_rows.append(
            f'<rect x="{lx}" y="{y - 11}" width="12" height="12" rx="2.5" fill="{col}" />'
            f'<text x="{lx + 22}" y="{y}" fill="{TEXT_PRIMARY}" font-family="\'JetBrains Mono\',monospace" font-size="13">{esc(lang)}</text>'
            f'<text x="{w - 28}" y="{y}" text-anchor="end" fill="{TEXT_PRIMARY}" font-family="\'JetBrains Mono\',monospace" font-size="13" font-weight="700">{pct}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Most used languages">
  <style>
    @keyframes waffleShimmer {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
    .waffle-cell {{ animation: waffleShimmer 3.4s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  {mini_grid_icon(22, 22)}
  <text x="44" y="34" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="16" font-weight="700">Languages</text>
  <text x="142" y="34" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12.5">by repository</text>
  {"".join(grid_rects)}
  {"".join(legend_rows)}
  <text x="24" y="264" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="11">1 square = 1%</text>
</svg>
"""


def fmt_date(iso_str: str) -> str:
    if not iso_str:
        return "—"
    try:
        dt = datetime.strptime(iso_str, "%Y-%m-%d")
        return dt.strftime("%b %d, %Y")
    except Exception:
        return iso_str


def render_contributions_svg(contribs: list, streaks: dict) -> str:
    w, h = 920, 238
    # Take last 52*7 = 364 days (aligned to weeks)
    days = contribs[-364:]
    long_start, long_end = streaks["longest_range"]

    sq = 9.0
    gap = 2.6
    step = sq + gap
    gx0, gy0 = 58, 76

    cells = []
    months_seen = set()
    month_labels = []

    for idx, d in enumerate(days):
        col = idx // 7
        row = idx % 7
        lvl = min(4, max(0, int(d.get("level", 0))))
        x = gx0 + col * step
        y = gy0 + row * step
        is_streak = bool(long_start and long_end and long_start <= d["date"] <= long_end)
        stroke_attr = f' stroke="{TEXT_PRIMARY}" stroke-width="1.1"' if is_streak else ""
        anim_attr = ""
        if is_streak:
            anim_attr = f' class="streak-cell" style="animation-delay:{(row * 0.14):.2f}s"'
        elif lvl >= 2:
            anim_attr = f' class="heat-cell" style="animation-delay:{(col * 0.06):.2f}s"'
        cells.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2" fill="{GREEN_LEVELS[lvl]}"{stroke_attr}{anim_attr} />'
        )
        if row == 0:
            ym = d["date"][:7]
            if ym not in months_seen and col < 50:
                months_seen.add(ym)
                try:
                    m_lbl = datetime.strptime(d["date"], "%Y-%m-%d").strftime("%b")
                except Exception:
                    m_lbl = ""
                month_labels.append(
                    f'<text x="{x:.1f}" y="66" fill="{TEXT_MUTED}" font-family="\'JetBrains Mono\',monospace" font-size="10.5">{m_lbl}</text>'
                )

    # Legend below grid
    lx = gx0 + 52 * step - 110
    ly = 176
    legend = [f'<text x="{lx - 28}" y="{ly + 8}" fill="{TEXT_MUTED}" font-family="monospace" font-size="10">Less</text>']
    for i, col in enumerate(GREEN_LEVELS):
        legend.append(f'<rect x="{lx + i * 11}" y="{ly}" width="8.5" height="8.5" rx="1.6" fill="{col}" />')
    legend.append(f'<text x="{lx + 60}" y="{ly + 8}" fill="{TEXT_MUTED}" font-family="monospace" font-size="10">More</text>')

    # Right summary panel
    rx = 716
    first_date = fmt_date(days[0]["date"]) if days else "Last 12 months"
    curr_rng = (
        f"{fmt_date(streaks['current_range'][0])} - {fmt_date(streaks['current_range'][1])}"
        if streaks["current"] > 0
        else "Active recently"
    )
    long_rng = (
        f"{fmt_date(long_start)} - {fmt_date(long_end)}"
        if streaks["longest"] > 0
        else "—"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Contribution graph">
  <style>
    @keyframes heatPulse {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
    @keyframes streakGlow {{ 0%, 100% {{ opacity: 0.7; }} 50% {{ opacity: 1; }} }}
    .heat-cell {{ animation: heatPulse 4.2s ease-in-out infinite; }}
    .streak-cell {{ animation: streakGlow 2.0s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  {mini_grid_icon(24, 22)}
  <text x="46" y="34" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="16" font-weight="700">Contributions</text>
  <text x="168" y="34" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12.5">last 12 months</text>

  {"".join(month_labels)}
  <text x="26" y="{gy0 + 1 * step + 7.5:.1f}" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="10">Mon</text>
  <text x="26" y="{gy0 + 3 * step + 7.5:.1f}" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="10">Wed</text>
  <text x="26" y="{gy0 + 5 * step + 7.5:.1f}" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="10">Fri</text>

  {"".join(cells)}

  <!-- Longest streak marker & total -->
  <rect x="58" y="176" width="9" height="9" rx="2" fill="{GREEN_LEVELS[2]}" stroke="{TEXT_PRIMARY}" stroke-width="1.1" />
  <text x="74" y="184" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="10.5">longest streak</text>
  {"".join(legend)}
  <text x="58" y="212" fill="{TEXT_PRIMARY}" font-family="'JetBrains Mono',monospace" font-size="12.5" font-weight="600">{streaks['total']} contributions in the last year</text>

  <!-- Vertical dotted divider -->
  <line x1="692" y1="64" x2="692" y2="212" stroke="{BORDER}" stroke-width="1.5" stroke-dasharray="3 5" />

  <!-- Right Stats Column -->
  <text x="{rx}" y="76" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="11">Total contributions</text>
  <text x="{rx}" y="99" fill="{TEXT_PRIMARY}" font-family="'JetBrains Mono',monospace" font-size="22" font-weight="700">{streaks['total']}</text>
  <text x="{rx}" y="114" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="10">{esc(first_date)} - Present</text>

  <text x="{rx}" y="138" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="11">Current streak</text>
  <text x="{rx}" y="160" fill="{TEXT_PRIMARY}" font-family="'JetBrains Mono',monospace" font-size="20" font-weight="700">{streaks['current']} days</text>
  <text x="{rx}" y="174" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="9.5">{esc(curr_rng)}</text>

  <text x="{rx}" y="196" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="11">Longest streak</text>
  <text x="{rx}" y="217" fill="{GREEN_LEVELS[4]}" font-family="'JetBrains Mono',monospace" font-size="19" font-weight="700">{streaks['longest']} days</text>
</svg>
"""


def maple_leaf_path(scale: float = 1.0) -> str:
    """Crisp vector maple leaf centered around (0, 0)."""
    return (
        f'<path d="M 0,-7 L 1.6,-3.2 L 5.2,-4.6 L 3.8,-1.2 L 7,0.4 L 3.2,2.2 '
        f'L 4.1,4.6 L 0.8,3.2 L 0.5,6.5 L -0.5,6.5 L -0.8,3.2 L -4.1,4.6 '
        f'L -3.2,2.2 L -7,0.4 L -3.8,-1.2 L -5.2,-4.6 L -1.6,-3.2 Z" '
        f'transform="scale({scale:.2f})" />'
    )


def render_maple_grove_svg() -> str:
    w, h = 920, 178

    # Wide right-side maple grove stage: x=336..900 (564px wide!), y=12..166 (154px tall)
    sx, sy, sw, sh = 336, 12, 564, 154

    # Ground strip made of warm cocoa-terracotta pixel tiles
    ground = []
    for i in range(54):
        gx = sx + 12 + i * 10
        col = "#4f2d24" if i % 4 == 0 else ("#361e18" if i % 2 == 0 else "#241613")
        ground.append(f'<rect x="{gx}" y="152" width="8" height="6" rx="1.2" fill="{col}" />')

    # Fallen decorative leaves resting on the ground
    fallen = [
        (372, 150, "#ff8a52"), (428, 151, "#ffa499"), (492, 150, "#e37268"),
        (560, 151, "#ffc2b5"), (638, 150, "#ff8a52"), (714, 151, "#ffa499"),
        (792, 150, "#e37268"), (854, 151, "#ffc2b5"),
    ]
    fallen_svg = "".join(
        f'<rect x="{fx}" y="{fy}" width="5" height="3" rx="1" fill="{fc}" opacity="0.88" />'
        for fx, fy, fc in fallen
    )

    # 3 lush pixel-layered Warm Peach-Coral Maple Trees across the wide stage
    def maple_tree(tx: float, scale: float, tint_a: str, tint_b: str, tint_c: str) -> str:
        return f"""
    <g transform="translate({tx}, 152) scale({scale:.2f})">
      <!-- Trunk & Branches -->
      <rect x="-6" y="-58" width="12" height="58" rx="2" fill="#42261e" />
      <rect x="-3" y="-56" width="4" height="56" rx="1" fill="#633a2d" />
      <path d="M-4,-38 L-24,-58 L-19,-62 L-2,-44 Z" fill="#42261e" />
      <path d="M4,-42 L24,-60 L20,-64 L2,-48 Z" fill="#42261e" />
      <!-- Layered Warm Peach-Coral Maple Canopy -->
      <circle cx="-26" cy="-68" r="24" fill="{tint_c}" opacity="0.92" />
      <circle cx="26" cy="-70" r="23" fill="{tint_c}" opacity="0.92" />
      <circle cx="0" cy="-90" r="30" fill="{tint_b}" opacity="0.95" />
      <circle cx="-18" cy="-82" r="22" fill="{tint_b}" opacity="0.95" />
      <circle cx="18" cy="-80" r="22" fill="{tint_a}" opacity="0.92" />
      <circle cx="0" cy="-74" r="24" fill="{tint_a}" opacity="0.9" />
      <circle cx="-8" cy="-98" r="16" fill="#ffb3a8" opacity="0.88" />
      <circle cx="12" cy="-94" r="14" fill="#ff9e66" opacity="0.78" />
    </g>"""

    trees_svg = (
        maple_tree(432, 0.92, "#e37268", "#9c473d", "#592b24")
        + maple_tree(618, 1.06, "#ffa499", "#e37268", "#803931")
        + maple_tree(808, 0.95, "#ff9366", "#d96b60", "#6e3129")
    )

    # 5 labeled falling maple leaves (Portfolio, LinkedIn, Codeforces, LeetCode, NovaCPP Docs)
    leaf_links = [
        ("Portfolio", 392, "#ffa499", 7.4, -0.5),
        ("LinkedIn", 494, "#ff8a52", 8.2, -3.1),
        ("Codeforces", 596, "#ffc2b5", 7.8, -5.4),
        ("LeetCode", 706, "#e37268", 8.6, -1.8),
        ("NovaCPP Docs", 804, "#ffab73", 8.0, -4.2),
    ]
    falling_leaves_svg = []
    for label, lx, col, dur, begin in leaf_links:
        pill_w = max(68, len(label) * 6.4 + 24)
        falling_leaves_svg.append(f"""
    <g>
      <animateTransform attributeName="transform" type="translate"
        values="{lx},48; {lx + 14},78; {lx - 10},108; {lx + 8},140"
        dur="{dur}s" begin="{begin}s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0;1;1;0.95;0" keyTimes="0;0.14;0.78;0.9;1"
        dur="{dur}s" begin="{begin}s" repeatCount="indefinite" />
      <rect x="{-pill_w / 2:.1f}" y="-10" width="{pill_w:.0f}" height="20" rx="5"
        fill="#16100e" fill-opacity="0.92" stroke="{col}" stroke-width="1.1" />
      <g transform="translate({-pill_w / 2 + 11:.1f}, 0)" fill="{col}">
        {maple_leaf_path(0.78)}
      </g>
      <text x="{-pill_w / 2 + 20:.1f}" y="3.5" fill="{TEXT_PRIMARY}"
        font-family="'JetBrains Mono',monospace" font-size="9.6" font-weight="600">{esc(label)}</text>
    </g>""")

    # Extra tiny unlabelled drifting maple leaves for cozy peach-autumn motion
    tiny_leaves = [
        (366, "#ff8a52", 6.2, -1.0),
        (464, "#ffa499", 7.0, -4.0),
        (556, "#e37268", 6.6, -2.5),
        (666, "#ffc2b5", 7.3, -5.1),
        (760, "#ff8a52", 6.4, -0.8),
        (862, "#ffa499", 6.9, -3.4),
    ]
    for tx, col, dur, begin in tiny_leaves:
        falling_leaves_svg.append(f"""
    <g fill="{col}">
      <animateTransform attributeName="transform" type="translate"
        values="{tx},42; {tx - 10},76; {tx + 12},112; {tx - 4},146"
        dur="{dur}s" begin="{begin}s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0;0.9;0.85;0" keyTimes="0;0.15;0.82;1"
        dur="{dur}s" begin="{begin}s" repeatCount="indefinite" />
      {maple_leaf_path(0.65)}
    </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Portfolio and Links — Maple Grove">
  <defs>
    <clipPath id="groveClip">
      <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="10" />
    </clipPath>
    <linearGradient id="groveSky" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#211412" />
      <stop offset="65%" stop-color="#16100e" />
      <stop offset="100%" stop-color="#100b0a" />
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />

  <!-- Left Info Column -->
  {mini_grid_icon(24, 24)}
  <text x="46" y="36" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="16" font-weight="700">Portfolio &amp; Links</text>
  <text x="24" y="64" fill="{GREEN_LEVELS[4]}" font-family="'JetBrains Mono',monospace" font-size="12.5" font-weight="600">portfolio-autumn-psi.vercel.app ↗</text>

  <g transform="translate(24, 86)" font-family="'JetBrains Mono',monospace" font-size="11.2">
    <g transform="translate(6, 4)" fill="#ffa499">{maple_leaf_path(0.7)}</g>
    <text x="20" y="8" fill="{TEXT_SECONDARY}">Portfolio · LinkedIn</text>
    <g transform="translate(6, 26)" fill="#ff8a52">{maple_leaf_path(0.7)}</g>
    <text x="20" y="30" fill="{TEXT_SECONDARY}">Codeforces · LeetCode</text>
    <g transform="translate(6, 48)" fill="#ffc2b5">{maple_leaf_path(0.7)}</g>
    <text x="20" y="52" fill="{TEXT_SECONDARY}">NovaCPP Documentation</text>
  </g>

  <!-- Wide Autumn Maple Grove Box -->
  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="10" fill="url(#groveSky)" stroke="{BORDER_SUBTLE}" stroke-width="1.2" />
  <g clip-path="url(#groveClip)">
    {trees_svg}
    {"".join(ground)}
    {fallen_svg}
    {"".join(falling_leaves_svg)}
  </g>
</svg>
"""


def wrap_two_lines(text: str, max_chars: int = 44):
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        if len(cur) + len(word) + (1 if cur else 0) <= max_chars:
            cur = f"{cur} {word}".strip()
        else:
            lines.append(cur)
            cur = word
            if len(lines) == 2:
                break
    if cur and len(lines) < 2:
        lines.append(cur)
    if len(lines) == 2 and len(" ".join(words)) > sum(len(l) for l in lines) + 2:
        if len(lines[1]) > max_chars - 3:
            lines[1] = lines[1][: max_chars - 3].rstrip() + "..."
        else:
            lines[1] = lines[1].rstrip(".") + "..."
    return lines


def render_project_card_svg(proj: dict) -> str:
    w, h = 452, 174
    name = proj["name"]
    lang = proj["lang"]
    stars = proj["stars"]
    dot_col = LANG_DOT_COLORS.get(lang, GREEN_LEVELS[3])
    lines = wrap_two_lines(proj["desc"], 46)
    line1 = esc(lines[0]) if len(lines) > 0 else ""
    line2 = esc(lines[1]) if len(lines) > 1 else ""

    # 3x3 decorative green pixel icon top-right (animated matrix ripple)
    pix = []
    shades = [2, 3, 4, 3, 4, 3, 4, 3, 2]
    for i, s in enumerate(shades):
        px = 400 + (i % 3) * 10
        py = 24 + (i // 3) * 10
        delay = ((i % 3) + (i // 3)) * 0.22
        pix.append(
            f'<rect x="{px}" y="{py}" width="7.5" height="7.5" rx="1.5" fill="{GREEN_LEVELS[s]}" '
            f'class="card-pix" style="animation-delay:{delay:.2f}s" />'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{esc(name)}">
  <style>
    @keyframes pixRipple {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 1; }} }}
    .card-pix {{ animation: pixRipple 2.4s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  <!-- Repo bookmark icon -->
  <path d="M26 26 h12 v18 l-6-4 l-6 4 z" fill="none" stroke="{GREEN_LEVELS[3]}" stroke-width="1.8" stroke-linejoin="round" />
  <text x="50" y="38" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="18" font-weight="700">{esc(name)}</text>
  <text x="50" y="57" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="11.5">github.com/{esc(USERNAME.lower())}/{esc(name)}</text>
  {"".join(pix)}

  <text x="26" y="96" fill="{TEXT_SECONDARY}" font-family="'JetBrains Mono',monospace" font-size="12.5">{line1}</text>
  <text x="26" y="116" fill="{TEXT_SECONDARY}" font-family="'JetBrains Mono',monospace" font-size="12.5">{line2}</text>

  <rect x="26" y="140" width="10" height="10" rx="2" fill="{dot_col}" />
  <text x="44" y="149" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12">{esc(lang)}</text>
  <text x="{w - 26}" y="149" text-anchor="end" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12.5">★ {stars}</text>
</svg>
"""


def render_footer_svg() -> str:
    w, h = 920, 56
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="git push origin main">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    .cursor {{ animation: blink 1.1s step-end infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />
  <text x="26" y="33" font-family="'JetBrains Mono',monospace" font-size="13">
    <tspan fill="{GREEN_LEVELS[4]}">$ </tspan>
    <tspan fill="{TEXT_PRIMARY}">git push origin main</tspan>
    <tspan fill="{TEXT_MUTED}">  —  Everything up-to-date</tspan>
  </text>
  <rect x="406" y="22" width="7" height="12.5" rx="1" fill="{GREEN_LEVELS[4]}" class="cursor" />
  <text x="{w - 26}" y="33" text-anchor="end" fill="{GREEN_LEVELS[3]}" font-family="'JetBrains Mono',monospace" font-size="12">portfolio-autumn-psi.vercel.app  ·  GSoC 2027</text>
</svg>
"""


def write_svg(filename: str, content: str):
    path = os.path.join(OUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


# High-detail 28x28 8-level green grid mosaic of the NovaCPP logo (from nova-documentation.vercel.app/NovaCPP.png)
NOVACPP_LOGO_GRID = [
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000004400000000000000000",
    "0000000017740000000100000000",
    "0000000017774000003710000000",
    "0000000017777400017710000000",
    "0000025017777740037710520000",
    "0000271017767774027710171000",
    "0002710017731777227710017100",
    "0027100017740167427711112610",
    "0046000017740016527712231540",
    "0005500017731501327710005500",
    "0000560017732750027710055000",
    "0000055017731775027710550000",
    "0000001017740477537710100000",
    "0000000017730047777710000000",
    "0000000017400003777710000000",
    "0000000001000000277710000000",
    "0000000000000000015300000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
    "0000000000000000000000000000",
]


def render_novacpp_spotlight_svg(stars: int) -> str:
    w, h = 920, 224
    # 28x28 NovaCPP logo grid on the right (x=698..892, y=15..209)
    cell = 5.6
    gap = 1.3
    step = cell + gap
    lx0, ly0 = 696, 15
    logo_cells = []
    for r, row in enumerate(NOVACPP_LOGO_GRID):
        for c, ch in enumerate(row):
            lvl = int(ch)
            anim = ""
            if lvl >= 6:
                delay = ((r * 2 + c * 3) % 14) * 0.2
                anim = f' class="logo-glow" style="animation-delay:{delay:.2f}s"'
            logo_cells.append(
                f'<rect x="{lx0 + c * step:.1f}" y="{ly0 + r * step:.1f}" '
                f'width="{cell}" height="{cell}" rx="1.2" fill="{AVATAR_GREEN_8[lvl]}"{anim} />'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="NovaCPP — {stars} GitHub Stars, 5,500+ npm downloads">
  <style>
    @keyframes logoGlow {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
    .logo-glow {{ animation: logoGlow 2.8s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="{BG_CARD}" stroke="{BORDER}" stroke-width="1.5" />

  <!-- Top Eyebrow -->
  {mini_grid_icon(26, 24)}
  <text x="48" y="36" fill="{GREEN_LEVELS[4]}" font-family="'JetBrains Mono',monospace" font-size="12" font-weight="700" letter-spacing="1.2">FLAGSHIP PROJECT</text>
  <text x="196" y="36" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12">github.com/cfradar/NovaCPP</text>

  <!-- Title & C++17 Pill -->
  <text x="26" y="82" fill="{TEXT_PRIMARY}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif" font-size="32" font-weight="800">NovaCPP</text>
  <rect x="178" y="58" width="66" height="24" rx="6" fill="{BG_INNER}" stroke="{GREEN_LEVELS[3]}" stroke-width="1.2" />
  <text x="211" y="74" text-anchor="middle" fill="{GREEN_LEVELS[4]}" font-family="'JetBrains Mono',monospace" font-size="11.5" font-weight="700">C++17</text>

  <!-- Description -->
  <text x="26" y="114" fill="{TEXT_SECONDARY}" font-family="'JetBrains Mono',monospace" font-size="12.8">Reactive C++17 full-stack web &amp; agentic AI framework with declarative</text>
  <text x="26" y="135" fill="{TEXT_SECONDARY}" font-family="'JetBrains Mono',monospace" font-size="12.8">components, automatic session isolation, SSE HMR &amp; single-binary builds.</text>

  <!-- Live Stats Pills -->
  <g transform="translate(26, 158)">
    <!-- GitHub Stars -->
    <rect x="0" y="0" width="142" height="38" rx="8" fill="{BG_INNER}" stroke="{BORDER}" stroke-width="1.2" />
    <text x="16" y="23.5" fill="{GREEN_LEVELS[4]}" font-family="'JetBrains Mono',monospace" font-size="14" font-weight="700">★ {stars}</text>
    <text x="72" y="23.5" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12">Stars</text>

    <!-- npm Downloads -->
    <rect x="154" y="0" width="212" height="38" rx="8" fill="{BG_INNER}" stroke="#593326" stroke-width="1.2" />
    <text x="170" y="23.5" fill="#ff8a52" font-family="'JetBrains Mono',monospace" font-size="14" font-weight="700">5,500+</text>
    <text x="234" y="23.5" fill="{TEXT_MUTED}" font-family="'JetBrains Mono',monospace" font-size="12">npm downloads</text>

    <!-- Docs Pill -->
    <rect x="378" y="0" width="246" height="38" rx="8" fill="{BG_INNER}" stroke="{BORDER}" stroke-width="1.2" />
    <text x="501" y="23.5" text-anchor="middle" fill="{GREEN_LEVELS[3]}" font-family="'JetBrains Mono',monospace" font-size="11.5" font-weight="600">nova-documentation.vercel.app ↗</text>
  </g>

  <!-- Right: NovaCPP Logo in Commit-Grid Mosaic -->
  <g id="novacppLogoGrid">{"".join(logo_cells)}</g>
</svg>
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    stats = fetch_github_stats(USERNAME)
    contribs = fetch_contributions(USERNAME)
    streaks = compute_streaks(contribs)

    nova_stars = next((p["stars"] for p in stats["projects"] if p["name"] == "NovaCPP"), 11)

    write_svg("hero-header.svg", render_header_svg(stats))
    write_svg("warm-stack.svg", render_tech_stack_svg())
    write_svg("warm-contributions.svg", render_contributions_svg(contribs, streaks))
    write_svg("warm-maple.svg", render_maple_grove_svg())
    write_svg("warm-novacpp.svg", render_novacpp_spotlight_svg(nova_stars))

    print(
        f"Generated Commit-Grid SVGs in {OUT_DIR}/ — "
        f"contribs={streaks['total']}, streak={streaks['current']}/{streaks['longest']}, "
        f"nova_stars={nova_stars}"
    )


if __name__ == "__main__":
    main()
