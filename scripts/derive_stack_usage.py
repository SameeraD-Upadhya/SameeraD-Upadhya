#!/usr/bin/env python3
"""scripts/derive_stack_usage.py — Fully dynamic, evidence-based tech stack scanner.

Uses GitHub REST API with optional GITHUB_TOKEN / GH_TOKEN (stdlib only).
Scans all non-fork, non-archived public repositories (including nested
subdirectories up to depth 2) for:
  - GitHub language bytes (unknown languages are auto-added to Programming Languages)
  - Repository topics
  - Marker files (vercel.json, netlify.toml, render.yaml, firebase.json, Dockerfile,
    docker-compose.yml, CMakeLists.txt, Makefile, .github/workflows/*.yml, *.csproj, *.sln, *.md)
  - Dependency files (package.json, requirements.txt, pyproject.toml, pubspec.yaml)

Writes:
  - data/stack_usage.json (sorted list of all detected technologies)
  - data/stack_meta.json  (deterministic repo_count, per-tech counts, and dynamic categories)
"""
import base64
import json
import os
import re
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

USER = os.environ.get("GITHUB_USER", "SameeraD-Upadhya")
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUT = DATA_DIR / "stack_usage.json"
META_OUT = DATA_DIR / "stack_meta.json"

CATEGORY_ORDER = [
    "Programming Languages",
    "Frontend",
    "Backend",
    "Databases",
    "Cloud & DevOps",
    "Data & AI",
    "Testing & Tooling",
    "Developer Tools",
    "UI/UX & Design",
]

# Explicit category overrides (anything from GitHub /languages not listed here
# defaults to "Programming Languages").
TECH_CATEGORY = {
    # Programming Languages
    "C": "Programming Languages", "C++": "Programming Languages", "C#": "Programming Languages",
    "Java": "Programming Languages", "Python": "Programming Languages",
    "JavaScript": "Programming Languages", "TypeScript": "Programming Languages",
    "Go": "Programming Languages", "Rust": "Programming Languages", "PHP": "Programming Languages",
    "Ruby": "Programming Languages", "Perl": "Programming Languages", "R": "Programming Languages",
    "Dart": "Programming Languages", "Kotlin": "Programming Languages", "Swift": "Programming Languages",
    "PowerShell": "Programming Languages", "Shell": "Programming Languages",
    "Batchfile": "Programming Languages", "SQL": "Programming Languages",
    "PLpgSQL": "Programming Languages", "TSQL": "Programming Languages",
    # Frontend
    "HTML5": "Frontend", "CSS3": "Frontend", "SCSS": "Frontend", "React": "Frontend",
    "React Native": "Frontend", "Next.js": "Frontend", "Vue": "Frontend", "Angular": "Frontend",
    "Svelte": "Frontend", "Astro": "Frontend", "Tailwind CSS": "Frontend", "Vite": "Frontend",
    "Flutter": "Frontend", "Bootstrap": "Frontend", "Framer Motion": "Frontend",
    "Three.js": "Frontend", "Redux": "Frontend", "Zustand": "Frontend",
    # Backend
    "Node.js": "Backend", "Express": "Backend", "FastAPI": "Backend", "Flask": "Backend",
    "Django": "Backend", "NestJS": "Backend", "Fastify": "Backend", "Spring Boot": "Backend",
    ".NET": "Backend", "GraphQL": "Backend", "Socket.IO": "Backend", "Uvicorn": "Backend",
    "Pydantic": "Backend", "SQLAlchemy": "Backend", "Prisma": "Backend",
    # Databases
    "MongoDB": "Databases", "PostgreSQL": "Databases", "MySQL": "Databases",
    "SQLite": "Databases", "Redis": "Databases", "Supabase": "Databases",
    "Firebase": "Databases", "DynamoDB": "Databases", "Elasticsearch": "Databases",
    # Cloud & DevOps
    "Vercel": "Cloud & DevOps", "Netlify": "Cloud & DevOps", "Render": "Cloud & DevOps",
    "Docker": "Cloud & DevOps", "GitHub Actions": "Cloud & DevOps", "AWS": "Cloud & DevOps",
    "Azure": "Cloud & DevOps", "Google Cloud": "Cloud & DevOps", "Cloudflare": "Cloud & DevOps",
    "Nginx": "Cloud & DevOps", "Kubernetes": "Cloud & DevOps", "Terraform": "Cloud & DevOps",
    # Data & AI
    "NumPy": "Data & AI", "Pandas": "Data & AI", "Matplotlib": "Data & AI",
    "Seaborn": "Data & AI", "SciPy": "Data & AI", "Scikit-learn": "Data & AI",
    "PyTorch": "Data & AI", "TensorFlow": "Data & AI", "OpenCV": "Data & AI",
    "Plotly": "Data & AI", "LangChain": "Data & AI", "Hugging Face": "Data & AI",
    "Jupyter": "Data & AI", "Power BI": "Data & AI",
    # Testing & Tooling
    "Vitest": "Testing & Tooling", "Jest": "Testing & Tooling",
    "Playwright": "Testing & Tooling", "Cypress": "Testing & Tooling",
    "Pytest": "Testing & Tooling", "ESLint": "Testing & Tooling",
    "Prettier": "Testing & Tooling",
    # Developer Tools
    "Git": "Developer Tools", "GitHub": "Developer Tools", "Markdown": "Developer Tools",
    "CMake": "Developer Tools", "Make": "Developer Tools", "Windows Terminal": "Developer Tools",
    # UI/UX & Design
    "Figma": "UI/UX & Design", "Canva": "UI/UX & Design",
}

LANG_ALIAS = {
    "HTML": "HTML5",
    "CSS": "CSS3",
    "Dockerfile": "Docker",
    "CMake": "CMake",
    "Makefile": "Make",
    "Jupyter Notebook": "Jupyter",
}

DEPS = {
    # Frontend
    "react-native": "React Native", "react": "React", "next": "Next.js",
    "vue": "Vue", "svelte": "Svelte", "astro": "Astro",
    "tailwindcss": "Tailwind CSS", "vite": "Vite", "flutter": "Flutter",
    "bootstrap": "Bootstrap", "framer-motion": "Framer Motion",
    "three": "Three.js", "@reduxjs/toolkit": "Redux", "redux": "Redux",
    "zustand": "Zustand",
    # Backend
    "express": "Express", "fastapi": "FastAPI", "flask": "Flask",
    "django": "Django", "@nestjs/core": "NestJS", "fastify": "Fastify",
    "graphql": "GraphQL", "socket.io": "Socket.IO", "uvicorn": "Uvicorn",
    "pydantic": "Pydantic", "sqlalchemy": "SQLAlchemy",
    "prisma": "Prisma", "@prisma/client": "Prisma",
    # Databases
    "mongodb": "MongoDB", "mongoose": "MongoDB", "pymongo": "MongoDB", "motor": "MongoDB",
    "pg": "PostgreSQL", "psycopg2": "PostgreSQL", "psycopg2-binary": "PostgreSQL",
    "psycopg": "PostgreSQL", "asyncpg": "PostgreSQL",
    "mysql": "MySQL", "mysql2": "MySQL", "mysql-connector-python": "MySQL", "pymysql": "MySQL",
    "sqlite3": "SQLite", "better-sqlite3": "SQLite", "aiosqlite": "SQLite",
    "redis": "Redis", "ioredis": "Redis",
    "@supabase/supabase-js": "Supabase", "supabase": "Supabase",
    "firebase": "Firebase", "firebase-admin": "Firebase",
    # Data & AI
    "numpy": "NumPy", "pandas": "Pandas", "matplotlib": "Matplotlib",
    "seaborn": "Seaborn", "scipy": "SciPy", "scikit-learn": "Scikit-learn",
    "torch": "PyTorch", "tensorflow": "TensorFlow", "opencv-python": "OpenCV",
    "cv2": "OpenCV", "plotly": "Plotly", "langchain": "LangChain",
    "transformers": "Hugging Face",
    # Testing & Tooling
    "vitest": "Vitest", "jest": "Jest", "playwright": "Playwright",
    "@playwright/test": "Playwright", "cypress": "Cypress", "pytest": "Pytest",
    "eslint": "ESLint", "prettier": "Prettier",
}

FILES = {
    "vercel.json": "Vercel",
    "netlify.toml": "Netlify",
    "render.yaml": "Render",
    "firebase.json": "Firebase",
    "pubspec.yaml": "Flutter",
    "package.json": "Node.js",
    "Dockerfile": "Docker",
    "docker-compose.yml": "Docker",
    "docker-compose.yaml": "Docker",
    "compose.yml": "Docker",
    "compose.yaml": "Docker",
    "CMakeLists.txt": "CMake",
    "Makefile": "Make",
    "prisma.schema": "Prisma",
    "schema.prisma": "Prisma",
}

TOPICS = {
    "react": "React", "react-native": "React Native", "nextjs": "Next.js", "next": "Next.js",
    "vue": "Vue", "svelte": "Svelte", "flutter": "Flutter", "vite": "Vite",
    "tailwindcss": "Tailwind CSS", "tailwind": "Tailwind CSS",
    "nodejs": "Node.js", "node": "Node.js", "express": "Express", "fastapi": "FastAPI",
    "flask": "Flask", "django": "Django", "dotnet": ".NET", "graphql": "GraphQL",
    "firebase": "Firebase", "supabase": "Supabase", "mongodb": "MongoDB",
    "postgresql": "PostgreSQL", "postgres": "PostgreSQL", "mysql": "MySQL",
    "sqlite": "SQLite", "redis": "Redis",
    "numpy": "NumPy", "pandas": "Pandas", "matplotlib": "Matplotlib",
    "pytorch": "PyTorch", "tensorflow": "TensorFlow", "opencv": "OpenCV",
    "docker": "Docker", "github-actions": "GitHub Actions",
    "vercel": "Vercel", "netlify": "Netlify", "render": "Render",
    "aws": "AWS", "azure": "Azure", "gcp": "Google Cloud", "cloudflare": "Cloudflare",
    "powerbi": "Power BI", "power-bi": "Power BI",
    "figma": "Figma", "canva": "Canva", "markdown": "Markdown",
}

DEP_BASENAMES = ("package.json", "requirements.txt", "pyproject.toml", "pubspec.yaml")
SKIP_DIRS = ("node_modules/", ".git/", "dist/", "build/", "venv/", ".venv/", "__pycache__/", "vendor/")
MAX_DEP_FILES_PER_REPO = 8
# Skip purely decorative / meta repo languages that add noise
IGNORE_LANGS = {"Batchfile"}


def http_json(url, token=None):
    headers = {
        "User-Agent": "SameeraD-Upadhya-Stack-Deriver",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


_RATE_LIMITED = False


def safe_json(url, token=None):
    global _RATE_LIMITED
    try:
        return http_json(url, token)
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            _RATE_LIMITED = True
        return None
    except Exception:
        return None


def main():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repos = safe_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner", token)
    if not isinstance(repos, list):
        print(f"warning: could not fetch repositories; keeping existing {OUT.name}")
        return

    repos = [r for r in repos if not r.get("fork") and not r.get("archived")]
    tech_repos = defaultdict(set)
    ev = defaultdict(set)

    if repos:
        for r in repos:
            tech_repos["Git"].add(r["name"])
            tech_repos["GitHub"].add(r["name"])
        ev["Git"].add("hosts repositories")
        ev["GitHub"].add("hosts repositories")

    for r in repos:
        n = r["name"]
        branch = r.get("default_branch") or "main"

        langs = safe_json(f"https://api.github.com/repos/{USER}/{n}/languages", token) or {}
        for lang in langs:
            if lang in IGNORE_LANGS:
                continue
            item = LANG_ALIAS.get(lang, lang)
            tech_repos[item].add(n)
            ev[item].add(f"{n}: language")

        for t in r.get("topics") or []:
            tl = t.lower()
            if tl in TOPICS:
                item = TOPICS[tl]
                tech_repos[item].add(n)
                ev[item].add(f"{n}: topic")

        tree_doc = safe_json(f"https://api.github.com/repos/{USER}/{n}/git/trees/{branch}?recursive=1", token)
        if tree_doc and isinstance(tree_doc.get("tree"), list):
            paths = [
                e["path"] for e in tree_doc["tree"]
                if e.get("type") == "blob"
                and not any(skip in e.get("path", "") for skip in SKIP_DIRS)
            ]
        else:
            root = safe_json(f"https://api.github.com/repos/{USER}/{n}/contents", token) or []
            paths = [e["name"] for e in root if isinstance(e, dict)]

        if any(p.startswith(".github/workflows/") and p.endswith((".yml", ".yaml")) for p in paths):
            tech_repos["GitHub Actions"].add(n)
            ev["GitHub Actions"].add(f"{n}: .github/workflows/")

        if any(p.lower().endswith(".md") for p in paths if "/" not in p):
            tech_repos["Markdown"].add(n)
            ev["Markdown"].add(f"{n}: *.md")

        if any(p.endswith((".csproj", ".sln")) for p in paths):
            tech_repos[".NET"].add(n)
            ev[".NET"].add(f"{n}: .csproj/.sln")

        dep_paths = []
        for p in paths:
            depth = p.count("/")
            base = p.rsplit("/", 1)[-1]
            if depth <= 2 and base in FILES:
                item = FILES[base]
                tech_repos[item].add(n)
                ev[item].add(f"{n}: {p}")
            if depth <= 2 and base in DEP_BASENAMES:
                dep_paths.append(p)

        dep_paths.sort(key=lambda p: (p.count("/"), p))
        for p in dep_paths[:MAX_DEP_FILES_PER_REPO]:
            doc = safe_json(f"https://api.github.com/repos/{USER}/{n}/contents/{p}", token)
            if not doc or "content" not in doc:
                continue
            try:
                text = base64.b64decode(doc["content"]).decode("utf-8", "ignore").lower()
            except Exception:
                continue
            for tok, item in DEPS.items():
                if re.search(r'(?m)(^|["\s])' + re.escape(tok) + r'(["=<>~ \n:\[\]]|$)', text):
                    tech_repos[item].add(n)
                    ev[item].add(f"{n}: {p} -> {tok}")

    if _RATE_LIMITED:
        print(f"warning: GitHub API rate limit hit during scan; keeping existing {OUT.name} and {META_OUT.name}")
        return

    used = sorted(tech_repos.keys())
    counts = {k: len(tech_repos[k]) for k in used}

    # Build ordered, non-empty dynamic categories sorted by repo count desc then name asc
    cat_buckets = defaultdict(list)
    for item in used:
        cat = TECH_CATEGORY.get(item, "Programming Languages")
        cat_buckets[cat].append({"name": item, "count": counts[item]})

    categories = {}
    for cat in CATEGORY_ORDER:
        if cat_buckets.get(cat):
            categories[cat] = sorted(cat_buckets[cat], key=lambda x: (-x["count"], x["name"].lower()))

    # Include any unexpected category just in case
    for cat in sorted(cat_buckets.keys()):
        if cat not in categories:
            categories[cat] = sorted(cat_buckets[cat], key=lambda x: (-x["count"], x["name"].lower()))

    meta = {
        "repo_count": len(repos),
        "total_tech": len(used),
        "counts": counts,
        "categories": categories,
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(used, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    META_OUT.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Scanned {len(repos)} active public repos; detected {len(used)} technologies across {len(categories)} categories.")
    for cat, items in categories.items():
        summary = ", ".join(f"{x['name']} ({x['count']})" for x in items)
        print(f"  [{cat}] {summary}")


if __name__ == "__main__":
    main()
