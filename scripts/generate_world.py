import os
import json
import base64
import urllib.request
from datetime import datetime, timezone

from world_themes import BIOMES, DEFAULT_BIOME
from render_world import render_kingdom

try:
    from world_themes import ALIASES
except ImportError:
    ALIASES = {}

USER = os.environ.get("GITHUB_ACTOR", "CrimsonKnight90")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API = "https://api.github.com"
HEADERS = {"User-Agent": "GitWorld-Crimson-Realm", "Accept": "application/vnd.github+json"}
if TOKEN:
    HEADERS["Authorization"] = f"token {TOKEN}"


def fetch(url, default=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"[gitworld] aviso {url}: {e}")
        return default


now = datetime.now(timezone.utc)
user_data = fetch(f"{API}/users/{USER}", {}) or {}
repos = fetch(f"{API}/users/{USER}/repos?per_page=100&sort=pushed", []) or []
issues = fetch(f"{API}/search/issues?q=author:{USER}+type:issue+state:open", {}) or {}
prs = fetch(f"{API}/search/issues?q=author:{USER}+type:pr+state:open", {}) or {}
events = fetch(f"{API}/users/{USER}/events/public?per_page=100", []) or []

open_issues = min(9, issues.get("total_count", 0))
open_prs = min(6, prs.get("total_count", 0))
followers = user_data.get("followers", 0)

recent = 0
for ev in events:
    if ev.get("type") == "PushEvent":
        try:
            dt = datetime.strptime(ev["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if (now - dt).days <= 14:
                recent += 1
        except Exception:
            pass
if not events:
    for r in repos[:15]:
        p = r.get("pushed_at")
        if p:
            try:
                dt = datetime.strptime(p, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                if (now - dt).days <= 14:
                    recent += 1
            except Exception:
                pass

langs = {}
for r in repos:
    if r.get("language"):
        langs[r["language"]] = langs.get(r["language"], 0) + 1
top_lang = max(langs, key=langs.get) if langs else "Python"
biome = BIOMES.get(ALIASES.get(top_lang, top_lang), DEFAULT_BIOME)

weather = "SNOW" if now.month == 12 else ("SUNNY" if recent >= 4 else "STARLIGHT" if recent >= 1 else "RAIN")
active = [r for r in repos if not r.get("fork")]
total_stars = sum(r.get("stargazers_count", 0) for r in repos)
points = total_stars * 15 + len(active) * 8 + followers * 2 + recent * 6
level = 1 + points // 120
xp = int((points % 120) / 120 * 100)
updated = now.strftime("%d %b %Y")

os.makedirs("dist", exist_ok=True)
os.makedirs("docs", exist_ok=True)

W, H = 1000, 420
ss = max(1, int(os.environ.get("GITWORLD_SS", "1")))

CSS = """
.tw{animation:tw 2.6s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}
.emb{animation:emb 6s linear infinite}
@keyframes emb{0%{transform:translate(0,0);opacity:0}15%{opacity:.9}100%{transform:translate(-14px,-70px);opacity:0}}
.pulse{animation:pulse 4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pulse{0%,100%{opacity:.35;transform:scale(1)}50%{opacity:.85;transform:scale(1.06)}}
.sheen{animation:sheen 9s ease-in-out infinite}
@keyframes sheen{0%,72%{transform:translateX(-1100px)}88%,100%{transform:translateX(1100px)}}
.bub{animation:bub 5s ease-in-out infinite}
@keyframes bub{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
.bar{animation:bar 3.4s ease-in-out infinite}
@keyframes bar{0%,100%{opacity:.75}50%{opacity:1}}
.grain{animation:grain 6s steps(6) infinite}
@keyframes grain{0%{transform:translate(0,0)}20%{transform:translate(-4px,3px)}40%{transform:translate(3px,-4px)}
60%{transform:translate(-3px,-2px)}80%{transform:translate(4px,2px)}100%{transform:translate(0,0)}}
"""

TEXDEFS = '''<filter id="gwGrain" x="-6%" y="-6%" width="112%" height="112%">
<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="4" seed="17" stitchTiles="stitch" result="n"/>
<feColorMatrix in="n" type="saturate" values="0"/>
</filter>
<filter id="gwRelief" x="-6%" y="-6%" width="112%" height="112%">
<feTurbulence type="fractalNoise" baseFrequency="0.028 0.05" numOctaves="4" seed="9" stitchTiles="stitch" result="t"/>
<feDiffuseLighting in="t" surfaceScale="2.4" diffuseConstant="1" lighting-color="#FFE7C4" result="l">
<feDistantLight azimuth="235" elevation="58"/>
</feDiffuseLighting>
<feColorMatrix in="l" type="saturate" values="0" result="lg"/>
<feComposite in="lg" in2="SourceGraphic" operator="arithmetic" k1="1.08" k2="0" k3="0" k4="-0.04"/>
</filter>
<filter id="gwWeave" x="-6%" y="-6%" width="112%" height="112%">
<feTurbulence type="turbulence" baseFrequency="0.006 0.42" numOctaves="2" seed="4" stitchTiles="stitch" result="w"/>
<feColorMatrix in="w" type="saturate" values="0"/>
</filter>'''


def log(stage):
    print(f"[gitworld] render: {stage}", flush=True)


def fallback_svg():
    stars = "".join(f'<circle cx="{(i*137)%980+10}" cy="{(i*71)%200+60}" r="{0.8+(i%3)*0.5:.1f}" '
                    f'fill="#FFF3B0" class="tw" style="animation-delay:{(i%7)*0.3:.2f}s"/>' for i in range(40))
    return f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="El Reino Carmesi">
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#05060B"/><stop offset="60%" stop-color="#160714"/><stop offset="100%" stop-color="#4A1024"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FFF3B0"/><stop offset="50%" stop-color="#FFD700"/><stop offset="100%" stop-color="#B45309"/></linearGradient>
{TEXDEFS}</defs>
<style>{CSS}</style>
<rect width="{W}" height="{H}" rx="14" fill="url(#sky)"/>{stars}
<circle cx="800" cy="84" r="34" fill="#140609" stroke="#FF2A55" stroke-width="2.5" class="pulse"/>
<rect x="-20" y="-20" width="{W+40}" height="{H+40}" filter="url(#gwGrain)" opacity="0.10" style="mix-blend-mode:overlay" class="grain"/>
<text x="500" y="200" font-family="Georgia,serif" font-size="34" font-weight="700" fill="url(#gold)" text-anchor="middle">EL REINO CARMESÍ</text>
<text x="500" y="232" font-family="ui-monospace,monospace" font-size="13" fill="#E6D5B8" text-anchor="middle">{USER} · NV {level} · ★ {total_stars} · {len(active)} torres</text>
<text x="500" y="258" font-family="ui-monospace,monospace" font-size="11" fill="#A8968A" text-anchor="middle">el render 3D se hornea cada noche · entra al visor WebGL</text>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="none" stroke="url(#gold)" stroke-opacity="0.55" stroke-width="1.5"/>
</svg>'''


svg = None
try:
    png, meta = render_kingdom(repos, biome, weather, W, H, ss, progress=log)
    for path in ("dist/reino.png", "docs/reino.png"):
        with open(path, "wb") as f:
            f.write(png)
    b64 = base64.b64encode(png).decode("ascii")

    labels = []
    for t in meta["towers"]:
        if "screen" not in t:
            continue
        x, y = t["screen"]
        if not (30 < x < W - 30 and 70 < y < H - 60):
            continue
        name = t["name"][:12]
        wid = max(52, len(name) * 6.0 + 16)
        star = f' &#9733;{t["stars"]}' if t["stars"] else ""
        labels.append(f'<g><rect x="{x-wid/2:.1f}" y="{y-16:.1f}" width="{wid:.1f}" height="15" rx="4" '
                      f'fill="#0D1117" fill-opacity="0.78" stroke="#FFD700" stroke-opacity="0.35"/>'
                      f'<text x="{x:.1f}" y="{y-5:.1f}" font-family="ui-monospace,monospace" font-size="8.5" '
                      f'fill="#E6D5B8" text-anchor="middle">{name}{star}</text></g>')

    bubbles = []
    picks = [c for c in meta["chars"] if c["kind"] == "hero"][:1]
    picks += [c for c in meta["chars"] if c["kind"] == "folk"][:2]
    picks += [c for c in meta["chars"] if c["kind"] == "rival"][:1]
    for i, c in enumerate(picks):
        if "screen" not in c:
            continue
        x, y = c["screen"]
        if not (70 < x < W - 70 and 90 < y < H - 70):
            continue
        txt = c["line"][:34]
        wid = len(txt) * 5.0 + 20
        bx = min(max(x - wid / 2, 12), W - wid - 12)
        by = y - 44
        col = "#FFD700" if c["kind"] == "hero" else ("#A78BFA" if c["kind"] == "rival" else "#E6C878")
        bubbles.append(f'<g class="bub" style="animation-delay:{i*1.3:.1f}s">'
                       f'<rect x="{bx:.1f}" y="{by:.1f}" width="{wid:.1f}" height="22" rx="7" fill="#140A12" fill-opacity="0.94" stroke="{col}" stroke-opacity="0.75"/>'
                       f'<polygon points="{x-5:.1f},{by+22:.1f} {x+5:.1f},{by+22:.1f} {x:.1f},{by+29:.1f}" fill="#140A12" stroke="{col}" stroke-opacity="0.75"/>'
                       f'<text x="{bx+wid/2:.1f}" y="{by+14.5:.1f}" font-family="ui-monospace,monospace" font-size="8.5" fill="#EDE4D3" text-anchor="middle">{txt}</text></g>')

    embers = "".join(f'<circle cx="{380+(i*37)%260}" cy="{300+(i*13)%40}" r="{1.0+(i%3)*0.4:.1f}" '
                     f'fill="#FFB347" class="emb" style="animation-delay:{i*0.42:.2f}s"/>' for i in range(16))
    sparkles = "".join(f'<circle cx="{40+(i*149)%920}" cy="{60+(i*71)%150}" r="{0.8+(i%3)*0.5:.1f}" '
                       f'fill="#FFF3B0" class="tw" style="animation-delay:{(i%7)*0.35:.2f}s"/>' for i in range(22))
    xp_w = max(4, round(112 * xp / 100))
    wlabel = {"SNOW": "NEVADA ETERNA", "RAIN": "LLUVIA ARCANA", "STARLIGHT": "LUZ ESTELAR", "SUNNY": "CIELO IGNEO"}[weather]
    secs = meta.get("seconds", 0)

    svg = f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" role="img" aria-label="Render 3D del Reino Carmesi de {USER}">
<defs>
<clipPath id="frame"><rect x="0" y="0" width="{W}" height="{H}" rx="14"/></clipPath>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FFF3B0"/><stop offset="50%" stop-color="#FFD700"/><stop offset="100%" stop-color="#B45309"/></linearGradient>
<linearGradient id="sheenG" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#FFD700" stop-opacity="0"/><stop offset="50%" stop-color="#FFF3B0" stop-opacity="0.10"/><stop offset="100%" stop-color="#FFD700" stop-opacity="0"/></linearGradient>
<linearGradient id="scrim" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#07040A" stop-opacity="0.92"/><stop offset="100%" stop-color="#07040A" stop-opacity="0.55"/></linearGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
{TEXDEFS}
</defs>
<style>{CSS}</style>
<g clip-path="url(#frame)">
<image x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/>
<rect x="-20" y="-20" width="{W+40}" height="{H+40}" filter="url(#gwRelief)" opacity="0.16" style="mix-blend-mode:soft-light"/>
<rect x="-20" y="-20" width="{W+40}" height="{H+40}" filter="url(#gwWeave)" opacity="0.05" style="mix-blend-mode:overlay"/>
<rect x="-20" y="-20" width="{W+40}" height="{H+40}" filter="url(#gwGrain)" opacity="0.11" style="mix-blend-mode:overlay" class="grain"/>
{sparkles}{embers}
<circle cx="{W*0.82:.0f}" cy="{H*0.18:.0f}" r="{H*0.10:.0f}" fill="none" stroke="#FF2A55" stroke-width="1.4" class="pulse" filter="url(#glow)"/>
<rect x="-300" y="0" width="300" height="{H}" fill="url(#sheenG)" class="sheen"/>
{"".join(labels)}
{"".join(bubbles)}
<rect x="14" y="12" width="{W-28}" height="42" rx="10" fill="url(#scrim)" stroke="#3A2430"/>
<path d="M28,20 h20 v13 q0,10 -10,14 q-10,-4 -10,-14 Z" fill="#7A061D" stroke="#FFD700" stroke-width="1.2"/>
<line x1="38" y1="24" x2="38" y2="40" stroke="#FFD700" stroke-width="1.5"/><line x1="33" y1="28" x2="43" y2="28" stroke="#FFD700" stroke-width="1.5"/>
<text x="60" y="32" font-family="Georgia,'Times New Roman',serif" font-size="16" font-weight="700" fill="url(#gold)">{USER.upper()}</text>
<text x="60" y="46" font-family="ui-monospace,monospace" font-size="8.5" fill="#B8A88A">EL REINO CARMESI &#183; {biome["name"].upper()} &#183; {top_lang.upper()} &#183; RENDER 3D TEXTURIZADO</text>
<rect x="238" y="21" width="46" height="20" rx="6" fill="#241019" stroke="#FFD700" stroke-width="0.8"/>
<text x="261" y="35" font-family="ui-monospace,monospace" font-size="10" font-weight="700" fill="#FFD700" text-anchor="middle">NV {level}</text>
<text x="294" y="32" font-family="ui-monospace,monospace" font-size="7" fill="#B8A88A">XP</text>
<rect x="308" y="25" width="112" height="7" rx="3.5" fill="#241019" stroke="#3A2430" stroke-width="0.6"/>
<rect x="308" y="25" width="{xp_w}" height="7" rx="3.5" fill="url(#gold)" class="bar"/>
<text x="{W-30}" y="30" font-family="ui-monospace,monospace" font-size="11" fill="#E6D5B8" text-anchor="end">&#9733; {total_stars} &#183; TORRES {len(active[:7])} &#183; MISIONES {open_issues} &#183; PORTALES {open_prs}</text>
<text x="{W-30}" y="45" font-family="ui-monospace,monospace" font-size="9" fill="#B8A88A" text-anchor="end">{wlabel} &#183; {followers} ALIADOS &#183; 13 HABITANTES</text>
<rect x="14" y="{H-46}" width="{W-28}" height="32" rx="9" fill="url(#scrim)" stroke="#3A2430"/>
<text x="30" y="{H-26}" font-family="Georgia,serif" font-style="italic" font-size="10" fill="#E6C878">&#171;El c&#243;digo es mi espada; la constancia, mi armadura.&#187;</text>
<text x="{W-30}" y="{H-26}" font-family="ui-monospace,monospace" font-size="8.5" fill="#8B7A6E" text-anchor="end">rasterizador + texturas propias &#183; {secs}s &#183; {updated} &#183; GITWORLD v5</text>
</g>
<polygon points="16,10 22,16 16,22 10,16" fill="#FFD700" opacity="0.85"/><polygon points="{W-16},10 {W-10},16 {W-16},22 {W-22},16" fill="#FFD700" opacity="0.85"/>
<polygon points="16,{H-10} 22,{H-16} 16,{H-22} 10,{H-16}" fill="#FFD700" opacity="0.85"/><polygon points="{W-16},{H-10} {W-10},{H-16} {W-16},{H-22} {W-22},{H-16}" fill="#FFD700" opacity="0.85"/>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="none" stroke="url(#gold)" stroke-opacity="0.55" stroke-width="1.5"/>
<rect x="5" y="5" width="{W-10}" height="{H-10}" rx="11" fill="none" stroke="#DC143C" stroke-opacity="0.30"/>
</svg>'''
    print(f"[gitworld] render 3D texturizado listo en {secs}s · {meta.get('triangles',0)} triángulos")
except Exception as e:
    import traceback
    traceback.print_exc()
    print(f"[gitworld] usando tarjeta de respaldo: {e}")
    svg = fallback_svg()

for path in ("dist/gitworld.svg", "docs/gitworld.svg"):
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)

world = {
    "user": user_data.get("login", USER),
    "avatar": user_data.get("avatar_url", ""),
    "biome": biome["name"], "language": top_lang, "weather": weather,
    "level": level, "xp": xp, "total_stars": total_stars, "followers": followers,
    "open_issues": open_issues, "open_prs": open_prs, "updated": updated,
    "repos": [{
        "name": r["name"], "stars": r.get("stargazers_count", 0), "size": r.get("size", 0),
        "fork": r.get("fork", False), "language": r.get("language") or "Python",
        "description": r.get("description") or "Una torre del reino, forjada en código.",
        "url": r.get("html_url", f"https://github.com/{USER}/{r['name']}"),
        "pushed_at": r.get("pushed_at", ""),
    } for r in active[:8]],
}
with open("docs/world_data.json", "w", encoding="utf-8") as f:
    json.dump(world, f, indent=2, ensure_ascii=False)

print(f"[gitworld] NV {level} · {biome['name']} · {weather} · {len(world['repos'])} torres · ★{total_stars}")