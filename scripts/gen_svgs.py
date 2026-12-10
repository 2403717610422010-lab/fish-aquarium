import os
d = os.path.join("static", "images", "fish")
os.makedirs(d, exist_ok=True)
specs = {
    "goldfish.svg": ("#ff7b29", "#ffb347", "Goldfish"),
    "guppy.svg": ("#0ea5e9", "#f43f5e", "Guppy"),
    "betta.svg": ("#2563eb", "#ec4899", "Betta"),
    "molly.svg": ("#1e293b", "#64748b", "Molly"),
    "koi.svg": ("#f8fafc", "#ef4444", "Koi"),
    "angelfish.svg": ("#cbd5e1", "#0f172a", "Angelfish"),
    "neon_tetra.svg": ("#06b6d4", "#ef4444", "Neon Tetra"),
    "generic_fish.svg": ("#0284c7", "#38bdf8", "Fish"),
}
for fn, (c1, c2, lbl) in specs.items():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 72" width="120" height="72">'
        '<rect width="120" height="72" rx="12" fill="#e0f7fa"/>'
        f'<path d="M24,36 Q10,16 6,24 Q14,36 6,48 Q10,56 24,36 Z" fill="{c2}"/>'
        f'<path d="M48,20 Q60,6 74,18 Z" fill="{c2}" opacity="0.85"/>'
        f'<ellipse cx="60" cy="36" rx="34" ry="18" fill="{c1}" stroke="#0b4f6c" stroke-width="1.5"/>'
        f'<path d="M44,36 Q60,30 78,36" stroke="{c2}" stroke-width="4" fill="none" opacity="0.8"/>'
        '<circle cx="82" cy="31" r="3.5" fill="#ffffff"/>'
        '<circle cx="83" cy="31" r="1.8" fill="#0f172a"/>'
        f'<text x="60" y="65" font-family="sans-serif" font-size="9" font-weight="bold" fill="#0b4f6c" text-anchor="middle">{lbl}</text>'
        '</svg>'
    )
    with open(os.path.join(d, fn), "w", encoding="utf-8") as f:
        f.write(svg)
print("Generated SVG icons.")
