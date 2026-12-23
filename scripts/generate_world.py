import os
import json
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_ACTOR", "CrimsonKnight90")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API_BASE = "https://" + "api." + "github.com"

HEADERS = {
    "User-Agent": "GitWorld-RPG-Generator",
    "Accept": "application/vnd.github.v3+json"
}
if TOKEN:
    HEADERS["Authorization"] = f"token {TOKEN}"

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode("utf-8"))

# 1. Consultar API oficial de GitHub
user_data = fetch_json(f"{API_BASE}/users/{USER}")
repos = fetch_json(f"{API_BASE}/users/{USER}/repos?per_page=100&sort=pushed")
issues_search = fetch_json(f"{API_BASE}/search/issues?q=author:{USER}+type:issue+state:open")
prs_search = fetch_json(f"{API_BASE}/search/issues?q=author:{USER}+type:pr+state:open")

open_issues = min(8, issues_search.get("total_count", 0))
open_prs = min(5, prs_search.get("total_count", 0))

# 2. Detectar lenguaje principal
lang_counts = {}
for r in repos:
    lang = r.get("language")
    if lang:
        lang_counts[lang] = lang_counts.get(lang, 0) + 1

top_lang = max(lang_counts, key=lang_counts.get) if lang_counts else "Python"

# Paleta personalizada CrimsonKnight (Fondo #0D1117, Carmesí #DC143C, Oro #FFD700)
BIOMES = {
    "Python":     {"name": "Crimson Python Citadel", "sky": "#0D1117", "ground": "#3b0710", "grass": "#DC143C", "b1": "#991b1b", "b2": "#FFD700"},
    "C++":        {"name": "Crimson C++ Forge",      "sky": "#0D1117", "ground": "#2a080d", "grass": "#DC143C", "b1": "#7f1d1d", "b2": "#FFD700"},
    "TypeScript": {"name": "Indigo Empire",          "sky": "#0D1117", "ground": "#1e1b4b", "grass": "#6366f1", "b1": "#4338ca", "b2": "#818cf8"},
    "JavaScript": {"name": "Golden Kingdom",         "sky": "#0D1117", "ground": "#422006", "grass": "#FFD700", "b1": "#ca8a04", "b2": "#fef08a"},
    "Default":    {"name": "Crimson Realm",          "sky": "#0D1117", "ground": "#3b0710", "grass": "#DC143C", "b1": "#991b1b", "b2": "#FFD700"},
}
biome = BIOMES.get(top_lang, BIOMES["Default"])

# 3. Clima dinámico según actividad reciente y mes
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
    weather = "CLEAR"
else:
    weather = "RAIN"

elements = []

# Sol o Luna Pixelados
if weather == "SUNNY":
    elements.append('<rect x="730" y="28" width="32" height="32" fill="#FFD700"/>')
    elements.append('<rect x="726" y="32" width="40" height="24" fill="#fef08a" opacity="0.5"/>')
else:
    elements.append('<rect x="734" y="30" width="24" height="24" fill="#FFD700"/>')
    elements.append(f'<rect x="742" y="30" width="16" height="16" fill="{biome["sky"]}"/>')

# Partículas de clima (Lluvia o Nieve)
if weather in ("RAIN", "SNOW"):
    p_color = "#DC143C" if weather == "RAIN" else "#ffffff"
    p_w, p_h = (2, 8) if weather == "RAIN" else (4, 4)
    for i in range(28):
        px = (i * 31) % 820
        py = (i * 19) % 180
        delay = (i % 5) * 0.4
        elements.append(f'<rect x="{px}" y="{py}" width="{p_w}" height="{p_h}" fill="{p_color}" class="fall" style="animation-delay:{delay}s"/>')

# Edificios Pixelados (Tus repositorios propios ordenados por actividad)
active_repos = [r for r in repos if not r.get("fork")][:9]
for idx, repo in enumerate(active_repos):
    stars = repo.get("stargazers_count", 0)
    size_score = min(65, repo.get("size", 0) // 60)
    height = min(135, max(46, 46 + stars * 14 + size_score))
    bx = 42 + idx * 84
    by = 230 - height
    bw = 56

    elements.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{height}" fill="{biome["b1"]}"/>')
    elements.append(f'<rect x="{bx + bw - 10}" y="{by}" width="10" height="{height}" fill="{biome["b2"]}" opacity="0.25"/>')
    elements.append(f'<rect x="{bx - 4}" y="{by - 6}" width="{bw + 8}" height="6" fill="{biome["grass"]}"/>')
    elements.append(f'<rect x="{bx}" y="{by - 12}" width="10" height="6" fill="#FFD700"/>')
    elements.append(f'<rect x="{bx + bw - 10}" y="{by - 12}" width="10" height="6" fill="#FFD700"/>')

    for wy in range(by + 12, 215, 18):
        for wx in (bx + 10, bx + 34):
            lit = "#FFD700" if (wx + wy + idx) % 3 != 0 else "#0D1117"
            elements.append(f'<rect x="{wx}" y="{wy}" width="10" height="10" fill="{lit}"/>')

    label = repo["name"][:10]
    elements.append(f'<text x="{bx + bw // 2}" y="256" font-family="monospace" font-size="10" fill="#C9D1D9" text-anchor="middle">{label}</text>')

# Jefes (Coronas doradas flotando por PRs abiertos)
for p in range(open_prs):
    jx = 65 + (p * 164) % 700
    elements.append(f'''
    <g class="float" style="animation-delay:{p * 0.5}s">
      <rect x="{jx}" y="65" width="24" height="14" fill="#FFD700"/>
      <rect x="{jx}" y="59" width="6" height="6" fill="#fef08a"/>
      <rect x="{jx + 9}" y="57" width="6" height="8" fill="#fef08a"/>
      <rect x="{jx + 18}" y="59" width="6" height="6" fill="#fef08a"/>
      <rect x="{jx + 4}" y="70" width="4" height="4" fill="#DC143C"/>
      <rect x="{jx + 16}" y="70" width="4" height="4" fill="#DC143C"/>
    </g>''')

# Monstruos (Slimes patrullando la calle por Issues abiertos)
for m in range(open_issues):
    mx = 80 + m * 85
    elements.append(f'''
    <g class="patrol" style="animation-delay:{m * 0.3}s">
      <rect x="{mx}" y="216" width="20" height="14" fill="#DC143C"/>
      <rect x="{mx + 4}" y="212" width="12" height="4" fill="#ff4d6d"/>
      <rect x="{mx + 4}" y="220" width="3" height="4" fill="#FFD700"/>
      <rect x="{mx + 13}" y="220" width="3" height="4" fill="#FFD700"/>
    </g>''')

XMLNS = "http://" + "www.w3.org/2000/svg"

svg_content = f'''<svg width="820" height="275" viewBox="0 0 820 275" shape-rendering="crispEdges" xmlns="{XMLNS}">
  <style>
    @keyframes patrol {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(18px); }} }}
    @keyframes float {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-7px); }} }}
    @keyframes fall {{ 0% {{ transform: translateY(-10px); opacity: 0.9; }} 100% {{ transform: translateY(230px); opacity: 0; }} }}
    .patrol {{ animation: patrol 2.4s infinite steps(4); }}
    .float {{ animation: float 2s infinite steps(3); }}
    .fall {{ animation: fall 1.5s infinite linear; }}
  </style>

  <rect x="1" y="1" width="818" height="273" rx="10" fill="{biome["sky"]}" stroke="#DC143C" stroke-width="2"/>

  <text x="24" y="30" font-family="monospace" font-size="16" font-weight="bold" fill="#FFD700">⚔️ {USER.upper()}'S GITWORLD</text>
  <text x="24" y="48" font-family="monospace" font-size="11" fill="#8B949E">BIOME: {biome["name"]} ({top_lang}) | WEATHER: {weather}</text>
  <text x="24" y="64" font-family="monospace" font-size="11" fill="#C9D1D9">🏰 REPOS: {user_data.get("public_repos", 0)}  👾 ISSUES: {open_issues}  👑 PRs: {open_prs}  ⭐ STARS: {sum(r.get("stargazers_count", 0) for r in repos)}</text>

  {"".join(elements)}

  <rect x="2" y="230" width="816" height="6" fill="{biome["grass"]}"/>
  <rect x="2" y="236" width="816" height="37" fill="{biome["ground"]}"/>
</svg>'''

os.makedirs("dist", exist_ok=True)
with open("dist/gitworld.svg", "w", encoding="utf-8") as f:
    f.write(svg_content)
print("dist/gitworld.svg generado correctamente.")
