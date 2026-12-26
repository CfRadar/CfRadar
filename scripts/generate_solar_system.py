#!/usr/bin/env python3
"""
Autumn Twilight Solar System SVG Generator for @CfRadar.
Matches the exact palette of https://portfolio-autumn-psi.vercel.app/
and dynamically pulls live languages, repos, and recent pushes from GitHub.

Zero external dependencies (Python 3 stdlib only).
"""

import base64
import json
import math
import os
import random
import urllib.error
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USERNAME", "CfRadar")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "assets/autumn-solar-system.svg")

# Exact Autumn Twilight Palette from portfolio-autumn-psi.vercel.app
PALETTE = {
    "ink": "#1D1020",
    "deep": "#140A17",
    "plum": "#2B1B2E",
    "surface": "#3A2330",
    "orange": "#D9622B",
    "amber": "#F2A541",
    "mustard": "#E0B83A",
    "crimson": "#A8321F",
    "moss": "#5E6B3A",
    "sage": "#9FB067",
    "sienna": "#8F4A1F",
    "cream": "#F6E7C8",
    "muted": "#8F778D",
    "bark": "#4A2F1F",
}

# Curated fallback data (used if GitHub API is unreachable or rate-limited)
FALLBACK_DATA = {
    "languages": [
        {"name": "C", "pct": 62, "repos": ["AlbertTree", "NovaPresentation"]},
        {"name": "C++", "pct": 12, "repos": ["NovaCPP", "ZeroDependency"]},
        {"name": "TypeScript", "pct": 10, "repos": ["InkBook", "WebOS-Starter"]},
        {"name": "Python", "pct": 8, "repos": ["TrafficLightRL", "GoogleGamesBot"]},
        {"name": "JavaScript", "pct": 5, "repos": ["SoulDuel", "CalmCorner"]},
        {"name": "Dart", "pct": 3, "repos": ["Smriti"]},
    ],
    "comets": [
        "NovaCPP",
        "backend-basic-login-Signup",
        "GoogleGamesBot",
        "InkBook",
    ],
    "public_repos": 38,
    "total_stars": 14,
    "followers": 10,
}

# Distinct planetary styling per language (harmonized with Autumn Twilight palette)
PLANET_STYLES = {
    "C": {
        "short": "C",
        "c1": "#FFF1D0",
        "c2": "#D9622B",
        "c3": "#6E2314",
        "radius": 20,
        "ring": False,
        "bands": True,
    },
    "C++": {
        "short": "C++",
        "c1": "#F6C8A8",
        "c2": "#A8321F",
        "c3": "#4A1118",
        "radius": 18,
        "ring": True,
        "ring_color": "#F2A541",
        "bands": False,
    },
    "TypeScript": {
        "short": "TS",
        "c1": "#D8E4F8",
        "c2": "#4C7BB0",
        "c3": "#1E2E4A",
        "radius": 17,
        "ring": False,
        "bands": True,
    },
    "Python": {
        "short": "Py",
        "c1": "#DCE8B4",
        "c2": "#5E6B3A",
        "c3": "#273118",
        "radius": 16,
        "ring": True,
        "ring_color": "#9FB067",
        "bands": False,
    },
    "JavaScript": {
        "short": "JS",
        "c1": "#FFF3C4",
        "c2": "#E0B83A",
        "c3": "#7A5414",
        "radius": 15,
        "ring": False,
        "bands": True,
    },
    "Dart": {
        "short": "Dart",
        "c1": "#F6E7C8",
        "c2": "#C47A4A",
        "c3": "#4A2428",
        "radius": 14,
        "ring": False,
        "bands": False,
    },
    "HTML": {
        "short": "HTML",
        "c1": "#F8D2B8",
        "c2": "#D9622B",
        "c3": "#5C2214",
        "radius": 14,
        "ring": False,
        "bands": False,
    },
    "Shell": {
        "short": "Sh",
        "c1": "#DCE8B4",
        "c2": "#9FB067",
        "c3": "#343E1F",
        "radius": 13,
        "ring": False,
        "bands": False,
    },
}

DEFAULT_PLANET_STYLE = {
    "short": "Code",
    "c1": "#F6E7C8",
    "c2": "#F2A541",
    "c3": "#5C2A1A",
    "radius": 14,
    "ring": False,
    "bands": False,
}


def gh_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "CfRadar-Autumn-Solar-System",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_avatar_data_uri(username: str) -> str:
    url = f"https://avatars.githubusercontent.com/{username}?s=160"
    req = urllib.request.Request(url, headers={"User-Agent": "CfRadar-Autumn-Solar-System"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            content_type = resp.headers.get("Content-Type", "image/png").split(";")[0]
            raw = resp.read()
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{content_type};base64,{b64}"
    except Exception:
        return ""


def fetch_github_data(username: str) -> dict:
    try:
        user = gh_get(f"https://api.github.com/users/{username}")
        repos = gh_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
        events = gh_get(f"https://api.github.com/users/{username}/events/public?per_page=40")

        # Filter to original (non-fork) repos for authentic language & moon metrics
        own_repos = [r for r in repos if not r.get("fork") and r.get("name") != username]
        total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)

        # Aggregate actual language byte counts across top original repos
        lang_weights = {}
        lang_repos = {}
        ranked_repos = sorted(
            own_repos,
            key=lambda r: (r.get("stargazers_count", 0) * 50 + r.get("forks_count", 0) * 20, r.get("pushed_at", "")),
            reverse=True,
        )
        ignored_langs = {"Batchfile", "CSS", "SCSS", "Makefile", "CMake", "Dockerfile", "HTML"}

        for r in ranked_repos[:20]:
            score = r.get("stargazers_count", 0) * 100 + r.get("forks_count", 0) * 30 + min(r.get("size", 10), 5000)
            lang_url = r.get("languages_url")
            repo_langs = {}
            if lang_url:
                try:
                    repo_langs = gh_get(lang_url)
                except Exception:
                    repo_langs = {}
            if not repo_langs and r.get("language"):
                repo_langs = {r["language"]: max(r.get("size", 10) * 100, 1000)}

            for lang, byte_count in repo_langs.items():
                if lang in ignored_langs or byte_count <= 0:
                    continue
                lang_weights[lang] = lang_weights.get(lang, 0) + byte_count
                # Attach repo as a moon of its dominant languages
                if byte_count >= 0.25 * max(sum(repo_langs.values()), 1):
                    lang_repos.setdefault(lang, []).append((score + byte_count / 1000.0, r["name"]))

        # Pick top 6 languages
        sorted_langs = sorted(lang_weights.items(), key=lambda x: x[1], reverse=True)[:6]
        total_w = sum(w for _, w in sorted_langs) or 1
        languages = []
        for lang, w in sorted_langs:
            pct = max(1, round(100 * w / total_w))
            seen = set()
            top_r = []
            for _, name in sorted(lang_repos.get(lang, []), reverse=True):
                if name not in seen:
                    seen.add(name)
                    top_r.append(name)
                if len(top_r) >= 2:
                    break
            languages.append({"name": lang, "pct": pct, "repos": top_r})

        # Normalize percentages to 100%
        if languages:
            diff = 100 - sum(l["pct"] for l in languages)
            languages[0]["pct"] = max(1, languages[0]["pct"] + diff)

        # Extract recent pushed repos for comets
        comets = []
        for ev in events:
            if ev.get("type") in ("PushEvent", "CreateEvent", "PullRequestEvent"):
                repo_full = ev.get("repo", {}).get("name", "")
                repo_short = repo_full.split("/")[-1] if "/" in repo_full else repo_full
                if repo_short and repo_short != username and repo_short not in comets:
                    comets.append(repo_short)
            if len(comets) >= 4:
                break

        if len(comets) < 4:
            for r in sorted(own_repos, key=lambda x: x.get("pushed_at", ""), reverse=True):
                name = r.get("name", "")
                if name and name not in comets:
                    comets.append(name)
                if len(comets) >= 4:
                    break

        return {
            "languages": languages if len(languages) >= 4 else FALLBACK_DATA["languages"],
            "comets": comets[:4],
            "public_repos": user.get("public_repos", FALLBACK_DATA["public_repos"]),
            "total_stars": max(total_stars, FALLBACK_DATA["total_stars"]),
            "followers": user.get("followers", FALLBACK_DATA["followers"]),
        }
    except Exception:
        return FALLBACK_DATA


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def truncate(name: str, max_len: int = 18) -> str:
    return name if len(name) <= max_len else name[: max_len - 1] + "…"


def ellipse_path(cx: float, cy: float, rx: float, ry: float) -> str:
    return (
        f"M {cx + rx:.1f},{cy:.1f} "
        f"A {rx:.1f},{ry:.1f} 0 1,0 {cx - rx:.1f},{cy:.1f} "
        f"A {rx:.1f},{ry:.1f} 0 1,0 {cx + rx:.1f},{cy:.1f}"
    )


def generate_stars_and_embers(width: int, height: int) -> str:
    rng = random.Random(20261226)
    parts = []

    # 110 background stars (3 sizes + twinkle classes)
    star_colors = [PALETTE["cream"], PALETTE["amber"], "#FFE4B5", PALETTE["sage"], PALETTE["muted"]]
    for i in range(115):
        x = rng.uniform(18, width - 18)
        y = rng.uniform(18, height - 18)
        # Keep clear of the immediate sun core
        if math.hypot(x - 600, y - 340) < 92:
            continue
        r = rng.choices([0.75, 1.15, 1.7], weights=[60, 30, 10])[0]
        color = rng.choice(star_colors)
        twinkle_cls = f"twinkle-{(i % 4) + 1}"
        base_op = rng.uniform(0.35, 0.92)
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" '
            f'opacity="{base_op:.2f}" class="{twinkle_cls}" />'
        )

    # 12 four-point celestial sparkles
    sparkle_coords = [
        (110, 130), (245, 92), (960, 108), (1095, 155),
        (145, 520), (295, 575), (915, 560), (1080, 495),
        (430, 88), (785, 84), (72, 330), (1135, 310),
    ]
    for idx, (sx, sy) in enumerate(sparkle_coords):
        s = 4.5 if idx % 2 == 0 else 3.2
        col = PALETTE["amber"] if idx % 3 != 0 else PALETTE["cream"]
        cls = f"twinkle-{(idx % 4) + 1}"
        parts.append(
            f'<path d="M {sx},{sy - s} Q {sx},{sy} {sx + s},{sy} '
            f'Q {sx},{sy} {sx},{sy + s} Q {sx},{sy} {sx - s},{sy} '
            f'Q {sx},{sy} {sx},{sy - s} Z" fill="{col}" opacity="0.85" class="{cls}" />'
        )

    # Subtle drifting autumn leaf / ember motes near outer corners
    ember_specs = [
        (85, 190, 2.2, PALETTE["orange"], 14),
        (170, 445, 2.0, PALETTE["amber"], 17),
        (1040, 210, 2.3, PALETTE["crimson"], 16),
        (1115, 420, 2.0, PALETTE["mustard"], 19),
        (330, 590, 1.9, PALETTE["orange"], 15),
        (865, 590, 2.1, PALETTE["amber"], 18),
    ]
    for ex, ey, er, ecol, dur in ember_specs:
        parts.append(
            f'<g opacity="0.72">'
            f'<ellipse cx="{ex}" cy="{ey}" rx="{er * 1.5:.1f}" ry="{er * 0.8:.1f}" '
            f'fill="{ecol}" transform="rotate(-28 {ex} {ey})">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="0,0; 10,-14; -6,-26; 0,0" dur="{dur}s" repeatCount="indefinite" />'
            f'<animate attributeName="opacity" values="0.3;0.85;0.4;0.3" dur="{dur}s" repeatCount="indefinite" />'
            f'</ellipse></g>'
        )

    return "\n    ".join(parts)


def generate_asteroid_belt(cx: float, cy: float, rx: float, ry: float) -> str:
    rng = random.Random(777)
    parts = []
    colors = [PALETTE["sienna"], PALETTE["amber"], PALETTE["muted"], PALETTE["crimson"], PALETTE["sage"]]
    for i in range(64):
        angle = (2 * math.pi * i / 64.0) + rng.uniform(-0.04, 0.04)
        jitter = rng.uniform(-9, 9)
        ax = cx + (rx + jitter) * math.cos(angle)
        ay = cy + (ry + jitter * 0.44) * math.sin(angle)
        ar = rng.uniform(0.8, 1.9)
        col = rng.choice(colors)
        op = rng.uniform(0.30, 0.72)
        parts.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{ar:.2f}" fill="{col}" opacity="{op:.2f}" />')
    return "\n    ".join(parts)


def generate_comets(comets: list) -> str:
    # 4 graceful diagonal comet trajectories across the upper & outer starfield
    trajectories = [
        # (start_x, start_y, end_x, end_y, dur, begin)
        (130, 78, 525, 198, 14, -2),
        (1070, 96, 685, 210, 17, -7),
        (95, 455, 395, 588, 19, -11),
        (1105, 435, 795, 582, 16, -4),
    ]
    parts = []
    for idx, repo_name in enumerate(comets[:4]):
        sx, sy, ex, ey, dur, begin = trajectories[idx]
        dx = ex - sx
        dy = ey - sy
        angle_deg = math.degrees(math.atan2(dy, dx))
        label = esc(truncate(repo_name, 22))
        pill_w = max(84, len(label) * 6.8 + 20)
        # Position label slightly above comet head, upright
        parts.append(f"""
    <g>
      <animateMotion path="M {sx},{sy} L {ex},{ey}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0;0.95;0.95;0" keyTimes="0;0.12;0.82;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite" />
      <!-- Glowing comet tail rotated along trajectory -->
      <g transform="rotate({angle_deg:.1f})">
        <line x1="-115" y1="0" x2="0" y2="0" stroke="url(#cometTailGrad)" stroke-width="2.4" stroke-linecap="round" />
        <line x1="-60" y1="0" x2="0" y2="0" stroke="#F6E7C8" stroke-width="1.1" stroke-opacity="0.85" stroke-linecap="round" />
      </g>
      <!-- Comet glowing head -->
      <circle cx="0" cy="0" r="6.5" fill="#F2A541" opacity="0.35" />
      <circle cx="0" cy="0" r="3.2" fill="#FFF8E7" />
      <!-- Crisp push label pill -->
      <g transform="translate(10, -18)">
        <rect x="0" y="0" width="{pill_w:.0f}" height="18" rx="4" fill="#1D1020" fill-opacity="0.86" stroke="#D9622B" stroke-width="0.9" />
        <text x="8" y="12.2" fill="#F6E7C8" font-family="'JetBrains Mono','Fira Code',monospace" font-size="9.8" font-weight="600">☄ {label}</text>
      </g>
    </g>""")
    return "\n".join(parts)


def generate_planets(languages: list, cx: float, cy: float) -> tuple:
    # 6 finely tuned elliptical orbits
    orbit_specs = [
        # (rx, ry, dur, start_offset_frac)
        (132, 57, 28, 0.72),
        (206, 89, 38, 0.23),
        (304, 131, 50, 0.04),
        (382, 164, 64, 0.61),
        (456, 196, 78, 0.42),
        (524, 225, 94, 0.87),
    ]

    defs_parts = []
    orbits_parts = []
    planets_parts = []

    for idx, lang in enumerate(languages[:6]):
        rx, ry, dur, offset_frac = orbit_specs[idx]
        name = lang["name"]
        pct = lang["pct"]
        repos = lang.get("repos", [])
        style = PLANET_STYLES.get(name, DEFAULT_PLANET_STYLE)
        r = style["radius"]
        grad_id = f"planetGrad{idx}"
        orbit_path = ellipse_path(cx, cy, rx, ry)
        begin_s = -(dur * offset_frac)

        # 3D sphere radial gradient
        defs_parts.append(f"""
    <radialGradient id="{grad_id}" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="{style['c1']}" />
      <stop offset="52%" stop-color="{style['c2']}" />
      <stop offset="100%" stop-color="{style['c3']}" />
    </radialGradient>""")

        # Dashed orbital ring with subtle warm highlight
        stroke_col = PALETTE["amber"] if idx < 2 else (PALETTE["sienna"] if idx < 4 else PALETTE["bark"])
        stroke_op = 0.42 if idx < 2 else (0.48 if idx < 4 else 0.55)
        orbits_parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" '
            f'stroke="{stroke_col}" stroke-width="1.15" stroke-dasharray="4 6" opacity="{stroke_op}" />'
        )

        # Optional atmospheric bands
        bands_svg = ""
        if style.get("bands"):
            bands_svg = (
                f'<ellipse cx="0" cy="{-r*0.22:.1f}" rx="{r*0.86:.1f}" ry="{r*0.18:.1f}" '
                f'fill="{style["c1"]}" opacity="0.22" />'
                f'<ellipse cx="0" cy="{r*0.28:.1f}" rx="{r*0.82:.1f}" ry="{r*0.16:.1f}" '
                f'fill="{style["c3"]}" opacity="0.28" />'
            )

        # Optional Saturn-style tilted ring
        ring_back = ""
        ring_front = ""
        if style.get("ring"):
            rc = style.get("ring_color", PALETTE["amber"])
            ring_back = (
                f'<ellipse cx="0" cy="0" rx="{r*1.75:.1f}" ry="{r*0.48:.1f}" '
                f'fill="none" stroke="{rc}" stroke-width="2.2" opacity="0.65" '
                f'transform="rotate(-18)" />'
            )
            ring_front = (
                f'<path d="M {-r*1.75:.1f},0 A {r*1.75:.1f},{r*0.48:.1f} 0 0,0 {r*1.75:.1f},0" '
                f'fill="none" stroke="{rc}" stroke-width="2.4" opacity="0.9" '
                f'transform="rotate(-18)" />'
            )

        # Orbiting repo moons (up to 2 per planet)
        moons_svg = ""
        for m_idx, repo_name in enumerate(repos[:2]):
            m_rx = r + 17 + (m_idx * 11)
            m_ry = (r + 17 + (m_idx * 11)) * 0.48
            m_dur = 7 + m_idx * 4.5 + idx * 0.8
            m_begin = -(m_dur * (0.18 + m_idx * 0.52))
            m_path = ellipse_path(0, 0, m_rx, m_ry)
            m_label = esc(truncate(repo_name, 16))
            moons_svg += f"""
        <ellipse cx="0" cy="0" rx="{m_rx:.1f}" ry="{m_ry:.1f}" fill="none" stroke="{PALETTE['cream']}" stroke-width="0.6" stroke-dasharray="2 3" opacity="0.26" />
        <g>
          <animateMotion path="{m_path}" dur="{m_dur:.1f}s" begin="{m_begin:.1f}s" repeatCount="indefinite" />
          <circle cx="0" cy="0" r="3.4" fill="{PALETTE['cream']}" stroke="{PALETTE['orange']}" stroke-width="1" />
          <text x="6" y="3" fill="{PALETTE['cream']}" fill-opacity="0.92" font-family="'JetBrains Mono','Fira Code',monospace" font-size="8.8" stroke="#1D1020" stroke-width="2.4" paint-order="stroke">{m_label}</text>
        </g>"""

        short_code = esc(style["short"])
        short_font = 10.5 if len(short_code) <= 2 else 8.8
        label_text = f"{esc(name)} · {pct}%"
        label_w = max(72, len(label_text) * 6.4 + 14)

        planets_parts.append(f"""
    <!-- Orbit {idx + 1}: {esc(name)} ({pct}%) -->
    <g>
      <animateMotion path="{orbit_path}" dur="{dur}s" begin="{begin_s:.2f}s" repeatCount="indefinite" />
      {moons_svg}
      {ring_back}
      <!-- Subtle planetary aura -->
      <circle cx="0" cy="0" r="{r + 5}" fill="{style['c2']}" opacity="0.22" />
      <!-- Planet body -->
      <circle cx="0" cy="0" r="{r}" fill="url(#{grad_id})" stroke="{PALETTE['cream']}" stroke-opacity="0.45" stroke-width="1" />
      {bands_svg}
      {ring_front}
      <!-- Language glyph -->
      <text x="0" y="{short_font * 0.36:.1f}" text-anchor="middle" fill="#FFFDF7" font-family="'JetBrains Mono','Fira Code',monospace" font-size="{short_font}" font-weight="700" stroke="#1D1020" stroke-width="1.6" paint-order="stroke">{short_code}</text>
      <!-- Planet HUD tag -->
      <g transform="translate({-label_w/2:.1f}, {r + 9})">
        <rect x="0" y="0" width="{label_w:.0f}" height="17" rx="4" fill="#1D1020" fill-opacity="0.88" stroke="{PALETTE['bark']}" stroke-width="1" />
        <text x="{label_w/2:.1f}" y="11.6" text-anchor="middle" fill="{PALETTE['cream']}" font-family="'JetBrains Mono','Fira Code',monospace" font-size="9.5" font-weight="600">{label_text}</text>
      </g>
    </g>""")

    return "\n".join(defs_parts), "\n    ".join(orbits_parts), "\n".join(planets_parts)


def build_svg(data: dict, avatar_uri: str) -> str:
    width, height = 1200, 660
    cx, cy = 600, 340

    stars_svg = generate_stars_and_embers(width, height)
    belt_svg = generate_asteroid_belt(cx, cy, 256, 110)
    planet_defs, orbits_svg, planets_svg = generate_planets(data["languages"], cx, cy)
    comets_svg = generate_comets(data["comets"])

    updated_str = datetime.now(timezone.utc).strftime("%b %d, %Y")

    # Central avatar or crisp vector fallback emblem
    if avatar_uri:
        core_visual = f"""
      <clipPath id="sunAvatarClip">
        <circle cx="{cx}" cy="{cy}" r="36" />
      </clipPath>
      <image href="{avatar_uri}" x="{cx - 36}" y="{cy - 36}" width="72" height="72" clip-path="url(#sunAvatarClip)" preserveAspectRatio="xMidYMid slice" />
      <circle cx="{cx}" cy="{cy}" r="36.5" fill="none" stroke="{PALETTE['amber']}" stroke-width="2.8" />
      <circle cx="{cx}" cy="{cy}" r="40.5" fill="none" stroke="{PALETTE['cream']}" stroke-opacity="0.55" stroke-width="1" stroke-dasharray="3 4" />"""
    else:
        core_visual = f"""
      <circle cx="{cx}" cy="{cy}" r="36" fill="{PALETTE['plum']}" stroke="{PALETTE['amber']}" stroke-width="2.8" />
      <text x="{cx}" y="{cy + 5}" text-anchor="middle" fill="{PALETTE['cream']}" font-family="'JetBrains Mono',monospace" font-size="14" font-weight="700">CfRadar</text>"""

    # Astrolabe ticks around the central sun
    sun_rays = []
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        r1 = 44 if deg % 30 == 0 else 46
        r2 = 55 if deg % 30 == 0 else 50
        x1, y1 = cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)
        x2, y2 = cx + r2 * math.cos(rad), cy + r2 * math.sin(rad)
        sw = 1.6 if deg % 30 == 0 else 0.9
        sun_rays.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{PALETTE["amber"]}" stroke-width="{sw}" stroke-linecap="round" opacity="0.72" />'
        )
    sun_rays_svg = "\n      ".join(sun_rays)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Autumn Twilight Solar System — @{esc(USERNAME)}">
  <title>Autumn Observatory — @{esc(USERNAME)} GitHub Solar System</title>
  <defs>
    <!-- Deep Twilight Autumn Sky Backdrop -->
    <radialGradient id="skyBg" cx="50%" cy="52%" r="72%">
      <stop offset="0%" stop-color="#351E34" />
      <stop offset="42%" stop-color="#221226" />
      <stop offset="78%" stop-color="#190D1D" />
      <stop offset="100%" stop-color="#110814" />
    </radialGradient>

    <!-- Warm Autumn Nebula Clouds -->
    <radialGradient id="nebulaLeft" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#A8321F" stop-opacity="0.22" />
      <stop offset="55%" stop-color="#3A2330" stop-opacity="0.10" />
      <stop offset="100%" stop-color="#1D1020" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="nebulaRight" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D9622B" stop-opacity="0.18" />
      <stop offset="55%" stop-color="#4A2F1F" stop-opacity="0.09" />
      <stop offset="100%" stop-color="#1D1020" stop-opacity="0" />
    </radialGradient>

    <!-- Central Autumn Sun Corona -->
    <radialGradient id="sunCoronaOuter" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#F2A541" stop-opacity="0.58" />
      <stop offset="38%" stop-color="#D9622B" stop-opacity="0.28" />
      <stop offset="70%" stop-color="#A8321F" stop-opacity="0.10" />
      <stop offset="100%" stop-color="#1D1020" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="sunCoronaInner" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFF5D6" stop-opacity="0.85" />
      <stop offset="65%" stop-color="#F2A541" stop-opacity="0.45" />
      <stop offset="100%" stop-color="#D9622B" stop-opacity="0" />
    </radialGradient>

    <!-- Shooting Comet Tail Gradient -->
    <linearGradient id="cometTailGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#D9622B" stop-opacity="0" />
      <stop offset="55%" stop-color="#F2A541" stop-opacity="0.55" />
      <stop offset="100%" stop-color="#FFF5D6" stop-opacity="0.95" />
    </linearGradient>

    <!-- Outer Frame Accent Gradient -->
    <linearGradient id="frameAccent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F2A541" stop-opacity="0.65" />
      <stop offset="50%" stop-color="#A8321F" stop-opacity="0.45" />
      <stop offset="100%" stop-color="#D9622B" stop-opacity="0.65" />
    </linearGradient>

    <filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
{planet_defs}
  </defs>

  <style>
    @keyframes twinkleSlow {{
      0%, 100% {{ opacity: 0.28; }}
      50% {{ opacity: 0.95; }}
    }}
    @keyframes sunPulse {{
      0%, 100% {{ opacity: 0.82; }}
      50% {{ opacity: 1; }}
    }}
    .twinkle-1 {{ animation: twinkleSlow 3.6s ease-in-out infinite; }}
    .twinkle-2 {{ animation: twinkleSlow 4.8s ease-in-out 1.1s infinite; }}
    .twinkle-3 {{ animation: twinkleSlow 5.9s ease-in-out 2.2s infinite; }}
    .twinkle-4 {{ animation: twinkleSlow 7.1s ease-in-out 0.6s infinite; }}
    .sun-pulse {{ animation: sunPulse 4.5s ease-in-out infinite; }}
  </style>

  <!-- Main Rounded Twilight Card -->
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="18" fill="url(#skyBg)" stroke="url(#frameAccent)" stroke-width="1.6" />
  <rect x="10" y="10" width="{width - 20}" height="{height - 20}" rx="13" fill="none" stroke="{PALETTE['bark']}" stroke-width="1" opacity="0.75" />

  <!-- Nebula Atmosphere Clouds -->
  <ellipse cx="260" cy="240" rx="280" ry="180" fill="url(#nebulaLeft)" />
  <ellipse cx="940" cy="430" rx="310" ry="190" fill="url(#nebulaRight)" />

  <!-- Subtle Observatory Astrolabe Crosshairs -->
  <g stroke="{PALETTE['bark']}" stroke-width="0.8" opacity="0.35">
    <line x1="600" y1="62" x2="600" y2="600" stroke-dasharray="3 8" />
    <line x1="48" y1="340" x2="1152" y2="340" stroke-dasharray="3 8" />
  </g>

  <!-- Corner HUD Brackets -->
  <g stroke="{PALETTE['amber']}" stroke-width="1.6" fill="none" opacity="0.7">
    <path d="M 22,42 L 22,22 L 42,22" />
    <path d="M 1158,22 L 1178,22 L 1178,42" />
    <path d="M 22,618 L 22,638 L 42,638" />
    <path d="M 1158,638 L 1178,638 L 1178,618" />
  </g>

  <!-- Starfield & Drifting Autumn Embers -->
  <g id="starfield">
    {stars_svg}
  </g>

  <!-- Orbital Rings -->
  <g id="orbits">
    {orbits_svg}
  </g>

  <!-- Asteroid / Autumn Ember Belt between Inner & Outer Orbits -->
  <g id="asteroidBelt">
    {belt_svg}
  </g>

  <!-- Central Autumn Sun (@CfRadar Core) -->
  <g id="centralSun">
    <circle cx="{cx}" cy="{cy}" r="118" fill="url(#sunCoronaOuter)" class="sun-pulse" />
    <circle cx="{cx}" cy="{cy}" r="66" fill="url(#sunCoronaInner)" filter="url(#softGlow)" />
    <!-- Rotating Solar Astrolabe Rays -->
    <g>
      <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="90s" repeatCount="indefinite" />
      {sun_rays_svg}
    </g>
    {core_visual}
  </g>

  <!-- Orbiting Language Planets & Repo Moons -->
  <g id="planets">
    {planets_svg}
  </g>

  <!-- Shooting Comets (Recent Pushes) -->
  <g id="comets">
    {comets_svg}
  </g>

  <!-- Top-Left Observatory Header -->
  <g transform="translate(32, 34)">
    <text x="0" y="14" fill="{PALETTE['amber']}" font-family="'JetBrains Mono','Fira Code',monospace" font-size="14" font-weight="700" letter-spacing="2.2">AUTUMN OBSERVATORY · @{esc(USERNAME.upper())}</text>
    <text x="0" y="32" fill="{PALETTE['cream']}" fill-opacity="0.78" font-family="'JetBrains Mono','Fira Code',monospace" font-size="10.5" letter-spacing="0.8">ANURAG YADAV · SYSTEMS &amp; FULL-STACK · GSOC 2027</text>
  </g>

  <!-- Top-Right Live Telemetry Pills -->
  <g transform="translate(768, 28)">
    <rect x="0" y="0" width="128" height="26" rx="6" fill="#2B1B2E" fill-opacity="0.9" stroke="{PALETTE['bark']}" stroke-width="1" />
    <text x="64" y="16.5" text-anchor="middle" fill="{PALETTE['amber']}" font-family="'JetBrains Mono','Fira Code',monospace" font-size="10.5" font-weight="600">{data['public_repos']} PUBLIC REPOS</text>

    <rect x="138" y="0" width="112" height="26" rx="6" fill="#2B1B2E" fill-opacity="0.9" stroke="{PALETTE['bark']}" stroke-width="1" />
    <text x="194" y="16.5" text-anchor="middle" fill="{PALETTE['mustard']}" font-family="'JetBrains Mono','Fira Code',monospace" font-size="10.5" font-weight="600">★ {data['total_stars']} STARS</text>

    <rect x="260" y="0" width="138" height="26" rx="6" fill="#2B1B2E" fill-opacity="0.9" stroke="{PALETTE['orange']}" stroke-width="1" />
    <text x="329" y="16.5" text-anchor="middle" fill="{PALETTE['cream']}" font-family="'JetBrains Mono','Fira Code',monospace" font-size="10.5" font-weight="600">SYNC · {updated_str.upper()}</text>
  </g>

  <!-- Bottom-Left Portfolio Signature -->
  <g transform="translate(32, 628)">
    <text x="0" y="0" fill="{PALETTE['sage']}" font-family="'JetBrains Mono','Fira Code',monospace" font-size="10.5" letter-spacing="0.6">portfolio-autumn-psi.vercel.app  ·  IET-DAVV, Indore</text>
  </g>

  <!-- Bottom-Right Legend -->
  <g transform="translate(1168, 628)">
    <text x="0" y="0" text-anchor="end" fill="{PALETTE['cream']}" fill-opacity="0.82" font-family="'JetBrains Mono','Fira Code',monospace" font-size="10.5">☀ core = @{esc(USERNAME)}  ·  🪐 planets = languages  ·  ☾ moons = repos  ·  ☄ comets = recent pushes</text>
  </g>
</svg>
"""


def main():
    data = fetch_github_data(USERNAME)
    avatar_uri = fetch_avatar_data_uri(USERNAME)
    svg = build_svg(data, avatar_uri)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(
        f"Generated {OUTPUT_PATH} ({len(svg)} bytes) — "
        f"langs={[l['name'] for l in data['languages']]}, comets={data['comets']}"
    )


if __name__ == "__main__":
    main()
