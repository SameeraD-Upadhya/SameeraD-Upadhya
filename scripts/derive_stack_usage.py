#!/usr/bin/env python3
"""scripts/derive_stack_usage.py — evidence-based list of technologies seen in PUBLIC repos.

Needs the authenticated `gh` CLI. Writes data/stack_usage.json.
A technology is listed only if at least one non-fork, non-archived repo shows evidence:
GitHub language bytes, repo topics, root marker files, or dependency files.
Prints the evidence for every item so it can be reviewed and quoted in the report.
"""
import base64
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

USER = "SameeraD-Upadhya"
OUT = Path(__file__).resolve().parent.parent / "data" / "stack_usage.json"

LANG = {"C": "C", "C++": "C++", "C#": "C#", "Java": "Java", "Python": "Python",
        "JavaScript": "JavaScript", "TypeScript": "TypeScript", "PHP": "PHP", "Perl": "Perl",
        "Ruby": "Ruby", "Rust": "Rust", "R": "R", "Dart": "Dart", "PowerShell": "PowerShell",
        "HTML": "HTML5", "CSS": "CSS3"}
DEPS = {"react-native": "React Native", "react": "React", "tailwindcss": "Tailwind CSS",
        "vite": "Vite", "flutter": "Flutter", "firebase": "Firebase", "firebase-admin": "Firebase",
        "mongodb": "MongoDB", "mongoose": "MongoDB", "pymongo": "MongoDB", "mysql": "MySQL",
        "mysql2": "MySQL", "mysql-connector-python": "MySQL", "numpy": "NumPy", "pandas": "Pandas",
        "matplotlib": "Matplotlib", "express": "Node.js"}
FILES = {"vercel.json": "Vercel", "netlify.toml": "Netlify", "render.yaml": "Render",
         "firebase.json": "Firebase", "pubspec.yaml": "Flutter", "package.json": "Node.js"}
TOPICS = {"react": "React", "react-native": "React Native", "flutter": "Flutter", "vite": "Vite",
          "tailwindcss": "Tailwind CSS", "nodejs": "Node.js", "dotnet": ".net", "firebase": "Firebase",
          "mongodb": "MongoDB", "mysql": "MySQL", "numpy": "NumPy", "pandas": "Pandas",
          "matplotlib": "Matplotlib", "vercel": "Vercel", "netlify": "Netlify", "render": "Render",
          "powerbi": "Power BI", "figma": "Figma"}
DEP_FILES = ("package.json", "requirements.txt", "pubspec.yaml")


def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def main():
    repos = gh(f"users/{USER}/repos?per_page=100&type=owner") or []
    repos = [r for r in repos if not r["fork"] and not r["archived"]]
    ev = defaultdict(set)
    if repos:
        ev["Git"].add("hosts repositories")
        ev["GitHub"].add("hosts repositories")
    for r in repos:
        n = r["name"]
        for lang in (gh(f"repos/{USER}/{n}/languages") or {}):
            if lang in LANG:
                ev[LANG[lang]].add(f"{n}: language")
        for t in r.get("topics", []):
            if t in TOPICS:
                ev[TOPICS[t]].add(f"{n}: topic")
        root = gh(f"repos/{USER}/{n}/contents") or []
        names = [e["name"] for e in root if isinstance(e, dict)]
        if any(x.endswith((".csproj", ".sln")) for x in names):
            ev[".NET"].add(f"{n}: .csproj/.sln")
        for f, item in FILES.items():
            if f in names:
                ev[item].add(f"{n}: {f}")
        for f in DEP_FILES:
            if f in names:
                doc = gh(f"repos/{USER}/{n}/contents/{f}")
                if not doc or "content" not in doc:
                    continue
                text = base64.b64decode(doc["content"]).decode("utf-8", "ignore").lower()
                for tok, item in DEPS.items():
                    if re.search(r'(?m)(^|["\s])' + re.escape(tok) + r'(["=<>~ \n:]|$)', text):
                        ev[item].add(f"{n}: {f} -> {tok}")
    if ".net" in ev:
        ev[".NET"] |= ev.pop(".net")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(sorted(ev), indent=2, ensure_ascii=False), encoding="utf-8")
    for item in sorted(ev):
        print(f"{item}: {sorted(ev[item])[:3]}")


if __name__ == "__main__":
    main()
