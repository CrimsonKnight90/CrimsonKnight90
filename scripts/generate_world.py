import os
import json
import urllib.request
from datetime import datetime, timezone

from render_svg_3d import build_svg
from world_themes import BIOMES, DEFAULT_BIOME

USER = os.environ.get("GITHUB_ACTOR", "CrimsonKnight90")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API_BASE = "https://" + "api." + "github.com"

HEADERS = {
    "User-Agent": "GitWorld-Medieval-RPG",
    "Accept": "application/vnd.github.v3+json",
}
if TOKEN:
    HEADERS["Authorization"] = f"token {TOKEN}"


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode("utf-8"))


user_data = fetch_json(f"{API_BASE}/users/{USER}")
repos = fetch_json(f"{API_BASE}/users/{USER}/repos?per_page=100&sort=pushed")
issues_search = fetch_json(f"{API_BASE}/search/issues?q=author:{USER}+type:issue+state:open")
prs_search = fetch_json(f"{API_BASE}/search/issues?q=author:{USER}+type:pr+state:open")

open_issues = min(6, issues_search.get("total_count", 0))
open_prs = min(4, prs_search.get("total_count", 0))

lang_counts = {}
for r in repos:
    lang = r.get("language")
    if lang:
        lang_counts[lang] = lang_counts.get(lang, 0) + 1

top_lang = max(lang_counts, key=lang_counts.get) if lang_counts else "Python"
biome = BIOMES.get(top_lang, DEFAULT_BIOME)

now = datetime.now(timezone.utc)
recent_pushes = 0
for r in repos[:15]:
    pushed = r.get("pushed_at")
    if pushed:
        dt = datetime.strptime(pushed, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        if (now - dt).days <= 14:
            recent_pushes += 1

if now.month == 12:
    weather = "SNOW"
elif recent_pushes >= 4:
    weather = "SUNNY"
elif recent_pushes >= 1:
    weather = "STARLIGHT"
else:
    weather = "RAIN"

active_repos = [r for r in repos if not r.get("fork")]
total_stars = sum(r.get("stargazers_count", 0) for r in repos)

svg_content = build_svg(
    USER, biome, top_lang, weather, repos, total_stars, open_issues, open_prs
)

os.makedirs("dist", exist_ok=True)
with open("dist/gitworld.svg", "w", encoding="utf-8") as f:
    f.write(svg_content)

os.makedirs("docs", exist_ok=True)
with open("docs/world_data.json", "w", encoding="utf-8") as f:
    json.dump(
        {
            "user": user_data.get("login", USER),
            "biome": biome["name"],
            "language": top_lang,
            "weather": weather,
            "total_stars": total_stars,
            "open_issues": open_issues,
            "open_prs": open_prs,
            "repos": [
                {
                    "name": r["name"],
                    "stars": r.get("stargazers_count", 0),
                    "size": r.get("size", 0),
                    "fork": r.get("fork", False),
                }
                for r in active_repos[:12]
            ],
        },
        f,
        indent=2,
    )