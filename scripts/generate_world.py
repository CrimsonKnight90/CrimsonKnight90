import os
import json
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_ACTOR", "octocat")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

HEADERS = {"User-Agent": "GitWorld-RPG-Generator", "Accept": "application/vnd.github.v3+json"}
if TOKEN:
    HEADERS["Authorization"] = f"token {TOKEN}"

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode("utf-8"))

# 1. Consultar API oficial de GitHub (rutas completas)
user_data = fetch_json(f"https://github.com{USER}")
repos = fetch_json(f"https://github.com{USER}/repos?per_page=100&sort=pushed")
issues_search = fetch_json(f"https://github.com:{USER}+type:issue+state:open")
prs_search = fetch_json(f"https://github.com:{USER}+type:pr+state:open")

open_issues = min(8, issues_search.get("total_count", 0))
open_prs = min(5, prs_search.get("total_count", 0))

# 2. Detectar lenguaje principal y definir Bioma RPG
lang_counts = {}
for r in repos:
    lang = r.get("language")
    if lang:
        lang_counts[lang] = lang_counts.get(lang, 0) + 1

top_lang = max(lang_counts, key=lang_counts.get) if lang_counts else "Default"

BIOMES = {
    "Python":     {"name": "Emerald Forest",   "sky": "#0f2922", "ground": "#14532d", "grass": "#22c55e", "b1": "#16a34a", "b2": "#4ade80"},
    "JavaScript": {"name": "Golden Kingdom",   "sky": "#271c0c", "ground": "#713f12", "grass": "#eab308", "b1": "#ca8a04", "b2": "#fde047"},
    "TypeScript": {"name": "Indigo Empire",    "sky": "#131736", "ground": "#1e1b4b", "grass": "#6366f1", "b1": "#4338ca", "b2": "#818cf8"},
    "Java":       {"name": "Crimson Citadel",  "sky": "#2a0e12", "ground": "#450a0a", "grass": "#ef4444", "b1": "#b91c1c", "b2": "#f87171"},
    "C++":        {"name": "Cyber Basin",      "sky": "#0c2233", "ground": "#082f49", "grass": "#0ea5e9", "b1": "#0284c7", "b2": "#38bdf8"},
    "Go":         {"name": "Teal Ocean Realm", "sky": "#082628", "ground": "#134e4a", "grass": "#14b8a6", "b1": "#0d9488", "b2": "#5eead4"},
    "Rust":       {"name": "Ash Wasteland",    "sky": "#261209", "ground": "#431407", "grass": "#f97316", "b1": "#c2410c", "b2": "#fb923c"},
    "Default":    {"name": "Starlight Realm",  "sky": "#0f172a", "ground": "#1e293b", "grass": "#38bdf8", "b1": "#0284c7", "b2": "#7dd3fc"},
}
biome = BIOMES.get(top_lang, BIOMES["Default"])

# 3. Calcular clima dinámico según actividad reciente y mes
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

# 4. Generar elementos SVG Pixel Art
elements = []

# Cielo: Sol o Luna Pixelados
if weather == "SUNNY":
    elements.append('<rect x="720" y="30" width="32" height="32" fill="#facc15"/>')
    elements.append('<rect x="716" y="34" width="40" height="24" fill="#fef08a" opacity="0.6"/>')
else:
    elements.append('<rect x="724" y="32" width="24" height="24" fill="#f8fafc"/>')
    elements.append('<rect x="732" y="32" width="16" height="16" fill="' + biome["sky"] + '"/>')

# Partículas de clima (Lluvia o Nieve)
if weather in ("RAIN", "SNOW"):
    p_color = "#38bdf8" if weather == "RAIN" else "#ffffff"
    p_w, p_h = (2, 8) if weather == "RAIN" else (4, 4)
    for i in range(28):
        px = (i * 31) % 800
        py = (i * 19) % 180
        delay = (i % 5) * 0.4
        elements.append(f'<rect x="{px}" y="{py}" width="{p_w}" height="{p_h}" fill="{p_color}" class="fall" style="animation-delay:{delay}s"/>')

# Edificios Pixelados (Top 9 repositorios)
active_repos = [r for r in repos if not r.get("fork")][:9]
for idx, repo in enumerate(active_repos):
    stars = repo.get("stargazers_count", 0)
    size_score = min(60, repo.get("size", 0) // 80)
    height = min(135, max(44, 44 + stars * 12 + size_score))
    bx = 45 + idx * 82
    by = 230 - height
    bw = 56

    # Cuerpo principal y sombra pixelada
    elements.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{height}" fill="{biome["b1"]}"/>')
    elements.append(f'<rect x="{bx + bw - 12}" y="{by}" width="12" height="{height}" fill="{biome["b2"]}" opacity="0.35"/>')
    # Techo almenado estilo castillo RPG
    elements.append(f'<rect x="{bx - 4}" y="{by - 6}" width="{bw + 8}" height="6" fill="{biome["grass"]}"/>')
    elements.append(f'<rect x="{bx}" y="{by - 12}" width="10" height="6" fill="{biome["grass"]}"/>')
    elements.append(f'<rect x="{bx + bw - 10}" y="{by - 12}" width="10" height="6" fill="{biome["grass"]}"/>')

    # Ventanas pixeladas
    for wy in range(by + 12, 215, 18):
        for wx in (bx + 10, bx + 34):
            lit = "#fef08a" if (wx + wy + idx) % 3 != 0 else "#0f172a"
            elements.append(f'<rect x="{wx}" y="{wy}" width="10" height="10" fill="{lit}"/>')

    # Nombre del repo en el suelo
    label = repo["name"][:9]
    elements.append(f'<text x="{bx + bw // 2}" y="256" font-family="monospace" font-size="10" fill="#cbd5e1" text-anchor="middle">{label}</text>')

# Jefes (Coronas/Dragones Pixel sobre torres por PRs abiertos)
for p in range(open_prs):
    jx = 65 + (p * 164) % 700
    elements.append(f'''
    <g class="float" style="animation-delay:{p * 0.5}s">
      <rect x="{jx}" y="65" width="24" height="14" fill="#f59e0b"/>
      <rect x="{jx}" y="59" width="6" height="6" fill="#fde047"/>
      <rect x="{jx + 9}" y="57" width="6" height="8" fill="#fde047"/>
      <rect x="{jx + 18}" y="59" width="6" height="6" fill="#fde047"/>
      <rect x="{jx + 4}" y="70" width="4" height="4" fill="#ef4444"/>
      <rect x="{jx + 16}" y="70" width="4" height="4" fill="#ef4444"/>
    </g>''')

# Monstruos (Slimes Pixel patrullando la calle por Issues abiertos)
for m in range(open_issues):
    mx = 80 + m * 85
    elements.append(f'''
    <g class="patrol" style="animation-delay:{m * 0.3}s">
      <rect x="{mx}" y="216" width="20" height="14" fill="#ec4899"/>
      <rect x="{mx + 4}" y="212" width="12" height="4" fill="#f472b6"/>
      <rect x="{mx + 4}" y="220" width="3" height="4" fill="#ffffff"/>
      <rect x="{mx + 13}" y="220" width="3" height="4" fill="#ffffff"/>
    </g>''')

# 5. Ensamblar SVG final
svg_content = f'''<svg width="820" height="275" viewBox="0 0 820 275" shape-rendering="crispEdges" xmlns="http://w3.org">
  <style>
    @keyframes patrol {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(18px); }} }}
    @keyframes float {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-7px); }} }}
    @keyframes fall {{ 0% {{ transform: translateY(-10px); opacity: 0.9; }} 100% {{ transform: translateY(230px); opacity: 0; }} }}
    .patrol {{ animation: patrol 2.4s infinite steps(4); }}
    .float {{ animation: float 2s infinite steps(3); }}
    .fall {{ animation: fall 1.5s infinite linear; }}
  </style>

  <!-- Fondo del cielo -->
  <rect width="820" height="275" rx="10" fill="{biome["sky"]}"/>

  <!-- HUD Superior estilo RPG -->
  <text x="24" y="30" font-family="monospace" font-size="16" font-weight="bold" fill="#f8fafc">⚔️ {USER.upper()}'S GITWORLD</text>
  <text x="24" y="48" font-family="monospace" font-size="11" fill="#94a3b8">BIOME: {biome["name"]} ({top_lang}) | WEATHER: {weather}</text>
  <text x="24" y="64" font-family="monospace" font-size="11" fill="#cbd5e1">🏰 REPOS: {user_data.get("public_repos", 0)}  👾 ISSUES: {open_issues}  👑 PRs: {open_prs}  ⭐ FOLLOWERS: {user_data.get("followers", 0)}</text>

  <!-- Elementos del mundo -->
  {"".join(elements)}

  <!-- Suelo Pixel Art -->
  <rect x="0" y="230" width="820" height="6" fill="{biome["grass"]}"/>
  <rect x="0" y="236" width="820" height="39" fill="{biome["ground"]}"/>
</svg>'''

os.makedirs("dist", exist_ok=True)
with open("dist/gitworld.svg", "w", encoding="utf-8") as f:
    f.write(svg_content)
print("gitworld.svg generado con éxito.")
