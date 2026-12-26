#!/usr/bin/env python3
"""scripts/build_assets.py — Midnight Glass SVG generator (standard library only).

Generates every file in assets/ and refreshes the PROJECTS block of README.md
from data/projects.json. Deterministic: same inputs -> byte-identical output.
"""
import base64
import html
import json
import random
import textwrap
import urllib.request
from pathlib import Path

USER = "SameeraD-Upadhya"
NAME = "Sameera D Upadhya"
ROLE = "Aspiring Software Engineer"
FOCUS = "Cybersecurity · AI · Full-Stack"
LOOP = "Learn → Build → Experiment → Improve"
TAGLINE = ("Building real-world applications, exploring intelligent systems, "
           "and turning ideas into meaningful technology.")
ABOUT = [
    "I'm an aspiring software engineer who likes turning a problem statement into a "
    "working prototype. My interests span cybersecurity, artificial intelligence, "
    "full-stack web development, algorithms and data-driven applications, with a focus "
    "on practical, scalable software that solves real problems.",
    "My loop is simple: learn, build, experiment, improve.",
]
CTA = [
    "Have a problem worth solving, or an idea that needs a prototype?",
    "Reach out and let's talk about building it.",
]
INTERESTS = [
    "Cybersecurity & Digital Forensics",
    "Artificial Intelligence & Intelligent Systems",
    "Full-Stack Web Development",
    "Algorithms & Problem Solving",
    "Data Analysis & Visualization",
    "Technology for real-world & social-impact problems",
    "Cloud & modern application architectures",
]
SECTIONS = [
    ("about", "cat about.md"),
    ("interests", "cat currently_exploring.conf"),
    ("projects", "ls projects/"),
    ("stack", "cat stack.toml"),
    ("stats", "./stats.sh"),
    ("snake", "tail -f contributions.log"),
    ("trophies", "cat trophies.json"),
    ("connect", "./connect.sh"),
]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
(OUT / "projects").mkdir(parents=True, exist_ok=True)

C = dict(bg="#080B12", bg2="#0D1420", glass="#111827", elev="#182235",
         cyan="#36D9F5", violet="#9B8CFF", silver="#DCE5F2", muted="#8995A8")
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"


def esc(s):
    return html.escape(str(s), quote=True)


COMMON = f"""
<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["elev"]}" stop-opacity=".72"/><stop offset="1" stop-color="{C["glass"]}" stop-opacity=".92"/></linearGradient>
<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["cyan"]}" stop-opacity=".6"/><stop offset=".5" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="{C["violet"]}" stop-opacity=".6"/></linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ringg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["cyan"]}"/><stop offset="1" stop-color="{C["violet"]}"/></linearGradient>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C["cyan"]}" stop-opacity="0"/><stop offset=".5" stop-color="{C["cyan"]}" stop-opacity=".9"/><stop offset="1" stop-color="{C["cyan"]}" stop-opacity="0"/></linearGradient>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="30"/></filter>
<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>
"""


def svg(w, h, body, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title>'
            f'<desc id="d">{esc(desc)}</desc><defs>{COMMON}</defs>{body}</svg>')


def glass_rect(x, y, w, h, r=16, rim=True, shine_h=None):
    s = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{C["bg2"]}"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#glass)"/>')
    s += (f'<rect x="{x}" y="{y}" width="{w}" height="{shine_h or round(h * 0.45)}" '
          f'rx="{r}" fill="url(#shine)"/>')
    if rim:
        s += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" '
              f'stroke="url(#rim)" stroke-width="1.2"/>')
    return s


def lights(x, y, r=6.5, gap=22):
    cols = ("#ff5f57", "#febc2e", "#28c840")
    return "".join(f'<circle cx="{x + i * gap}" cy="{y}" r="{r}" fill="{c}"/>' for i, c in enumerate(cols))


def text_lines(x, y, lines, size, lh, fill=None):
    fill = fill or C["silver"]
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" font-family="{MONO}" font-size="{size}" fill="{fill}" '
        f'xml:space="preserve">{esc(line)}</text>' for i, line in enumerate(lines))


# ---------------------------------------------------------------- typing helper
_n = 0


def typed(x, y, runs, size, anim, delay, speed=0.04, weight=400):
    """Return (svg, end_time). Stepped clip-rect reveal; base width is full so a
    renderer without SMIL still shows the text."""
    global _n
    n = sum(len(t) for t, _ in runs)
    cw = size * 0.6
    spans = "".join(f'<tspan fill="{c}">{esc(t)}</tspan>' for t, c in runs)
    end = delay + n * speed
    base = (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="{weight}" '
            f'fill="{C["silver"]}" xml:space="preserve"')
    if not anim:
        return f"{base}>{spans}</text>", end
    _n += 1
    cid = f"tp{_n}"
    dur = end + 0.05
    kt = [0.0, delay / dur] + [(delay + i * speed) / dur for i in range(1, n + 1)] + [1.0]
    vals = [0, 0] + [round(i * cw, 1) for i in range(1, n + 1)] + [round(n * cw + 14, 1)]
    kts = ";".join(f"{k:.4f}" for k in kt)
    vs = ";".join(str(v) for v in vals)
    tag = (f'<animate attributeName="width" calcMode="discrete" begin="0s" dur="{dur:.2f}s" '
           f'fill="freeze" keyTimes="{kts}" values="{vs}"/>')
    clip = (f'<clipPath id="{cid}"><rect x="{x - 2}" y="{y - size}" width="{n * cw + 14:.1f}" '
            f'height="{size * 1.5:.1f}">{tag}</rect></clipPath>')
    return f'{clip}{base} clip-path="url(#{cid})">{spans}</text>', end


def cursor(x, y, size, anim, t0):
    base = (f'<rect x="{x:.1f}" y="{y - size + 2}" width="{size * 0.55:.1f}" height="{size + 2}" '
            f'rx="1.5" fill="{C["cyan"]}"')
    if not anim:
        return base + ' opacity=".85"/>'
    return (base + ' opacity="0"><animate attributeName="opacity" begin="' + f"{t0:.2f}"
            + 's" dur="1.1s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;.5;.5;1"/></rect>')


# ---------------------------------------------------------------- avatar
def avatar_data_uri():
    local = ROOT / f"{USER}.png"
    if local.exists():
        data = local.read_bytes()
        return f"data:image/png;base64,{base64.b64encode(data).decode()}"
    try:
        req = urllib.request.Request(f"https://github.com/{USER}.png?size=272",
                                     headers={"User-Agent": "profile-assets-builder"})
        with urllib.request.urlopen(req, timeout=20) as r:
            mime = r.headers.get_content_type()
            data = r.read()
        if not mime.startswith("image/") or len(data) > 500_000:
            return None
        return f"data:{mime};base64,{base64.b64encode(data).decode()}"
    except Exception as exc:  # network failure -> monogram fallback
        print("avatar fetch failed:", exc)
        return None


# ---------------------------------------------------------------- hero
def hero(anim, avatar):
    W, H = 720, 450
    rnd = random.Random(7)
    b = [f'<rect width="{W}" height="{H}" rx="24" fill="{C["bg"]}"/>']

    def glow(cx, cy, rx, ry, col, op, x2, dur):
        a = (f'<animate attributeName="cx" values="{cx};{x2};{cx}" dur="{dur}s" repeatCount="indefinite"/>'
             if anim else "")
        return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{col}" opacity="{op}" '
                f'filter="url(#blur)">{a}</ellipse>')

    b.append(glow(170, 130, 190, 110, C["cyan"], .22, 300, 20))
    b.append(glow(560, 380, 200, 100, C["violet"], .24, 420, 24))
    b.append('<clipPath id="win"><rect x="14" y="14" width="692" height="422" rx="18"/></clipPath>')
    b.append(glass_rect(14, 14, 692, 422, 18, rim=False, shine_h=170))

    if anim:
        ps = []
        for _ in range(14):
            px, py = rnd.randint(30, 690), rnd.randint(80, 420)
            r, d = round(rnd.uniform(1.1, 2.2), 1), rnd.randint(8, 16)
            col = C["cyan"] if rnd.random() < .6 else C["violet"]
            ps.append(f'<circle cx="{px}" cy="{py}" r="{r}" fill="{col}" opacity=".2">'
                      f'<animate attributeName="cy" values="{py};{py - 26};{py}" dur="{d}s" repeatCount="indefinite"/>'
                      f'<animate attributeName="opacity" values=".15;.6;.15" dur="{d}s" repeatCount="indefinite"/></circle>')
        b.append('<g clip-path="url(#win)">' + "".join(ps) + '</g>')
        b.append('<g clip-path="url(#win)"><rect x="-160" y="0" width="90" height="450" fill="#fff" '
                 'opacity=".045" transform="skewX(-18)"><animate attributeName="x" values="-160;860;860" '
                 'keyTimes="0;.55;1" dur="11s" repeatCount="indefinite"/></rect></g>')

    rim_anim = ('<animate attributeName="stroke-opacity" values=".7;1;.7" dur="7s" repeatCount="indefinite"/>'
                if anim else "")
    b.append(f'<rect x="14" y="14" width="692" height="422" rx="18" fill="none" stroke="url(#rim)" '
             f'stroke-width="1.5">{rim_anim}</rect>')
    b.append('<line x1="14" y1="58" x2="706" y2="58" stroke="#fff" stroke-opacity=".08"/>')
    b.append(lights(40, 36))
    b.append(f'<text x="360" y="41" text-anchor="middle" font-family="{MONO}" font-size="15" '
             f'fill="{C["muted"]}">sameera@workstation: ~/profile</text>')

    # ---- avatar with animated rings
    cx, cy, r = 128, 172, 66

    def ring(rad, stroke, w, dash, op, dur, rev=False):
        a = ""
        if anim:
            f, t = (360, 0) if rev else (0, 360)
            a = (f'<animateTransform attributeName="transform" type="rotate" from="{f} {cx} {cy}" '
                 f'to="{t} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/>')
        return (f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="none" stroke="{stroke}" stroke-width="{w}" '
                f'stroke-linecap="round" stroke-dasharray="{dash}" opacity="{op}">{a}</circle>')

    pulse = ('<animate attributeName="opacity" values=".15;.4;.15" dur="5s" repeatCount="indefinite"/>'
             if anim else "")
    b.append(f'<circle cx="{cx}" cy="{cy}" r="74" fill="none" stroke="{C["cyan"]}" stroke-width="8" '
             f'opacity=".25" filter="url(#soft)">{pulse}</circle>')
    b.append(ring(76, "url(#ringg)", 3, "150 330", 1, 12))
    b.append(ring(84, C["violet"], 1.5, "28 100", .6, 18, rev=True))
    b.append(f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>')
    if avatar:
        b.append(f'<image href="{avatar}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" '
                 f'clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>')
    else:
        b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{C["elev"]}"/>'
                 f'<text x="{cx}" y="{cy + 15}" text-anchor="middle" font-family="{MONO}" font-size="44" '
                 f'font-weight="700" fill="{C["cyan"]}">SD</text>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#fff" stroke-opacity=".18"/>')
    b.append(f'<text x="{cx}" y="282" text-anchor="middle" font-family="{MONO}" font-size="15" '
             f'fill="{C["cyan"]}">@{USER}</text>')

    # ---- typed terminal lines
    t = 0.6
    rows = []

    def add(x, y, runs, size, weight=400, gap=.25):
        nonlocal t
        s, end = typed(x, y, runs, size, anim, t, weight=weight)
        rows.append(s)
        t = end + gap

    X = 250
    add(X, 100, [("$ ", C["cyan"]), ("whoami", C["silver"])], 17)
    add(X, 142, [(NAME, C["silver"])], 26, 700)
    add(X, 180, [("role   ", C["violet"]), (ROLE, C["silver"])], 16)
    add(X, 208, [("focus  ", C["violet"]), (FOCUS, C["silver"])], 16)
    add(X, 236, [("loop   ", C["violet"]), (LOOP, C["silver"])], 16)
    b += rows
    rows.clear()
    b.append('<line x1="40" y1="306" x2="680" y2="306" stroke="#fff" stroke-opacity=".08"/>')
    add(40, 336, [("$ ", C["cyan"]), ("echo $TAGLINE", C["silver"])], 16)
    y = 364
    for ln in textwrap.wrap(TAGLINE, 60):
        add(40, y, [(ln, C["silver"])], 16)
        y += 24
    add(40, y + 4, [("$ ", C["cyan"])], 16)
    b += rows
    b.append(cursor(40 + 2 * 16 * 0.6, y + 4, 16, anim, t))

    return svg(W, H, "".join(b), f"{NAME} — terminal hero",
               f"Terminal window with the profile picture of {NAME}. {ROLE}. {TAGLINE}")


# ---------------------------------------------------------------- section header
def header(cmd, idx):
    W, H = 720, 64
    b = glass_rect(2, 2, W - 4, H - 4, 14) + lights(28, 32)
    b += (f'<text x="108" y="40" font-family="{MONO}" font-size="20" fill="{C["silver"]}" '
          f'xml:space="preserve"><tspan fill="{C["cyan"]}">$ </tspan>{esc(cmd)}</text>')
    b += (f'<text x="{W - 24}" y="39" text-anchor="end" font-family="{MONO}" font-size="16" '
          f'fill="{C["muted"]}">{idx:02d}/08</text>')
    b += (f'<clipPath id="hc"><rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="14"/></clipPath>'
          '<g clip-path="url(#hc)"><rect x="-160" y="58" width="160" height="2" fill="url(#sweep)">'
          f'<animate attributeName="x" values="-160;{W}" dur="6s" repeatCount="indefinite"/></rect></g>')
    return svg(W, H, b, f"Section {idx}: {cmd}", f"Section header {idx} of 8: {cmd}")


# ---------------------------------------------------------------- panels
def panel(src, title, desc, size=18, wrap=56, lh=30):
    lines = []
    for i, p in enumerate(src):
        lines += textwrap.wrap(p, wrap)
        if i < len(src) - 1:
            lines.append("")
    W, H = 720, 78 + (len(lines) - 1) * lh + 30
    b = glass_rect(2, 2, W - 4, H - 4, 16) + lights(28, 28) + text_lines(32, 78, lines, size, lh)
    return svg(W, H, b, title, desc)


def interests():
    W, cw, ch, gx, gy, pad = 720, 330, 76, 20, 12, 20
    cells = INTERESTS + [LOOP]
    rows = (len(cells) + 1) // 2
    H = pad * 2 + rows * ch + (rows - 1) * gy
    b = glass_rect(2, 2, W - 4, H - 4, 18)
    for i, label in enumerate(cells):
        x, y = pad + (i % 2) * (cw + gx), pad + (i // 2) * (ch + gy)
        last = i == len(cells) - 1
        stroke, sop = (C["cyan"], .7) if last else ("#fff", .1)
        b += (f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{C["elev"]}" '
              f'fill-opacity=".7" stroke="{stroke}" stroke-opacity="{sop}"/>')
        tag = "[•]" if last else f"[{i + 1:02d}]"
        b += (f'<text x="{x + 16}" y="{y + 40}" font-family="{MONO}" font-size="15" '
              f'fill="{C["violet"]}">{tag}</text>')
        lines = textwrap.wrap(label, 26)
        ty = y + (ch - len(lines) * 22) / 2 + 16
        b += text_lines(x + 62, round(ty, 1), lines, 16, 22, C["cyan"] if last else C["silver"])
    return svg(W, H, b, "Interests", "; ".join(cells))


# ---------------------------------------------------------------- footer
def footer():
    W, H = 720, 160
    defs_extra = (f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="0" y1="84" x2="0" y2="150">'
                  '<stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" '
                  'stop-opacity="0"/></linearGradient>'
                  '<mask id="rf" maskUnits="userSpaceOnUse" x="0" y="0" width="720" height="160">'
                  '<rect width="720" height="160" fill="url(#fade)"/></mask>'
                  '<clipPath id="fw"><rect x="14" y="14" width="692" height="70" rx="16"/></clipPath>')
    line1 = (f'<text x="360" y="50" text-anchor="middle" font-family="{MONO}" font-size="22" '
             f'fill="{C["silver"]}">{esc(LOOP)}</text>')
    line2 = (f'<text x="360" y="72" text-anchor="middle" font-family="{MONO}" font-size="15" '
             f'fill="{C["muted"]}">github.com/{USER}</text>')
    b = defs_extra + glass_rect(14, 14, 692, 70, 16) + line1 + line2
    b += ('<g clip-path="url(#fw)"><rect x="-120" y="14" width="70" height="70" fill="#fff" opacity=".05" '
          'transform="skewX(-18)"><animate attributeName="x" values="-120;800;800" keyTimes="0;.5;1" '
          'dur="10s" repeatCount="indefinite"/></rect></g>')
    b += f'<g mask="url(#rf)"><g transform="translate(0,168) scale(1,-1)">{line1}{line2}</g></g>'
    return svg(W, H, b, "Footer", f"{LOOP}. github.com/{USER}")


# ---------------------------------------------------------------- chips + cards
def glyph(slug, x, y):
    cy = C["cyan"]
    if slug == "email":
        return (f'<rect x="{x}" y="{y + 4}" width="22" height="16" rx="3" fill="none" stroke="{cy}" stroke-width="1.8"/>'
                f'<path d="M{x + 2} {y + 7} L{x + 11} {y + 14} L{x + 20} {y + 7}" fill="none" stroke="{cy}" '
                f'stroke-width="1.8" stroke-linejoin="round"/>')
    mono = {"github": "GH", "linkedin": "in", "instagram": "IG", "portfolio": "PF"}[slug]
    return (f'<rect x="{x}" y="{y + 2}" width="22" height="20" rx="6" fill="none" stroke="{cy}" stroke-width="1.6"/>'
            f'<text x="{x + 11}" y="{y + 16.5}" text-anchor="middle" font-family="{MONO}" font-size="12" '
            f'font-weight="700" fill="{cy}">{mono}</text>')


def chip(slug):
    W, H = 210, 44
    b = glass_rect(1, 1, W - 2, H - 2, 12) + glyph(slug, 14, 10)
    b += (f'<text x="46" y="28" font-family="{MONO}" font-size="16" fill="{C["silver"]}">'
          f'<tspan fill="{C["cyan"]}">$ </tspan>open {esc(slug)}</text>')
    return svg(W, H, b, f"Open {slug}", f"Link button with icon: open {slug}")


def card(p):
    W = 720
    desc = textwrap.wrap(p.get("description") or "(no description on the repository)", 58)
    if len(desc) > 2:
        desc = desc[:2]
        desc[-1] = desc[-1][:55].rstrip() + "…"
    H = 64 + len(desc) * 24 + 44
    name = p["name"] if len(p["name"]) <= 40 else p["name"][:39] + "…"
    meta = [m for m in (p.get("language"),
                        f"★ {p['stars']}" if p.get("stars") else None,
                        f"updated {p['pushed_at'][:7]}" if p.get("pushed_at") else None) if m]
    b = glass_rect(2, 2, W - 4, H - 4, 16) + lights(28, 24, 5, 16)
    b += (f'<text x="32" y="62" font-family="{MONO}" font-size="22" font-weight="700" '
          f'fill="{C["cyan"]}">{esc(name)}</text>')
    b += text_lines(32, 92, desc, 16, 24)
    b += (f'<text x="32" y="{H - 20}" font-family="{MONO}" font-size="15" fill="{C["muted"]}">'
          f'{esc("  ·  ".join(meta))}</text>')
    return svg(W, H, b, f"Project: {p['name']}", f"{p['name']}. {p.get('description') or ''}")


# ---------------------------------------------------------------- IO
def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", name)


def inject(md):
    f = ROOT / "README.md"
    a, z = "<!--PROJECTS:START-->", "<!--PROJECTS:END-->"
    if not md or not f.exists():
        return
    s = f.read_text(encoding="utf-8")
    if a in s and z in s:
        head, rest = s.split(a, 1)
        _, tail = rest.split(z, 1)
        f.write_text(head + a + "\n" + md + "\n" + z + tail, encoding="utf-8")


# ---------------------------------------------------------------- tech stack (full inventory)
TECH = {
    "Programming Languages": ["C", "C++", "C#", "Java", "Python", "JavaScript", "TypeScript",
                              "PHP", "Perl", "Ruby", "Rust", "R", "Dart", "PowerShell"],
    "Frontend": ["HTML5", "CSS3", "React", "React Native", "Flutter", "Tailwind CSS", "Vite"],
    "Backend": ["Node.js", ".NET"],
    "Databases": ["MongoDB", "MySQL"],
    "Cloud & Deployment": ["Firebase", "Vercel", "Render", "Netlify"],
    "Data & Analytics": ["NumPy", "Pandas", "Matplotlib", "Power BI"],
    "Developer Tools": ["Git", "GitHub", "Windows Terminal", "Markdown"],
    "UI/UX & Design": ["Figma", "Canva"],
}


def load_used():
    p = ROOT / "data" / "stack_usage.json"
    return {u.lower() for u in json.loads(p.read_text(encoding="utf-8"))} if p.exists() else set()


def load_stack_meta():
    p = ROOT / "data" / "stack_meta.json"
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        counts = {k.lower(): int(v) for k, v in (data.get("counts") or {}).items()}
        categories = data.get("categories") if isinstance(data.get("categories"), dict) else None
        return {
            "repo_count": int(data.get("repo_count", 0)),
            "counts": counts,
            "categories": categories,
        }
    except Exception:
        return None


def stack_panel():
    used = load_used()
    meta = load_stack_meta()
    counts = meta["counts"] if meta else {}
    dynamic_cats = meta["categories"] if meta and meta.get("categories") else None
    W, pad, gap, ch = 720, 24, 10, 32
    els, y = [], pad + 4
    total_items = 0
    desc_parts = []

    if dynamic_cats:
        cat_entries = [
            (cat, [(x["name"], int(x.get("count", 0))) for x in items])
            for cat, items in dynamic_cats.items()
            if items
        ]
    else:
        cat_entries = [
            (cat, [(it, counts.get(it.lower(), 0) if it.lower() in used else 0) for it in items])
            for cat, items in TECH.items()
        ]

    for cat, items in cat_entries:
        els.append(f'<text x="{pad}" y="{y + 14}" font-family="{MONO}" font-size="15" '
                   f'fill="{C["muted"]}">// {esc(cat.lower())}</text>')
        y += 26
        x = pad
        desc_parts.append(f"{cat}: {', '.join(name for name, _ in items)}")
        for it, cnt in items:
            total_items += 1
            on = True if dynamic_cats else (it.lower() in used)
            badge_txt = f" {cnt}" if (on and cnt > 0) else ""
            w = round((len(it) + len(badge_txt)) * 9.2 + 36)
            if x + w > W - pad:
                x, y = pad, y + ch + gap
            stroke, sop = (C["cyan"], .65) if on else ("#fff", .12)
            dot = (f'<circle cx="{x + 15}" cy="{y + ch / 2}" r="3.5" fill="{C["cyan"]}"/>' if on else
                   f'<circle cx="{x + 15}" cy="{y + ch / 2}" r="3" fill="none" stroke="{C["muted"]}" stroke-opacity=".7"/>')
            badge = (f'<tspan fill="{C["muted"]}" font-size="12"> {cnt}</tspan>' if (on and cnt > 0) else "")
            els.append(f'<rect x="{x}" y="{y}" width="{w}" height="{ch}" rx="10" fill="{C["elev"]}" '
                       f'fill-opacity=".7" stroke="{stroke}" stroke-opacity="{sop}"/>{dot}'
                       f'<text x="{x + 28}" y="{y + 21}" font-family="{MONO}" font-size="15" '
                       f'fill="{C["silver"]}">{esc(it)}{badge}</text>')
            x += w + gap
        y += ch + 18

    if dynamic_cats and meta and meta["repo_count"] > 0:
        legend = (f'<tspan fill="{C["cyan"]}">●</tspan> auto-detected across '
                  f'{meta["repo_count"]} active public repos  ·  {total_items} technologies  ·  number = repos')
        els.append(f'<text x="{pad}" y="{y + 12}" font-family="{MONO}" font-size="13.5" fill="{C["muted"]}">'
                   f'{legend}</text>')
        y += 30
    elif used:
        legend = f'<tspan fill="{C["cyan"]}">●</tspan> seen in my public repositories   ○ in my toolbox'
        els.append(f'<text x="{pad}" y="{y + 12}" font-family="{MONO}" font-size="14" fill="{C["muted"]}">'
                   f'{legend}</text>')
        y += 30

    H = y + 8
    return svg(W, H, glass_rect(2, 2, W - 4, H - 4, 18) + "".join(els), "Tech stack",
               "Auto-detected tech stack by category. " + "; ".join(desc_parts)
               + f" ({total_items} total)")


def main():
    avatar = avatar_data_uri()
    write("hero.svg", hero(True, avatar))
    write("hero-static.svg", hero(False, avatar))
    for i, (slug, cmd) in enumerate(SECTIONS, 1):
        write(f"header-{slug}.svg", header(cmd, i))
    write("about.svg", panel(ABOUT, "About", " ".join(ABOUT)))
    write("interests.svg", interests())
    write("cta.svg", panel(CTA, "Contact", " ".join(CTA)))
    write("footer.svg", footer())
    write("stack.svg", stack_panel())
    for slug in ("github", "linkedin", "instagram", "email", "portfolio"):
        write(f"chip-{slug}.svg", chip(slug))
    for old_svg in (OUT / "projects").glob("project-*.svg"):
        old_svg.unlink()
    pj = ROOT / "data" / "projects.json"
    projects = json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else []
    md = []
    for i, p in enumerate(projects, 1):
        write(f"projects/project-{i}.svg", card(p))
        md.append(f'<p align="center"><a href="{esc(p["url"])}"><img src="assets/projects/project-{i}.svg" '
                  f'alt="{esc(p["name"])}: {esc(p.get("description") or "")}" width="100%"></a></p>')
    inject("\n".join(md))


if __name__ == "__main__":
    main()
