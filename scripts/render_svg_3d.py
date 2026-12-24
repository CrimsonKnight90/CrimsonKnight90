"""El Reino Carmesí — isla flotante animada con caballero, aldeanos y rivales."""
import html
import random

XMLNS = "http://www.w3.org/2000/svg"
from world_themes import LANG_GLOW

WEATHER_LABEL = {
    "SNOW": "NEVADA ETERNA", "RAIN": "LLUVIA ARCANA",
    "STARLIGHT": "LUZ ESTELAR", "SUNNY": "CIELO IGNEO",
}

CSS = """
.tw{animation:tw 2.4s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}
.aur1{animation:aur 16s ease-in-out infinite alternate}
.aur2{animation:aur 22s ease-in-out infinite alternate-reverse}
@keyframes aur{from{transform:translateX(-26px)}to{transform:translateX(26px)}}
.shoot{animation:shoot 9s linear infinite}
@keyframes shoot{0%,86%{transform:translate(0,0);opacity:0}88%{opacity:1}96%,100%{transform:translate(-240px,130px);opacity:0}}
.bob{animation:bob 6s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
.pulse{animation:pulse 3s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pulse{0%,100%{opacity:.6;transform:scale(1)}50%{opacity:1;transform:scale(1.14)}}
.flame{animation:flame .9s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
@keyframes flame{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.3) scaleX(.85)}}
.flick{animation:flick 4s ease-in-out infinite}
@keyframes flick{0%,100%{opacity:.85}45%{opacity:1}60%{opacity:.65}}
.flag{animation:flag 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:left center}
@keyframes flag{0%,100%{transform:skewY(0)}50%{transform:skewY(-7deg)}}
.sway{animation:sway 5s ease-in-out infinite;transform-box:fill-box;transform-origin:top center}
@keyframes sway{0%,100%{transform:rotate(-2deg)}50%{transform:rotate(2deg)}}
.runes{animation:runes 14s linear infinite}
@keyframes runes{to{stroke-dashoffset:-120}}
.flow{animation:flow 1.2s linear infinite}
@keyframes flow{to{stroke-dashoffset:-32}}
.drop{animation:drop 1.8s linear infinite}
@keyframes drop{0%{transform:translateY(0);opacity:.9}100%{transform:translateY(66px);opacity:0}}
.fog{animation:fog 18s ease-in-out infinite alternate}
@keyframes fog{from{transform:translateX(-18px)}to{transform:translateX(18px)}}
.ff{animation:ff 7s ease-in-out infinite}
@keyframes ff{0%,100%{transform:translate(0,0);opacity:.2}25%{opacity:.9}50%{transform:translate(9px,-12px);opacity:.5}75%{opacity:.9}}
.smoke{animation:smoke 4s linear infinite}
@keyframes smoke{0%{transform:translateY(0);opacity:.45}100%{transform:translateY(-26px);opacity:0}}
.snow{animation:snow 7s linear infinite}
@keyframes snow{0%{transform:translateY(-20px)}100%{transform:translateY(400px)}}
.rain{animation:rain 1.1s linear infinite}
@keyframes rain{0%{transform:translateY(-30px)}100%{transform:translateY(410px)}}
.cloud{animation:cloud 40s ease-in-out infinite alternate}
@keyframes cloud{from{transform:translateX(-30px)}to{transform:translateX(30px)}}
.knight{animation:patrol 9s ease-in-out infinite}
@keyframes patrol{0%,100%{transform:translateX(-32px)}50%{transform:translateX(32px)}}
.step{animation:step .55s ease-in-out infinite;transform-box:fill-box;transform-origin:top center}
@keyframes step{0%,100%{transform:rotate(-14deg)}50%{transform:rotate(14deg)}}
.arm{animation:arm 1.5s ease-in-out infinite;transform-box:fill-box;transform-origin:left bottom}
@keyframes arm{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(10deg)}}
.hammer{animation:hammer 1.1s ease-in-out infinite;transform-box:fill-box;transform-origin:left bottom}
@keyframes hammer{0%,60%,100%{transform:rotate(-52deg)}75%{transform:rotate(12deg)}}
.spark{animation:spark 1.1s ease-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes spark{0%,70%{opacity:0;transform:scale(.3)}78%{opacity:1;transform:scale(1.2)}100%{opacity:0;transform:scale(.5)}}
.cape{animation:cape 2.2s ease-in-out infinite;transform-box:fill-box;transform-origin:top right}
@keyframes cape{0%,100%{transform:skewX(0deg)}50%{transform:skewX(9deg)}}
.taunt{animation:taunt 2.6s ease-in-out infinite;transform-box:fill-box;transform-origin:left bottom}
@keyframes taunt{0%,100%{transform:rotate(0deg)}45%{transform:rotate(-40deg)}60%{transform:rotate(-30deg)}}
.walkv{animation:walkv 11s ease-in-out infinite}
@keyframes walkv{0%,100%{transform:translateX(0)}50%{transform:translateX(46px)}}
.breathe{animation:breathe 2.6s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom center}
@keyframes breathe{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.04)}}
"""


def esc(s):
    return html.escape(str(s))


def _building(r, x, by, idx, biome, rng):
    name = esc(r["name"][:10])
    stars = r.get("stargazers_count", 0)
    size = r.get("size", 0)
    glow = LANG_GLOW.get(r.get("language") or "", biome["accent"])
    w = 26 + (idx % 3) * 3
    h = min(70, 30 + stars * 7 + min(26, size // 150))
    top = by - h
    x0, x1 = x - w / 2, x + w / 2
    p = [f'<line x1="{x}" y1="{by}" x2="450" y2="262" stroke="#4A2433" stroke-width="2.5" stroke-dasharray="4 5" opacity="0.55"/>']
    p.append(f'<rect x="{x0}" y="{top}" width="{w}" height="{h}" fill="url(#stoneGrad)" stroke="#0B0609" stroke-width="1"/>')
    kind = idx % 3
    if kind == 0:
        p.append(f'<polygon points="{x0-3},{top} {x1+3},{top} {x},{top-16}" fill="url(#roofGrad)" stroke="#0B0609" stroke-width="0.8"/>')
        p.append(f'<circle cx="{x}" cy="{top-18}" r="2" fill="#FFD700"/>')
        roof_top = top - 16
    elif kind == 1:
        p.append(f'<polygon points="{x0-5},{top} {x1+5},{top} {x},{top-12}" fill="url(#roofGrad)" stroke="#0B0609" stroke-width="0.8"/>')
        p.append(f'<rect x="{x+w/4}" y="{top-16}" width="4" height="10" fill="#241019"/>')
        p.append(f'<circle cx="{x+w/4+2}" cy="{top-20}" r="3" fill="#6B5A66" class="smoke" style="animation-delay:{rng.uniform(0,2):.1f}s"/>')
        p.append(f'<circle cx="{x+w/4+4}" cy="{top-24}" r="2.2" fill="#6B5A66" class="smoke" style="animation-delay:{rng.uniform(1,3):.1f}s"/>')
        roof_top = top - 12
    else:
        for mx in (x0, x - 3.5, x1 - 7):
            p.append(f'<rect x="{mx}" y="{top-6}" width="7" height="7" fill="url(#stoneGrad)" stroke="#0B0609" stroke-width="0.7"/>')
        p.append(f'<polygon points="{x-8},{top-6} {x+8},{top-6} {x},{top-18}" fill="url(#roofGrad)"/>')
        roof_top = top - 18
    p.append(f'<rect x="{x-6}" y="{top+h*0.35}" width="5" height="8" rx="1.5" fill="{glow}" filter="url(#glow)" class="flick" style="animation-delay:{rng.uniform(0,3):.1f}s"/>')
    if h > 46:
        p.append(f'<rect x="{x+2}" y="{top+h*0.6}" width="5" height="8" rx="1.5" fill="{glow}" filter="url(#glow)" class="flick" style="animation-delay:{rng.uniform(0,3):.1f}s"/>')
    p.append(f'<rect x="{x-3}" y="{by-9}" width="6" height="9" fill="#0B0609"/>')
    if stars > 0:
        p.append(f'<text x="{x}" y="{roof_top-6}" font-family="ui-monospace,monospace" font-size="8" fill="#FFD700" text-anchor="middle">&#9733;{stars}</text>')
    p.append(f'<text x="{x}" y="{by+11}" font-family="ui-monospace,monospace" font-size="8" fill="#D8C9A8" text-anchor="middle">{name}</text>')
    return "\n".join(p)


def _folk():
    """Caballero carmesí, aldeanos con oficios y caballeros rivales."""
    return """
<!-- Herrería: yunque + herrero -->
<g transform="translate(392,272)">
  <ellipse cx="0" cy="4" rx="9" ry="2.5" fill="#000" opacity="0.3"/>
  <path d="M-6,0 L6,0 L4,-4 L-4,-4 Z" fill="#2A1A22"/><rect x="-2" y="-7" width="4" height="3" fill="#3A2430"/>
  <g transform="translate(-13,-2) scale(0.82)">
    <ellipse cx="0" cy="17" rx="6" ry="2" fill="#000" opacity="0.3"/>
    <rect x="-3.5" y="0" width="7" height="10" rx="2" fill="#8B5A2B"/>
    <circle cx="0" cy="-4" r="3.2" fill="#D9A87C"/><path d="M-3.4,-5.6 q3.4,-3 6.8,0" fill="#4A5D3A"/>
    <rect x="-4" y="10" width="3" height="6" fill="#3A2A1A" class="step"/>
    <rect x="1" y="10" width="3" height="6" fill="#3A2A1A" class="step" style="animation-delay:-.28s"/>
    <g class="hammer"><line x1="3" y1="2" x2="11" y2="-2" stroke="#6B4A2A" stroke-width="1.6"/><rect x="10" y="-4.5" width="4" height="4" rx="1" fill="#6B7280"/></g>
  </g>
  <g class="spark"><circle cx="0" cy="-8" r="1.4" fill="#FFD700"/><circle cx="4" cy="-11" r="1" fill="#FFB347"/><circle cx="-4" cy="-10" r="0.9" fill="#FFF3B0"/></g>
</g>

<!-- Alquimista junto al caldero -->
<g transform="translate(516,272)">
  <ellipse cx="6" cy="4" rx="8" ry="2.5" fill="#000" opacity="0.3"/>
  <path d="M0,0 q6,-8 12,0 Z" fill="#241019"/><ellipse cx="6" cy="-1" rx="6" ry="2" fill="#7DD3FC" opacity="0.75" filter="url(#glow)" class="flick"/>
  <circle cx="6" cy="-8" r="2" fill="#7DD3FC" opacity="0.4" class="smoke"/>
  <circle cx="8" cy="-12" r="1.5" fill="#7DD3FC" opacity="0.3" class="smoke" style="animation-delay:1.6s"/>
  <g transform="translate(-8,-2) scale(0.82)">
    <ellipse cx="0" cy="17" rx="6" ry="2" fill="#000" opacity="0.3"/>
    <rect x="-3.5" y="0" width="7" height="10" rx="2" fill="#4C1D95"/>
    <circle cx="0" cy="-4" r="3.2" fill="#D9A87C"/><path d="M-4,-4 q4,-6 8,0 Z" fill="#6D28D9"/>
    <rect x="-4" y="10" width="3" height="6" fill="#2E1065"/><rect x="1" y="10" width="3" height="6" fill="#2E1065"/>
    <g class="arm"><line x1="3" y1="2" x2="10" y2="0" stroke="#D9A87C" stroke-width="1.8"/></g>
  </g>
</g>

<!-- Aldeana con cesta -->
<g class="walkv"><g transform="translate(340,278) scale(0.8)">
  <ellipse cx="0" cy="17" rx="6" ry="2" fill="#000" opacity="0.3"/>
  <rect x="-3.5" y="0" width="7" height="10" rx="2" fill="#A8642A" class="breathe"/>
  <circle cx="0" cy="-4" r="3.2" fill="#D9A87C"/><path d="M-4.2,-5 q4.2,-4 8.4,0 Z" fill="#DC143C"/>
  <rect x="-4" y="10" width="3" height="6" fill="#5A3A1A" class="step"/>
  <rect x="1" y="10" width="3" height="6" fill="#5A3A1A" class="step" style="animation-delay:-.28s"/>
  <rect x="-6" y="3" width="12" height="5" rx="1.5" fill="#8B6914" stroke="#FFD700" stroke-width="0.5"/>
  <circle cx="-2" cy="3" r="1.4" fill="#DC143C"/><circle cx="2" cy="3" r="1.4" fill="#FFD700"/>
</g></g>

<!-- Caballero Carmesí patrullando el portón -->
<g class="knight"><g transform="translate(450,272)">
  <ellipse cx="0" cy="17" rx="8" ry="2.6" fill="#000" opacity="0.38"/>
  <path d="M-3.5,-1 L-8,11 L-3.5,10 Z" fill="#7A061D" class="cape"/>
  <rect x="-4" y="-1" width="8" height="12" rx="2.5" fill="#B0142E" stroke="#FFD700" stroke-width="0.7" class="breathe"/>
  <rect x="-4" y="4" width="8" height="1.6" fill="#FFD700" opacity="0.85"/>
  <circle cx="0" cy="-6" r="3.8" fill="#8B1024" stroke="#FFD700" stroke-width="0.7"/>
  <rect x="-2.6" y="-6.8" width="5.2" height="1.6" fill="#FFD700" filter="url(#glow)"/>
  <path d="M0,-10 q3,-4 1.5,-7" stroke="#FF2A55" stroke-width="1.8" fill="none" class="flag"/>
  <g class="arm"><line x1="4" y1="2" x2="10" y2="-9" stroke="#E6E9F0" stroke-width="2"/><line x1="3" y1="3" x2="7" y2="1" stroke="#FFD700" stroke-width="1.8"/><circle cx="10" cy="-9" r="1" fill="#FFF3B0" filter="url(#glow)" class="tw"/></g>
  <path d="M-6,1 q-4,4 0,8 q4,-4 0,-8 Z" fill="#7A061D" stroke="#FFD700" stroke-width="0.6"/>
  <rect x="-4.5" y="11" width="3.2" height="6" fill="#5A0F22" class="step"/>
  <rect x="1.3" y="11" width="3.2" height="6" fill="#5A0F22" class="step" style="animation-delay:-.28s"/>
</g></g>

<!-- Caballeros rivales en las rocas flotantes -->
<g class="bob"><g transform="translate(300,296) scale(0.78)">
  <ellipse cx="0" cy="17" rx="7" ry="2.4" fill="#000" opacity="0.35"/>
  <path d="M3.5,-1 L8,11 L3.5,10 Z" fill="#2E1065" class="cape"/>
  <rect x="-4" y="-1" width="8" height="12" rx="2.5" fill="#3B3550" stroke="#A78BFA" stroke-width="0.7"/>
  <circle cx="0" cy="-6" r="3.8" fill="#2A2438" stroke="#A78BFA" stroke-width="0.7"/>
  <rect x="-2.6" y="-6.8" width="5.2" height="1.6" fill="#A78BFA" filter="url(#glow)"/>
  <g class="taunt"><line x1="-4" y1="2" x2="-11" y2="-8" stroke="#C4B5FD" stroke-width="2"/><line x1="-3" y1="3" x2="-7" y2="1" stroke="#A78BFA" stroke-width="1.8"/></g>
  <rect x="-4.5" y="11" width="3.2" height="6" fill="#1E1B2E"/><rect x="1.3" y="11" width="3.2" height="6" fill="#1E1B2E"/>
</g></g>
<g class="bob" style="animation-delay:-2s"><g transform="translate(608,290) scale(0.72)">
  <ellipse cx="0" cy="17" rx="7" ry="2.4" fill="#000" opacity="0.35"/>
  <rect x="-4" y="-1" width="8" height="12" rx="2.5" fill="#28323F" stroke="#38BDF8" stroke-width="0.7"/>
  <circle cx="0" cy="-6" r="3.8" fill="#1C2733" stroke="#38BDF8" stroke-width="0.7"/>
  <rect x="-2.6" y="-6.8" width="5.2" height="1.6" fill="#38BDF8" filter="url(#glow)"/>
  <g class="arm" style="animation-delay:-.7s"><line x1="4" y1="2" x2="10" y2="-8" stroke="#BAE6FD" stroke-width="2"/></g>
  <rect x="-4.5" y="11" width="3.2" height="6" fill="#131C24"/><rect x="1.3" y="11" width="3.2" height="6" fill="#131C24"/>
</g></g>
"""


def build_svg(user, biome, top_lang, weather, repos, total_stars, open_issues,
              open_prs, level=1, xp=0, followers=0, updated=""):
    rng = random.Random(user)
    active = [r for r in repos if not r.get("fork")][:6]
    slots = [(300, 252), (345, 238), (555, 238), (600, 252), (372, 266), (528, 266)]

    stars = []
    for i in range(44):
        sx, sy = rng.uniform(12, 888), rng.uniform(8, 195)
        stars.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{rng.uniform(0.6,1.6):.1f}" fill="#F5E9D0" class="tw" style="animation-delay:{rng.uniform(0,3):.1f}s"/>')

    buildings = "\n".join(_building(r, *slots[i], i, biome, rng) for i, r in enumerate(active))

    fireflies = []
    for i in range(10):
        fx, fy = rng.uniform(255, 645), rng.uniform(205, 300)
        fireflies.append(f'<circle cx="{fx:.0f}" cy="{fy:.0f}" r="1.6" fill="{biome["accent"]}" filter="url(#glow)" class="ff" style="animation-delay:{rng.uniform(0,6):.1f}s"/>')

    fx = []
    if weather == "SNOW":
        for i in range(26):
            fx.append(f'<circle cx="{rng.uniform(10,890):.0f}" cy="{rng.uniform(-40,0):.0f}" r="{rng.uniform(1.3,2.4):.1f}" fill="#F8FAFC" opacity="0.8" class="snow" style="animation-delay:{rng.uniform(0,7):.1f}s;animation-duration:{rng.uniform(5,9):.1f}s"/>')
    elif weather == "RAIN":
        for i in range(22):
            rx = rng.uniform(10, 890)
            fx.append(f'<line x1="{rx:.0f}" y1="{rng.uniform(-30,0):.0f}" x2="{rx-2:.0f}" y2="{rng.uniform(6,12):.0f}" stroke="{biome["glow"]}" stroke-width="1.3" opacity="0.5" class="rain" style="animation-delay:{rng.uniform(0,1.1):.1f}s"/>')
    elif weather == "STARLIGHT":
        for i in range(14):
            fx.append(f'<circle cx="{rng.uniform(10,890):.0f}" cy="{rng.uniform(8,180):.0f}" r="{rng.uniform(1,2):.1f}" fill="{biome["accent"]}" class="tw" style="animation-delay:{rng.uniform(0,2):.1f}s"/>')

    xp_w = max(4, round(110 * max(0, min(100, xp)) / 100))
    wlabel = WEATHER_LABEL.get(weather, weather)
    safe_user = esc(user).upper()

    return f"""<svg width="900" height="380" viewBox="0 0 900 380" xmlns="{XMLNS}" role="img" aria-label="El Reino Carmesi de {esc(user)}">
<defs>
<linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{biome["sky_top"]}"/><stop offset="70%" stop-color="#12060F"/><stop offset="100%" stop-color="{biome["sky_bottom"]}"/></linearGradient>
<linearGradient id="goldGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FFF3B0"/><stop offset="50%" stop-color="#FFD700"/><stop offset="100%" stop-color="#B45309"/></linearGradient>
<linearGradient id="roofGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{biome["roof_light"]}"/><stop offset="100%" stop-color="{biome["roof_dark"]}"/></linearGradient>
<linearGradient id="stoneGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#3A2433"/><stop offset="100%" stop-color="#1C1020"/></linearGradient>
<linearGradient id="rockGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#241019"/><stop offset="100%" stop-color="#07040A"/></linearGradient>
<linearGradient id="islandGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#3A1220"/><stop offset="100%" stop-color="{biome["ground_top"]}"/></linearGradient>
<linearGradient id="fallGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#FFD700"/><stop offset="100%" stop-color="#FFD700" stop-opacity="0"/></linearGradient>
<linearGradient id="emberGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FF2A55"/><stop offset="100%" stop-color="#FFD700"/></linearGradient>
<linearGradient id="auroraGrad" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#FF2A55"/><stop offset="55%" stop-color="#B45309"/><stop offset="100%" stop-color="#FFD700"/></linearGradient>
<radialGradient id="moonHalo"><stop offset="0%" stop-color="#FF2A55" stop-opacity="0.35"/><stop offset="60%" stop-color="#FF2A55" stop-opacity="0.12"/><stop offset="100%" stop-color="#FF2A55" stop-opacity="0"/></radialGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="7"/></filter>
<filter id="bigblur" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="12"/></filter>
</defs>
<style>{CSS}</style>

<rect width="900" height="380" rx="14" fill="url(#skyGrad)"/>
{"".join(stars)}
<path d="M-60,120 C150,60 320,150 520,90 S820,120 960,70" fill="none" stroke="url(#auroraGrad)" stroke-width="26" opacity="0.3" filter="url(#bigblur)" class="aur1"/>
<path d="M-60,160 C200,110 420,180 640,120 S880,150 960,110" fill="none" stroke="url(#auroraGrad)" stroke-width="16" opacity="0.2" filter="url(#bigblur)" class="aur2"/>
<g class="shoot"><line x1="820" y1="40" x2="856" y2="22" stroke="#FFF3B0" stroke-width="1.6" opacity="0.9"/><circle cx="820" cy="40" r="2" fill="#FFF3B0" filter="url(#glow)"/></g>
<ellipse cx="180" cy="120" rx="110" ry="16" fill="#2A1220" opacity="0.35" filter="url(#soft)" class="cloud"/>
<ellipse cx="680" cy="170" rx="130" ry="14" fill="#2A1220" opacity="0.3" filter="url(#soft)" class="cloud" style="animation-delay:-20s"/>

<circle cx="742" cy="96" r="52" fill="url(#moonHalo)"/>
<circle cx="742" cy="96" r="30" fill="#140609"/>
<circle cx="742" cy="96" r="30" fill="none" stroke="url(#emberGrad)" stroke-width="2.5" filter="url(#glow)" class="pulse" style="animation-duration:5s"/>
<path d="M726,74 A30,30 0 0,1 764,86" fill="none" stroke="#FF2A55" stroke-width="1.2" opacity="0.5"/>

<polygon points="235,258 250,266 440,308 450,310 460,308 650,266 665,258 640,276 588,292 540,308 492,322 450,332 414,320 368,304 316,286 262,272" fill="url(#rockGrad)" stroke="#000000" stroke-opacity="0.4"/>
<path d="M450,332 L440,308 M450,332 L540,308 M450,332 L368,304" stroke="#000000" stroke-opacity="0.3" fill="none"/>
<path d="M235,258 Q240,252 250,250 L440,208 Q450,206 460,208 L650,250 Q660,252 665,258 Q660,264 650,266 L460,308 Q450,310 440,308 L250,266 Q240,264 235,258 Z" fill="url(#islandGrad)" stroke="{biome["accent"]}" stroke-opacity="0.3" stroke-width="1.2"/>
<polygon points="392,293 397,300 392,307 387,300" fill="#FFD700" filter="url(#glow)" class="pulse"/>
<polygon points="508,299 513,306 508,313 503,306" fill="#FF2A55" filter="url(#glow)" class="pulse" style="animation-delay:1s"/>
<polygon points="450,319 455,326 450,333 445,326" fill="#FFD700" filter="url(#glow)" class="pulse" style="animation-delay:2s"/>
<polygon points="560,283 564,290 560,297 556,290" fill="#FF2A55" filter="url(#glow)" class="pulse" style="animation-delay:0.5s"/>
<g class="bob"><polygon points="290,306 300,298 310,304 304,314 292,313" fill="url(#rockGrad)"/><polygon points="300,304 303,308 300,312 297,308" fill="#FFD700" filter="url(#glow)"/></g>
<g class="bob" style="animation-delay:-2s"><polygon points="598,300 608,293 618,299 612,308 600,307" fill="url(#rockGrad)"/><polygon points="608,299 611,303 608,307 605,303" fill="#FF2A55" filter="url(#glow)"/></g>
<g class="bob" style="animation-delay:-4s"><polygon points="514,318 522,313 529,318 524,325 516,324" fill="url(#rockGrad)"/></g>
<path d="M612,266 C616,290 610,310 606,334" fill="none" stroke="url(#fallGrad)" stroke-width="3" stroke-dasharray="6 10" class="flow"/>
<path d="M288,268 C284,292 290,312 294,330" fill="none" stroke="url(#fallGrad)" stroke-width="2" stroke-dasharray="5 9" class="flow" style="animation-delay:-0.6s"/>
<circle cx="610" cy="270" r="2" fill="#FFD700" class="drop"/>
<circle cx="606" cy="278" r="1.5" fill="#FFD700" class="drop" style="animation-delay:0.9s"/>
<circle cx="290" cy="272" r="1.5" fill="#FFD700" class="drop" style="animation-delay:0.4s"/>

<ellipse cx="450" cy="260" rx="62" ry="10" fill="#000000" opacity="0.3"/>
<rect x="386" y="176" width="24" height="82" fill="url(#stoneGrad)" stroke="#0B0609"/>
<rect x="490" y="176" width="24" height="82" fill="url(#stoneGrad)" stroke="#0B0609"/>
<polygon points="382,176 414,176 398,150" fill="url(#roofGrad)" stroke="#0B0609" stroke-width="0.8"/>
<polygon points="486,176 518,176 502,150" fill="url(#roofGrad)" stroke="#0B0609" stroke-width="0.8"/>
<circle cx="398" cy="147" r="2" fill="#FFD700"/><circle cx="502" cy="147" r="2" fill="#FFD700"/>
<rect x="394" y="200" width="6" height="10" rx="2" fill="#FFC966" filter="url(#glow)" class="flick"/>
<rect x="498" y="200" width="6" height="10" rx="2" fill="#FFC966" filter="url(#glow)" class="flick" style="animation-delay:1.4s"/>
<rect x="410" y="168" width="80" height="90" fill="url(#stoneGrad)" stroke="#0B0609"/>
<rect x="412" y="160" width="7" height="9" fill="url(#stoneGrad)"/><rect x="424" y="160" width="7" height="9" fill="url(#stoneGrad)"/><rect x="436" y="160" width="7" height="9" fill="url(#stoneGrad)"/><rect x="448" y="160" width="7" height="9" fill="url(#stoneGrad)"/><rect x="460" y="160" width="7" height="9" fill="url(#stoneGrad)"/><rect x="472" y="160" width="7" height="9" fill="url(#stoneGrad)"/><rect x="483" y="160" width="7" height="9" fill="url(#stoneGrad)"/>
<rect x="414" y="176" width="10" height="26" fill="#7A061D" stroke="#FFD700" stroke-width="0.6" class="sway"/>
<rect x="476" y="176" width="10" height="26" fill="#7A061D" stroke="#FFD700" stroke-width="0.6" class="sway" style="animation-delay:-2.5s"/>
<polygon points="419,184 422,189 419,194 416,189" fill="#FFD700"/><polygon points="481,184 484,189 481,194 478,189" fill="#FFD700"/>
<rect x="428" y="118" width="44" height="50" fill="url(#stoneGrad)" stroke="#0B0609"/>
<rect x="430" y="110" width="6" height="9" fill="url(#stoneGrad)"/><rect x="441" y="110" width="6" height="9" fill="url(#stoneGrad)"/><rect x="452" y="110" width="6" height="9" fill="url(#stoneGrad)"/><rect x="463" y="110" width="6" height="9" fill="url(#stoneGrad)"/>
<polygon points="420,110 480,110 450,76" fill="url(#roofGrad)" stroke="#0B0609" stroke-width="0.8"/>
<circle cx="450" cy="72" r="3" fill="url(#goldGrad)" filter="url(#glow)"/>
<line x1="450" y1="72" x2="450" y2="56" stroke="#FFD700" stroke-width="1.5"/>
<polygon points="450,56 472,61 450,66" fill="#FF2A55" stroke="#FFD700" stroke-width="0.5" class="flag"/>
<rect x="444" y="130" width="12" height="18" rx="6" fill="#FFC966" filter="url(#glow)" class="flick" style="animation-delay:0.7s"/>
<rect x="424" y="190" width="9" height="16" rx="4" fill="#FFC966" filter="url(#glow)" class="flick"/>
<rect x="446" y="184" width="9" height="16" rx="4" fill="#FFC966" filter="url(#glow)" class="flick" style="animation-delay:2s"/>
<rect x="468" y="190" width="9" height="16" rx="4" fill="#FFC966" filter="url(#glow)" class="flick" style="animation-delay:1.2s"/>
<path d="M436,258 v-20 q14,-14 28,0 v20 Z" fill="#0A0508" stroke="#FFD700" stroke-width="0.8" stroke-opacity="0.8"/>
<line x1="443" y1="242" x2="443" y2="258" stroke="#3A2430"/><line x1="450" y1="239" x2="450" y2="258" stroke="#3A2430"/><line x1="457" y1="242" x2="457" y2="258" stroke="#3A2430"/>
<line x1="420" y1="246" x2="420" y2="232" stroke="#6B4A2A" stroke-width="2"/>
<line x1="480" y1="246" x2="480" y2="232" stroke="#6B4A2A" stroke-width="2"/>
<ellipse cx="420" cy="228" rx="3" ry="5" fill="#FFB347" filter="url(#glow)" class="flame"/>
<ellipse cx="480" cy="228" rx="3" ry="5" fill="#FFB347" filter="url(#glow)" class="flame" style="animation-delay:-0.4s"/>
<ellipse cx="420" cy="229" rx="1.4" ry="2.5" fill="#FFE9A0"/><ellipse cx="480" cy="229" rx="1.4" ry="2.5" fill="#FFE9A0"/>

{buildings}
{_folk()}

<ellipse cx="450" cy="260" rx="118" ry="24" fill="none" stroke="{biome["accent"]}" stroke-width="1.2" stroke-dasharray="3 9" opacity="0.35" class="runes"/>
<circle r="2.6" fill="#FFD700" filter="url(#glow)"><animateMotion dur="12s" repeatCount="indefinite" path="M332,260 a118,24 0 1,0 236,0 a118,24 0 1,0 -236,0"/></circle>
<circle r="2" fill="#FF2A55" filter="url(#glow)"><animateMotion dur="17s" repeatCount="indefinite" path="M332,260 a118,24 0 1,0 236,0 a118,24 0 1,0 -236,0"/></circle>
{"".join(fireflies)}
<ellipse cx="380" cy="300" rx="95" ry="13" fill="#1A0B14" opacity="0.55" filter="url(#soft)" class="fog"/>
<ellipse cx="540" cy="304" rx="85" ry="12" fill="#1A0B14" opacity="0.5" filter="url(#soft)" class="fog" style="animation-delay:-9s"/>
{"".join(fx)}

<rect x="16" y="14" width="868" height="40" rx="10" fill="#0D1117" fill-opacity="0.85" stroke="#3A2430"/>
<path d="M28,22 h20 v13 q0,10 -10,14 q-10,-4 -10,-14 Z" fill="#7A061D" stroke="#FFD700" stroke-width="1.2"/>
<line x1="38" y1="26" x2="38" y2="42" stroke="#FFD700" stroke-width="1.5"/><line x1="33" y1="30" x2="43" y2="30" stroke="#FFD700" stroke-width="1.5"/>
<text x="60" y="33" font-family="Georgia,'Times New Roman',serif" font-size="16" font-weight="700" fill="url(#goldGrad)">{safe_user}</text>
<text x="60" y="47" font-family="ui-monospace,monospace" font-size="8.5" fill="#B8A88A">EL REINO CARMESI &#183; {esc(biome["name"]).upper()} &#183; {esc(top_lang).upper()}</text>
<rect x="232" y="22" width="46" height="20" rx="6" fill="#241019" stroke="#FFD700" stroke-width="0.8"/>
<text x="255" y="36" font-family="ui-monospace,monospace" font-size="10" font-weight="700" fill="#FFD700" text-anchor="middle">NV {level}</text>
<text x="288" y="33" font-family="ui-monospace,monospace" font-size="7" fill="#B8A88A">XP</text>
<rect x="302" y="26" width="110" height="7" rx="3.5" fill="#241019" stroke="#3A2430" stroke-width="0.6"/>
<rect x="302" y="26" width="{xp_w}" height="7" rx="3.5" fill="url(#goldGrad)"/>
<text x="868" y="31" font-family="ui-monospace,monospace" font-size="11" fill="#E6D5B8" text-anchor="end">&#9733; {total_stars} &#183; TORRES {len(active)} &#183; MISIONES {open_issues} &#183; PORTALES {open_prs}</text>
<text x="868" y="46" font-family="ui-monospace,monospace" font-size="9" fill="#B8A88A" text-anchor="end">{wlabel} &#183; {followers} ALIADOS</text>

<rect x="16" y="342" width="868" height="26" rx="8" fill="#0D1117" fill-opacity="0.85" stroke="#3A2430"/>
<text x="30" y="359" font-family="Georgia,serif" font-style="italic" font-size="9.5" fill="#E6C878">&#171;El c&#243;digo es mi espada; la constancia, mi armadura.&#187;</text>
<text x="868" y="359" font-family="ui-monospace,monospace" font-size="8.5" fill="#8B7A6E" text-anchor="end">forjado {esc(updated)} &#183; GITWORLD v2</text>

<polygon points="16,10 22,16 16,22 10,16" fill="#FFD700" opacity="0.8"/><polygon points="884,10 890,16 884,22 878,16" fill="#FFD700" opacity="0.8"/>
<polygon points="16,358 22,364 16,370 10,364" fill="#FFD700" opacity="0.8"/><polygon points="884,358 890,364 884,370 878,364" fill="#FFD700" opacity="0.8"/>
<rect x="1" y="1" width="898" height="378" rx="14" fill="none" stroke="url(#goldGrad)" stroke-opacity="0.5" stroke-width="1.5"/>
<rect x="5" y="5" width="890" height="370" rx="11" fill="none" stroke="#DC143C" stroke-opacity="0.3"/>
</svg>"""