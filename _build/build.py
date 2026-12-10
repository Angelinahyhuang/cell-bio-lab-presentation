"""Build week5_rnai_presentation.html from _build/template.html.

- Embeds the fonts in _build/fonts/ and every image in images/ as base64,
  so the deck works offline and can be emailed as one file.
- A missing image becomes a labeled placeholder instead of failing.
- Draws the bar chart as inline SVG from the data below.

Run from the presentation folder:  python3 _build/build.py
"""
import base64
import hashlib
import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
IMAGES = ROOT / "images"
FONTS = HERE / "fonts"
OUT = ROOT / "week5_rnai_presentation.html"

MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}

# Chart data: exactly as reported (no rounding)
CONTROL = [("1", 26), ("2", 15), ("3", 34)]
RNAI = [("1", 11), ("2", 8), ("3", 5)]
MEAN_CONTROL, MEAN_RNAI = "25.0", "8.0"

GRAY, GREEN, VOID = "#9da3a6", "#3DDC84", "#030504"


def fonts_css() -> str:
    """One @font-face per unique file; variable fonts get a weight range."""
    by_file = {}
    for line in (FONTS / "manifest.txt").read_text().splitlines():
        fam, style, wt, fn = line.split("|")
        data = (FONTS / fn).read_bytes()
        key = (fam, style, hashlib.sha1(data).hexdigest())
        by_file.setdefault(key, {"data": data, "weights": []})["weights"].append(int(wt))
    out = []
    for (fam, style, _), v in by_file.items():
        w = v["weights"]
        weight = f"{min(w)} {max(w)}" if len(w) > 1 else str(w[0])
        b64 = base64.b64encode(v["data"]).decode("ascii")
        out.append(f"@font-face {{ font-family: '{fam}'; font-style: {style}; font-weight: {weight}; "
                   f"font-display: block; src: url(data:font/woff2;base64,{b64}) format('woff2'); }}")
    return "\n".join(out)


def img_tag(attrs: str) -> str:
    a = dict(re.findall(r'(\w+)="([^"]*)"', attrs))
    src, cls, style, alt = a.get("src", ""), a.get("class", ""), a.get("style", ""), a.get("alt", "")
    path = IMAGES / src
    if path.is_file():
        uri = f"data:{MIME.get(path.suffix.lower(), 'application/octet-stream')};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
        return f'<img src="{uri}" class="{cls}" style="{style}" alt="{html.escape(alt)}">'
    print(f"  ! missing image: images/{src} -> placeholder")
    return f'<div class="ph {cls}" role="img" aria-label="missing image">Image missing:<br>images/{html.escape(src)}</div>'


def bar(x, y, w, h, r, fill, extra=""):
    """Bar with rounded top corners only."""
    return (f'<path d="M{x},{y + h} V{y + r} Q{x},{y} {x + r},{y} H{x + w - r} Q{x + w},{y} {x + w},{y + r} V{y + h} Z" '
            f'fill="{fill}" {extra}/>')


def chart() -> str:
    W, H = 920, 610
    base, top, ymax = 500, 40, 40
    k = (base - top) / ymax
    y = lambda v: base - v * k
    bw, gap, ggap, x0 = 92, 22, 90, 100
    gw = 3 * bw + 2 * gap
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Bar chart: visible GFP nuclei per worm, control 26, 15, 34; gfp RNAi 11, 8, 5">',
         '<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10" result="b"/>'
         '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>']
    for t in range(0, ymax + 1, 10):
        s.append(f'<line x1="80" x2="{W}" y1="{y(t)}" y2="{y(t)}" stroke="{"#3a4a42" if t == 0 else "#142019"}" stroke-width="2"/>')
        s.append(f'<text x="62" y="{y(t) + 9}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="26" fill="#6f7c75">{t}</text>')
    labels = []
    groups = [(CONTROL, x0, GRAY, MEAN_CONTROL, 'CONTROL (L4440)'), (RNAI, x0 + gw + ggap, GREEN, MEAN_RNAI, None)]
    for data, gx, col, mean, name in groups:
        for i, (lab, v) in enumerate(data):
            bx = gx + i * (bw + gap)
            extra = 'filter="url(#glow)"' if col == GREEN else 'opacity=".9"'
            s.append(bar(bx, y(v), bw, v * k, 10, col, extra))
            labels.append(f'<text x="{bx + bw / 2}" y="{y(v) - 14}" text-anchor="middle" font-family="Instrument Serif, serif" font-size="52" fill="{col}">{v}</text>')
            s.append(f'<text x="{bx + bw / 2}" y="{base + 40}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="24" fill="#6f7c75">{lab}</text>')
        mv = float(mean)
        x1, x2 = gx - 12, gx + gw + 12
        s.append(f'<line x1="{x1}" x2="{x2}" y1="{y(mv)}" y2="{y(mv)}" stroke="#e9efe9" stroke-width="3" stroke-dasharray="10 8" opacity=".85"/>')
        labels.append(f'<text x="{x2 + 12}" y="{y(mv) + 9}" font-family="JetBrains Mono, monospace" font-size="26" fill="{col}">mean {mean}</text>')
        cx = gx + gw / 2
        label = name if name else '<tspan font-style="italic">gfp</tspan> RNAi'
        s.append(f'<text x="{cx}" y="{base + 92}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="28" letter-spacing="2" fill="{col}">{label}</text>')
    s.append(f'<g style="paint-order:stroke;stroke:{VOID};stroke-width:10px;stroke-linejoin:round">')
    s.extend(labels)
    s.append("</g></svg>")
    return "".join(s)


def main():
    t = (HERE / "template.html").read_text(encoding="utf-8")
    t = t.replace("{{FONTS}}", fonts_css())
    t = re.sub(r"\{\{IMG ([^}]*)\}\}", lambda m: img_tag(m.group(1)), t)
    t = t.replace("{{CHART}}", chart())
    assert "{{" not in t, "unreplaced token"
    OUT.write_text(t, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
