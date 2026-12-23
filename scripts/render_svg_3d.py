import html

XMLNS = "http://www.w3.org/2000/svg"


def iso_project(gx: float, gy: float, gz: float, origin_x: float = 440, origin_y: float = 165):
    """Proyección isométrica clásica (2:1) con Z hacia arriba."""
    sx = origin_x + (gx - gy) * 0.866
    sy = origin_y + (gx + gy) * 0.5 - gz
    return round(sx, 1), round(sy, 1)


def _tower_poly(gx, gy, w, d, h, ox, oy):
    p000 = iso_project(gx, gy, 0, ox, oy)
    p100 = iso_project(gx + w, gy, 0, ox, oy)
    p110 = iso_project(gx + w, gy + d, 0, ox, oy)
    p010 = iso_project(gx, gy + d, 0, ox, oy)

    p001 = iso_project(gx, gy, h, ox, oy)
    p101 = iso_project(gx + w, gy, h, ox, oy)
    p111 = iso_project(gx + w, gy + d, h, ox, oy)
    p011 = iso_project(gx, gy + d, h, ox, oy)

    pts = lambda ps: " ".join(f"{x},{y}" for x, y in ps)
    return p000, p100, p110, p010, p001, p101, p111, p011, pts


def draw_tower(repo_name, stars, size_kb, gx, gy, idx, biome, ox=450, oy=135):
    w = 34
    d = 34
    h = min(115, max(42, 42 + stars * 12 + min(45, size_kb // 80)))
    p000, p100, p110, p010, p001, p101, p111, p011, pts = _tower_poly(gx, gy, w, d, h, ox, oy)

    # Sombra proyectada en el suelo
    sh_a = iso_project(gx + w, gy, 0, ox, oy)
    sh_b = iso_project(gx + w + h * 0.35, gy + h * 0.15, 0, ox, oy)
    sh_c = iso_project(gx + w + h * 0.35, gy + d + h * 0.15, 0, ox, oy)
    sh_d = iso_project(gx, gy + d, 0, ox, oy)

    # Techo piramidal / cúpula VIP
    apex_x, apex_y = iso_project(gx + w * 0.5, gy + d * 0.5, h + 24, ox, oy)
    safe_name = html.escape(repo_name[:12])
    label_x, label_y = iso_project(gx + w * 0.5, gy + d + 14, 0, ox, oy)

    parts = [
        f'<polygon points="{pts([sh_a, sh_b, sh_c, sh_d])}" fill="#000000" opacity="0.32"/>',
        # Cara frontal izquierda (iluminada)
        f'<polygon points="{pts([p010, p110, p111, p011])}" fill="{biome["wall_mid"]}" stroke="#0F172A" stroke-width="1"/>',
        # Cara frontal derecha (sombra)
        f'<polygon points="{pts([p100, p110, p111, p101])}" fill="{biome["wall_dark"]}" stroke="#0F172A" stroke-width="1"/>',
        # Cornisa dorada
        f'<polygon points="{pts([p001, p101, p111, p011])}" fill="url(#goldGrad)"/>',
        # Cubierta piramidal
        f'<polygon points="{pts([p011, p111])}" fill="none"/>',
        f'<polygon points="{p011[0]},{p011[1]} {p111[0]},{p111[1]} {apex_x},{apex_y}" fill="{biome["roof_mid"]}"/>',
        f'<polygon points="{p111[0]},{p111[1]} {p101[0]},{p101[1]} {apex_x},{apex_y}" fill="{biome["roof_dark"]}"/>',
        f'<polygon points="{p001[0]},{p001[1]} {p011[0]},{p011[1]} {apex_x},{apex_y}" fill="{biome["roof_light"]}"/>',
        # Estandarte / pináculo
        f'<line x1="{apex_x}" y1="{apex_y}" x2="{apex_x}" y2="{apex_y - 12}" stroke="{biome["accent"]}" stroke-width="2"/>',
        f'<polygon points="{apex_x},{apex_y - 12} {apex_x + 9},{apex_y - 9} {apex_x},{apex_y - 6}" fill="{biome["roof_light"]}" class="flag-wave"/>',
        # Ventana luminosa
        f'<rect x="{(p010[0] + p110[0]) * 0.5 - 3}" y="{(p011[1] + p110[1]) * 0.5 - 8}" width="6" height="10" fill="{biome["accent"]}" filter="url(#vipGlow)"/>',
        # Etiqueta
        f'<text x="{label_x}" y="{label_y}" font-family="ui-monospace, monospace" font-size="9.5" fill="#E2E8F0" text-anchor="middle">{safe_name}</text>',
    ]
    if stars > 0:
        parts.append(
            f'<text x="{apex_x}" y="{apex_y - 16}" font-family="ui-monospace, monospace" font-size="9" fill="{biome["accent"]}" text-anchor="middle">★{stars}</text>'
        )
    return "\n".join(parts)


def build_svg(user, biome, top_lang, weather, repos, total_stars, open_issues, open_prs):
    active_repos = [r for r in repos if not r.get("fork")][:7]

    # Coordenadas en grilla isométrica (2 filas escalonadas para profundidad real)
    slots = [
        (-130, 10), (-55, -25), (20, 10), (95, -25),
        (-95, 65), (-10, 55), (75, 65),
    ]

    render_items = []
    for idx, repo in enumerate(active_repos):
        gx, gy = slots[idx % len(slots)]
        depth_key = gx + gy
        svg_node = draw_tower(
            repo["name"],
            repo.get("stargazers_count", 0),
            repo.get("size", 0),
            gx,
            gy,
            idx,
            biome,
        )
        render_items.append((depth_key, svg_node))

    # Ordenar de atrás hacia adelante (Z-order)
    render_items.sort(key=lambda item: item[0])
    towers_svg = "\n".join(node for _, node in render_items)

    # Plataforma isométrica VIP
    plat_n = iso_project(-190, -85, 0, 450, 135)
    plat_e = iso_project(175, -85, 0, 450, 135)
    plat_s = iso_project(175, 145, 0, 450, 135)
    plat_w = iso_project(-190, 145, 0, 450, 135)
    plat_pts = " ".join(f"{x},{y}" for x, y in (plat_n, plat_e, plat_s, plat_w))

    # Partículas / clima
    fx = []
    for i in range(28):
        px = (i * 37 + 13) % 880
        py = (i * 23 + 9) % 240
        if weather == "SNOW":
            fx.append(f'<circle cx="{px}" cy="{py}" r="2" fill="#F8FAFC" opacity="0.75" class="fall"/>')
        elif weather == "RAIN":
            fx.append(f'<rect x="{px}" y="{py}" width="1.5" height="9" fill="{biome["glow"]}" opacity="0.55" class="fall"/>')
        else:
            fx.append(f'<rect x="{px}" y="{py}" width="2" height="2" fill="{biome["accent"]}" class="twinkle" style="animation-delay:{(i % 5) * 0.4}s"/>')

    # Coronas flotantes (PRs) y slimes (Issues)
    prs_svg = []
    for p in range(min(4, open_prs)):
        cx = 160 + p * 185
        prs_svg.append(
            f'<g class="float" style="animation-delay:{p * 0.45}s">'
            f'<polygon points="{cx},66 {cx+8},54 {cx+16},66 {cx+24},54 {cx+32},66 {cx+30},78 {cx+2},78" fill="url(#goldGrad)" filter="url(#vipGlow)"/>'
            f'</g>'
        )

    slimes_svg = []
    for m in range(min(5, open_issues)):
        sx = 250 + m * 95
        slimes_svg.append(
            f'<g class="patrol" style="animation-delay:{m * 0.35}s">'
            f'<ellipse cx="{sx}" cy="272" rx="13" ry="9" fill="{biome["roof_mid"]}" filter="url(#vipGlow)"/>'
            f'<circle cx="{sx-4}" cy="270" r="2" fill="{biome["accent"]}"/>'
            f'<circle cx="{sx+4}" cy="270" r="2" fill="{biome["accent"]}"/>'
            f'</g>'
        )

    safe_user = html.escape(user)
    safe_biome = html.escape(biome["name"])
    safe_lang = html.escape(top_lang)

    return f"""<svg width="900" height="320" viewBox="0 0 900 320" xmlns="{XMLNS}">
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{biome["sky_top"]}"/>
      <stop offset="100%" stop-color="{biome["sky_bottom"]}"/>
    </linearGradient>
    <linearGradient id="goldGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFF3B0"/>
      <stop offset="50%" stop-color="#FFD700"/>
      <stop offset="100%" stop-color="#B45309"/>
    </linearGradient>
    <filter id="vipGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    @keyframes float {{ 0%,100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-8px); }} }}
    @keyframes patrol {{ 0%,100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(18px); }} }}
    @keyframes fall {{ 0% {{ transform: translateY(-20px); opacity:0.8; }} 100% {{ transform: translateY(290px); opacity:0; }} }}
    @keyframes twinkle {{ 0%,100% {{ opacity:0.2; }} 50% {{ opacity:0.95; }} }}
    @keyframes flagWave {{ 0%,100% {{ transform: skewY(0deg); }} 50% {{ transform: skewY(-8deg); }} }}
    .float {{ animation: float 3.2s ease-in-out infinite; }}
    .patrol {{ animation: patrol 2.8s ease-in-out infinite; }}
    .fall {{ animation: fall 2.6s linear infinite; }}
    .twinkle {{ animation: twinkle 2.5s ease-in-out infinite; }}
    .flag-wave {{ transform-box: fill-box; transform-origin: left center; animation: flagWave 1.4s ease-in-out infinite; }}
  </style>

  <!-- Fondo y viñeta -->
  <rect width="900" height="320" rx="14" fill="url(#skyGrad)"/>
  <rect x="1" y="1" width="898" height="318" rx="13" fill="none" stroke="{biome["roof_mid"]}" stroke-opacity="0.55" stroke-width="1.5"/>

  <!-- Clima -->
  {"".join(fx)}

  <!-- Isla isométrica VIP -->
  <polygon points="{plat_pts}" fill="{biome["ground_top"]}" stroke="{biome["accent"]}" stroke-opacity="0.35" stroke-width="1.2"/>

  <!-- Torres ordenadas por profundidad -->
  {towers_svg}

  <!-- PRs y Issues -->
  {"".join(prs_svg)}
  {"".join(slimes_svg)}

  <!-- HUD superior -->
  <rect x="18" y="16" width="864" height="34" rx="8" fill="#0D1117" fill-opacity="0.78" stroke="#30363D"/>
  <text x="32" y="38" font-family="ui-monospace, monospace" font-size="13" font-weight="700" fill="url(#goldGrad)">
    {safe_user} // {safe_biome} [{safe_lang}]
  </text>
  <text x="868" y="38" font-family="ui-monospace, monospace" font-size="11" fill="#C9D1D9" text-anchor="end">
    REPOS {len(active_repos)} · ★ {total_stars} · ISSUES {open_issues} · PRs {open_prs} · {weather}
  </text>
</svg>
"""