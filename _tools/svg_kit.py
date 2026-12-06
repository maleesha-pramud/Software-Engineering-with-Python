"""Tiny SVG helper in the vault's house style (matches Phase 4 pictures).

    from svg_kit import Svg
    s = Svg(820, 300, "Title")
    s.box(30, 100, 130, 70, "Bold line", "small line", color="blue")
    s.arrow(160, 135, 330, 135, "label")
    s.save("AI Engineering Notes/Images/ai-x.svg")
"""
import math, pathlib
from xml.sax.saxutils import escape

FONT = "Segoe UI,Helvetica,Arial,sans-serif"
INK, MUTED, LINE = "#1F2933", "#5B6672", "#5B6672"
COLORS = {  # name: (fill, stroke)
    "blue": ("#DCEBFA", "#2F6FB0"), "green": ("#DDF3E4", "#2E8B57"),
    "purple": ("#EAE3F8", "#7452B8"), "yellow": ("#FFF4C2", "#B58900"),
    "red": ("#FBE0E0", "#C94343"), "grey": ("#EEF1F4", "#8A96A3"),
    "orange": ("#FDE8D7", "#C8691C"), "teal": ("#D8F1F1", "#1F8A8A"),
}
STROKE = {k: v[1] for k, v in COLORS.items()}


class Svg:
    def __init__(self, w, h, title=None):
        self.w, self.h, self.parts = w, h, []
        self.parts.append(f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" '
                          f'fill="#FBFCFD" stroke="#D5DAE0"/>')
        if title:
            self.text(w / 2, 30, title, size=18, bold=True)

    def text(self, x, y, s, size=12, bold=False, color=INK, anchor="middle", italic=False):
        color = STROKE.get(color, color)
        extra = ' font-style="italic"' if italic else ""
        self.parts.append(
            f'<text xml:space="preserve" x="{x}" y="{y}" font-family="{FONT}" '
            f'font-size="{size}" text-anchor="{anchor}" fill="{color}" '
            f'font-weight="{700 if bold else 400}"{extra}>{escape(str(s))}</text>')

    def rect(self, x, y, w, h, color="blue", rx=8, dash=False, width=1.6):
        fill, stroke = COLORS[color]
        d = ' stroke-dasharray="6 5"' if dash else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"{d}/>')

    def box(self, x, y, w, h, title, *lines, color="blue", size=12, dash=False):
        self.rect(x, y, w, h, color, dash=dash)
        n = 1 + len(lines)
        top = y + h / 2 - (n - 1) * 9 + 4
        self.text(x + w / 2, top, title, size=size, bold=True)
        for i, ln in enumerate(lines, 1):
            self.text(x + w / 2, top + 18 * i, ln, size=size - 0.5)

    def line(self, x1, y1, x2, y2, color=LINE, dash=False, width=1.8):
        color = STROKE.get(color, color)
        d = ' stroke-dasharray="6 5"' if dash else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                          f'stroke="{color}" stroke-width="{width}"{d}/>')

    def arrow(self, x1, y1, x2, y2, label=None, color=LINE, dash=False,
              label_color=None, dx=0, dy=-6):
        self.line(x1, y1, x2, y2, color, dash)
        a = math.atan2(y2 - y1, x2 - x1)
        p = [(x2, y2)] + [(x2 - 9 * math.cos(a + s), y2 - 9 * math.sin(a + s))
                          for s in (0.4, -0.4)]
        c = STROKE.get(color, color)
        self.parts.append('<polygon points="' + " ".join(f"{px:.1f},{py:.1f}" for px, py in p)
                          + f'" fill="{c}"/>')
        if label:
            self.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, label, size=11, bold=True,
                      color=label_color or MUTED)

    def path(self, d, color=LINE, width=2.2, fill="none", dash=False):
        color = STROKE.get(color, color)
        dd = ' stroke-dasharray="6 5"' if dash else ""
        self.parts.append(f'<path d="{d}" stroke="{color}" stroke-width="{width}" '
                          f'fill="{fill}"{dd}/>')

    def circle(self, cx, cy, r, color="blue"):
        fill, stroke = COLORS[color]
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="1.6"/>')

    def note(self, s):
        self.text(self.w / 2, self.h - 20, s, size=11.5, color=MUTED)

    def save(self, rel):
        root = pathlib.Path(__file__).resolve().parent.parent
        out = root / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" '
                       f'height="{self.h}" viewBox="0 0 {self.w} {self.h}">\n'
                       + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8", newline="\n")
        print("wrote", rel)
