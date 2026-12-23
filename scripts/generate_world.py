import os
import json
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_ACTOR", "CrimsonKnight90")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API_BASE = "https://" + "api." + "github.com"

HEADERS = {
    "User-Agent": "GitWorld-Medieval-RPG",
    "Accept": "application/vnd.github.v3+json"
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

BIOMES = {
    "Python":     {"name": "Crimson Keep",    "sky": "#0D1117", "ground_top": "#2b0912", "ground_front": "#1a040a", "roof": "#DC143C", "roof_dark": "#880822", "accent": "#FFD700"},
    "C++":        {"name": "Iron Citadel",    "sky": "#0D1117", "ground_top": "#260a10", "ground_front": "#140408", "roof": "#b91c1c", "roof_dark": "#7f1d1d", "accent": "#FFD700"},
    "TypeScript": {"name": "Arcane Bastion",  "sky": "#0D1117", "ground_top": "#17153b", "ground_front": "#0d0c24", "roof": "#4f46e5", "roof_dark": "#312e81", "accent": "#38bdf8"},
    "JavaScript": {"name": "Sovereign Duchy", "sky": "#0D1117", "ground_top": "#2e1a05", "ground_front": "#1c0f02", "roof": "#d97706", "roof_dark": "#92400e", "accent": "#FFD700"},
    "Default":    {"name": "Crimson Kingdom", "sky": "#0D1117", "ground_top": "#2b0912", "ground_front": "#1a040a", "roof": "#DC143C", "roof_dark": "#880822", "accent": "#FFD700"},
}
biome = BIOMES.get(top_lang, BIOMES["Default"])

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

elements = []

for s in range(22):
    sx = (s * 43 + 17) % 810
    sy = (s * 29 + 12) % 130
    delay = (s % 4) * 0.6
    elements.append(f'<rect x="{sx}" y="{sy}" width="2" height="2" fill="#FFD700" class="twinkle" style="animation-delay:{delay}s"/>')

if weather == "SUNNY":
    elements.append('<rect x="736" y="26" width="28" height="28" fill="#FFD700"/>')
    elements.append('<rect x="732" y="30" width="36" height="20" fill="#fef08a" opacity="0.45"/>')
else:
    elements.append('<rect x="740" y="28" width="22" height="22" fill="#FFD700"/>')
    elements.append(f'<rect x="747" y="28" width="15" height="15" fill="{biome["sky"]}"/>')

if weather in ("RAIN", "SNOW"):
    p_color = "#DC143C" if weather == "RAIN" else "#f8fafc"
    p_w, p_h = (2, 7) if weather == "RAIN" else (3, 3)
    for i in range(26):
        px = (i * 33) % 820
        py = (i * 19) % 190
        delay = (i % 5) * 0.4
        elements.append(f'<rect x="{px}" y="{py}" width="{p_w}" height="{p_h}" fill="{p_color}" class="fall" style="animation-delay:{delay}s"/>')

def draw_medieval_building(x, base_y, h, repo_name, style_idx):
    fw, dx, dy = 46, 16, -10
    top_y = base_y - h
    stone_front, stone_side, stone_trim = "#334155", "#1e293b", "#475569"

    parts = [
        f'<polygon points="{x},{base_y} {x+fw},{base_y} {x+fw},{top_y} {x},{top_y}" fill="{stone_front}"/>',
        f'<polygon points="{x+fw},{base_y} {x+fw+dx},{base_y+dy} {x+fw+dx},{top_y+dy} {x+fw},{top_y}" fill="{stone_side}"/>'
    ]

    for sy in range(top_y + 14, base_y - 10, 16):
        parts.append(f'<rect x="{x+4}" y="{sy}" width="12" height="4" fill="{stone_trim}" opacity="0.6"/>')
        parts.append(f'<rect x="{x+26}" y="{sy+6}" width="14" height="4" fill="{stone_trim}" opacity="0.6"/>')

    if style_idx % 2 == 0:
        parts.append(f'<polygon points="{x},{top_y} {x+fw},{top_y} {x+fw+dx},{top_y+dy} {x+dx},{top_y+dy}" fill="#0f172a"/>')
        for ax in (x, x + 18, x + 36):
            parts.append(f'<rect x="{ax}" y="{top_y-7}" width="10" height="7" fill="{stone_front}"/>')
            parts.append(f'<rect x="{ax}" y="{top_y-9}" width="10" height="2" fill="{biome["accent"]}"/>')
        parts.append(f'<polygon points="{x+fw},{top_y} {x+fw+dx},{top_y+dy} {x+fw+dx},{top_y+dy-7} {x+fw},{top_y-7}" fill="{stone_side}"/>')
        parts.append(f'<rect x="{x+18}" y="{top_y+6}" width="10" height="22" fill="{biome["roof"]}"/>')
        parts.append(f'<polygon points="{x+18},{top_y+28} {x+23},{top_y+33} {x+28},{top_y+28}" fill="{biome["roof"]}"/>')
        parts.append(f'<rect x="{x+21}" y="{top_y+11}" width="4" height="8" fill="{biome["accent"]}"/>')
    else:
        roof_h = 26
        peak_x = x + fw // 2
        peak_y = top_y - roof_h
        parts.append(f'<polygon points="{x},{top_y} {x+fw},{top_y} {peak_x},{peak_y}" fill="{stone_trim}"/>')
        parts.append(f'<polygon points="{peak_x},{peak_y} {x+fw},{top_y} {x+fw+dx},{top_y+dy} {peak_x+dx},{peak_y+dy}" fill="{biome["roof"]}"/>')
        parts.append(f'<polygon points="{x-3},{top_y+2} {peak_x},{peak_y-2} {x+fw+3},{top_y+2} {x+fw},{top_y+4} {peak_x},{peak_y+2} {x},{top_y+4}" fill="{biome["roof_dark"]}"/>')
        parts.append(f'<rect x="{peak_x-1}" y="{peak_y-8}" width="3" height="8" fill="{biome["accent"]}"/>')

    for wy in range(top_y + 16, base_y - 24, 22):
        if style_idx % 2 == 0 and wy < top_y + 34:
            continue
        for wx in (x + 10, x + 28):
            parts.append(f'<rect x="{wx}" y="{wy}" width="7" height="11" fill="#0D1117"/>')
            parts.append(f'<rect x="{wx+1}" y="{wy+2}" width="5" height="8" fill="{biome["accent"]}"/>')

    door_x, door_y = x + 17, base_y - 16
    parts.append(f'<rect x="{door_x}" y="{door_y}" width="12" height="16" fill="#451a03"/>')
    parts.append(f'<rect x="{door_x+2}" y="{door_y+2}" width="8" height="14" fill="#78350f"/>')
    parts.append(f'<rect x="{door_x-5}" y="{door_y+5}" width="2" height="6" fill="#92400e"/>')
    parts.append(f'<rect x="{door_x-6}" y="{door_y+2}" width="4" height="4" fill="#FFD700" class="flicker"/>')
    parts.append(f'<text x="{x + fw // 2 + 4}" y="264" font-family="monospace" font-size="10" fill="#C9D1D9" text-anchor="middle">{repo_name[:10]}</text>')
    return "".join(parts)

active_repos = [r for r in repos if not r.get("fork")][:8]
for idx, repo in enumerate(active_repos):
    stars = repo.get("stargazers_count", 0)
    size_score = min(55, repo.get("size", 0) // 65)
    height = min(122, max(54, 54 + stars * 14 + size_score))
    bx = 36 + idx * 94
    elements.append(draw_medieval_building(bx, 232, height, repo["name"], idx))

elements.append(
    '<g class="knight-walk">'
    '<rect x="114" y="216" width="6" height="12" fill="#DC143C"/>'
    '<rect x="118" y="214" width="10" height="12" fill="#94a3b8"/>'
    '<rect x="120" y="216" width="6" height="6" fill="#DC143C"/>'
    '<rect x="118" y="206" width="10" height="8" fill="#cbd5e1"/>'
    '<rect x="124" y="209" width="4" height="2" fill="#FFD700"/>'
    '<rect x="119" y="202" width="6" height="4" fill="#DC143C"/>'
    '<rect x="130" y="208" width="2" height="14" fill="#f8fafc"/>'
    '<rect x="128" y="218" width="6" height="2" fill="#FFD700"/>'
    '<rect x="119" y="226" width="3" height="6" fill="#475569"/>'
    '<rect x="124" y="226" width="3" height="6" fill="#475569"/>'
    '</g>'
)

for p in range(open_prs):
    jx = 70 + (p * 185) % 680
    elements.append(
        f'<g class="float" style="animation-delay:{p * 0.5}s">'
        f'<rect x="{jx}" y="68" width="22" height="12" fill="#FFD700"/>'
        f'<rect x="{jx}" y="63" width="5" height="5" fill="#fef08a"/>'
        f'<rect x="{jx + 8}" y="61" width="6" height="7" fill="#fef08a"/>'
        f'<rect x="{jx + 17}" y="63" width="5" height="5" fill="#fef08a"/>'
        f'<rect x="{jx + 4}" y="72" width="3" height="3" fill="#DC143C"/>'
        f'<rect x="{jx + 15}" y="72" width="3" height="3" fill="#DC143C"/>'
        f'</g>'
    )

for m in range(open_issues):
    mx = 180 + m * 105
    elements.append(
        f'<g class="patrol" style="animation-delay:{m * 0.3}s">'
        f'<rect x="{mx}" y="218" width="18" height="14" fill="#DC143C"/>'
        f'<rect x="{mx + 3}" y="214" width="12" height="4" fill="#ff4d6d"/>'
        f'<rect x="{mx + 4}" y="222" width="3" height="4" fill="#FFD700"/>'
        f'<rect x="{mx + 11}" y="222" width="3" height="4" fill="#FFD700"/>'
        f'</g>'
    )

XMLNS = "http://" + "www.w3.org" + "/2000/svg"
total_stars = sum(r.get("stargazers_count", 0) for r in repos)

svg_lines = [
    f'<svg width="820" height="280" viewBox="0 0 820 280" shape-rendering="crispEdges" xmlns="{XMLNS}">',
    '<style>',
    '@keyframes patrol { 0%, 100% { transform: translateX(0px); } 50% { transform: translateX(22px); } }',
    '@keyframes knightWalk { 0% { transform: translateX(0px); } 50% { transform: translateX(520px); } 100% { transform: translateX(0px); } }',
    '@keyframes float { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-7px); } }',
    '@keyframes fall { 0% { transform: translateY(-10px); opacity: 0.9; } 100% { transform: translateY(232px); opacity: 0; } }',
    '@keyframes flicker { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }',
    '@keyframes twinkle { 0%, 100% { opacity: 0.2; } 50% { opacity: 0.9; } }',
    '.patrol { animation: patrol 2.6s infinite steps(4); }',
'.knight-walk { animation: knightWalk 18s linear infinite; }',
    '.float { animation: float 3s ease-in-out infinite; }',
    '.fall { animation: fall 2.4s linear infinite; }',
    '.flicker { animation: flicker 0.9s infinite steps(2); }',
    '.twinkle { animation: twinkle 2.8s infinite steps(2); }',
    '</style>',
    f'<rect x="0" y="0" width="820" height="280" fill="{biome["sky"]}"/>',
    f'<polygon points="0,232 820,232 820,246 0,246" fill="{biome["ground_top"]}"/>',
    f'<polygon points="0,246 820,246 820,280 0,280" fill="{biome["ground_front"]}"/>',
    *elements,
    f'<text x="18" y="26" font-family="monospace" font-size="13" fill="{biome["accent"]}">{USER} // {biome["name"]} ({top_lang})</text>',
    f'<text x="18" y="44" font-family="monospace" font-size="11" fill="#C9D1D9">Repos:{len(active_repos)} Stars:{total_stars} Issues:{open_issues} PRs:{open_prs} Weather:{weather}</text>',
    '</svg>',
]

os.makedirs("dist", exist_ok=True)
with open("dist/gitworld.svg", "w", encoding="utf-8") as f:
    f.write("\n".join(svg_lines))