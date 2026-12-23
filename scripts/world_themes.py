BIOMES = {
    "Python": {
        "name": "Crimson Keep",
        "sky_top": "#05060B", "sky_bottom": "#2A0A18",
        "ground_top": "#2B0912", "ground_side": "#140409",
        "wall_light": "#475569", "wall_mid": "#334155", "wall_dark": "#1E293B",
        "roof_light": "#FF2A55", "roof_mid": "#DC143C", "roof_dark": "#7A061D",
        "accent": "#FFD700", "glow": "#FF4D6D",
    },
    "C++": {
        "name": "Iron Citadel",
        "sky_top": "#05060B", "sky_bottom": "#26080E",
        "ground_top": "#260A10", "ground_side": "#120307",
        "wall_light": "#64748B", "wall_mid": "#334155", "wall_dark": "#1E293B",
        "roof_light": "#EF4444", "roof_mid": "#B91C1C", "roof_dark": "#7F1D1D",
        "accent": "#FFD700", "glow": "#F87171",
    },
    "TypeScript": {
        "name": "Arcane Bastion",
        "sky_top": "#05060B", "sky_bottom": "#141238",
        "ground_top": "#17153B", "ground_side": "#0B0A1F",
        "wall_light": "#475569", "wall_mid": "#334155", "wall_dark": "#1E293B",
        "roof_light": "#6366F1", "roof_mid": "#4F46E5", "roof_dark": "#312E81",
        "accent": "#38BDF8", "glow": "#7DD3FC",
    },
    "JavaScript": {
        "name": "Sovereign Duchy",
        "sky_top": "#05060B", "sky_bottom": "#2E1A05",
        "ground_top": "#2E1A05", "ground_side": "#170C02",
        "wall_light": "#475569", "wall_mid": "#334155", "wall_dark": "#1E293B",
        "roof_light": "#F59E0B", "roof_mid": "#D97706", "roof_dark": "#92400E",
        "accent": "#FFD700", "glow": "#FDE047",
    },
}

ALIASES = {
    "C": "C++", "Shell": "Python", "Jupyter Notebook": "Python",
    "HTML": "JavaScript", "CSS": "JavaScript", "PowerShell": "Python",
}

DEFAULT_BIOME = BIOMES["Python"]

LANG_GLOW = {
    "Python": "#FFD700", "JavaScript": "#FDE047", "TypeScript": "#7DD3FC",
    "C++": "#F87171", "C": "#FCA5A5", "HTML": "#FF9A6B", "CSS": "#7DD3FC",
    "Shell": "#6EE7B7", "PowerShell": "#93C5FD",
}