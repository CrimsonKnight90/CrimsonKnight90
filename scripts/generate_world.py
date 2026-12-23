import os
import json
import urllib.request
from datetime import datetime, timezone

from render_svg_3d import build_svg
from world_themes import BIOMES, DEFAULT_BIOME, ALIASES

USER = os.environ.get("GITHUB_ACTOR", "CrimsonKnight90")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API_BASE = "https://api.github.com"
HEADERS = {"User-Agent": "GitWorld-Crimson-Realm", "Accept": "application/vnd.github+json"}
if TOKEN:
    HEADERS["Authorization"] = f"token {TOKEN}"


def fetch_json(url, default=None):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as res:
            return json.loads(res.read().decode("utf-8"))
    except Exception as e:
        print(f"[gitworld] aviso: {url} -> {e}")
        return default


now = datetime.now(timezone.utc)
user_data = fetch_json(f"{API_BASE}/users/{USER}", {}) or {}
repos = fetch_json(f"{API_BASE}/users/{USER}/repos?per_page=100&sort=pushed", []) or []
issues_search = fetch_json(f"{API_BASE}/search/issues?q=author:{USER}+type:issue+state:open", {}) or {}
prs_search = fetch_json(f"{API_BASE}/search/issues?q=author:{USER}+type:pr+state:open", {}) or {}
events = fetch_json(f"{API_BASE}/users/{USER}/events/public?per_page=100", []) or []

open_issues = min(6, issues_search.get("total_count", 0))
open_prs = min(4, prs_search.get("total_count", 0))
followers = user_data.get("followers", 0)

recent_pushes = 0
for ev in events:
    if ev.get("type") == "PushEvent":
        try:
            dt = datetime.strptime(ev["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if (now - dt).days <= 14:
                recent_pushes += 1
        except Exception:
            pass
if not events:
    for r in repos[:15]:
        pushed = r.get("pushed_at")
        if pushed:
            try:
                dt = datetime.strptime(pushed, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                if (now - dt).days <= 14:
                    recent_pushes += 1
            except Exception:
                pass

lang_counts = {}
for r in repos:
    lang = r.get("language")
    if lang:
        lang_counts[lang] = lang_counts.get(lang, 0) + 1
top_lang = max(lang_counts, key=lang_counts.get) if lang_counts else "Python"
biome = BIOMES.get(ALIASES.get(top_lang, top_lang), DEFAULT_BIOME)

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
points = total_stars * 15 + len(active_repos) * 8 + followers * 2 + recent_pushes * 6
level = 1 + points // 120
xp = int((points % 120) / 120 * 100)
updated = now.strftime("%d %b %Y")

svg = build_svg(USER, biome, top_lang, weather, repos, total_stars,
                open_issues, open_prs, level=level, xp=xp,
                followers=followers, updated=updated)

os.makedirs("dist", exist_ok=True)
os.makedirs("docs", exist_ok=True)
for path in ("dist/gitworld.svg", "docs/gitworld.svg"):
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)

world = {
    "user": user_data.get("login", USER),
    "avatar": user_data.get("avatar_url", ""),
    "biome": biome["name"],
    "language": top_lang,
    "weather": weather,
    "level": level,
    "xp": xp,
    "total_stars": total_stars,
    "followers": followers,
    "open_issues": open_issues,
    "open_prs": open_prs,
    "updated": updated,
    "repos": [
        {
            "name": r["name"],
            "stars": r.get("stargazers_count", 0),
            "size": r.get("size", 0),
            "fork": r.get("fork", False),
            "language": r.get("language") or "Python",
            "description": r.get("description") or "Una torre del reino, forjada en código.",
            "url": r.get("html_url", f"https://github.com/{USER}/{r['name']}"),
            "pushed_at": r.get("pushed_at", ""),
        }
        for r in active_repos[:8]
    ],
}
with open("docs/world_data.json", "w", encoding="utf-8") as f:
    json.dump(world, f, indent=2, ensure_ascii=False)

print(f"[gitworld] NV {level} · {biome['name']} · {weather} · {len(world['repos'])} torres · ★{total_stars}")