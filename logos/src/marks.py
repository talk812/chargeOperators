"""Operator marks, single source. Badge space 0..100 (the circle). Paths use only absolute M L C Q Z.

Each mark: bg, layers. Layer: dict(color, d) fill | + stroke=w | + evenodd=True | text layer dict(color, text, size, weight, italic).
`g(d)` maps a path drawn in the 0..100 glyph box into the inner 64% of the badge.
"""
import json, math, re

W = "#FFFFFF"
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def fmt(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def xform(d, s, tx, ty):
    out, nums, i = [], [], 0
    tokens = re.findall(r"[MLCQZ]|-?\d+(?:\.\d+)?", d)
    for t in tokens:
        if t in "MLCQZ":
            out.append(t)
            i = 0
        else:
            v = float(t)
            v = v * s + (tx if i % 2 == 0 else ty)
            out.append(fmt(v))
            i += 1
    return " ".join(out)


def g(d):
    return xform(d, 0.64, 18, 18)


def circle(cx, cy, r):
    k = 0.5523 * r
    return (f"M{fmt(cx + r)} {fmt(cy)} C{fmt(cx + r)} {fmt(cy + k)} {fmt(cx + k)} {fmt(cy + r)} {fmt(cx)} {fmt(cy + r)} "
            f"C{fmt(cx - k)} {fmt(cy + r)} {fmt(cx - r)} {fmt(cy + k)} {fmt(cx - r)} {fmt(cy)} "
            f"C{fmt(cx - r)} {fmt(cy - k)} {fmt(cx - k)} {fmt(cy - r)} {fmt(cx)} {fmt(cy - r)} "
            f"C{fmt(cx + k)} {fmt(cy - r)} {fmt(cx + r)} {fmt(cy - k)} {fmt(cx + r)} {fmt(cy)} Z")


def arc_pts(cx, cy, r, a0, a1, move=True):
    """Arc from a0 to a1 degrees (0 = +x, clockwise on screen since y goes down) as cubics."""
    segs = max(1, math.ceil(abs(a1 - a0) / 90))
    da = (a1 - a0) / segs
    out = []
    for n in range(segs):
        t0 = math.radians(a0 + n * da)
        t1 = math.radians(a0 + (n + 1) * da)
        k = 4 / 3 * math.tan((t1 - t0) / 4) * r
        p0 = (cx + r * math.cos(t0), cy + r * math.sin(t0))
        p3 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        c1 = (p0[0] - k * math.sin(t0), p0[1] + k * math.cos(t0))
        c2 = (p3[0] + k * math.sin(t1), p3[1] - k * math.cos(t1))
        if n == 0:
            out.append(("M" if move else "L") + f"{fmt(p0[0])} {fmt(p0[1])}")
        out.append(f"C{fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(p3[0])} {fmt(p3[1])}")
    return " ".join(out)


def ring_arc(cx, cy, r, w, a0, a1):
    """A thick arc band (filled), r = centre radius."""
    return arc_pts(cx, cy, r + w / 2, a0, a1) + " " + arc_pts(cx, cy, r - w / 2, a1, a0, move=False) + " Z"


def petal(cx, cy, angle, dist, rx, ry):
    """Ellipse rotated so its long axis points away from (cx,cy)."""
    a = math.radians(angle)
    ex, ey = cx + dist * math.cos(a), cy + dist * math.sin(a)
    pts = []
    k = 0.5523
    # ellipse in local frame (long axis along x), 4 cubics
    local = [(rx, 0), (rx, k * ry), (k * rx, ry), (0, ry), (-k * rx, ry), (-rx, k * ry), (-rx, 0),
             (-rx, -k * ry), (-k * rx, -ry), (0, -ry), (k * rx, -ry), (rx, -k * ry), (rx, 0)]
    def tr(p):
        return (ex + p[0] * math.cos(a) - p[1] * math.sin(a), ey + p[0] * math.sin(a) + p[1] * math.cos(a))
    P = [tr(p) for p in local]
    d = f"M{fmt(P[0][0])} {fmt(P[0][1])}"
    for i in range(1, 13, 3):
        d += " C" + " ".join(f"{fmt(P[j][0])} {fmt(P[j][1])}" for j in (i, i + 1, i + 2))
    return d + " Z"


def star(cx, cy, ro, ri, n=5, rot=-90):
    pts = []
    for i in range(2 * n):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return "M" + " L".join(f"{fmt(x)} {fmt(y)}" for x, y in pts) + " Z"


def F(color, d, **kw):
    return dict(color=color, d=d, **kw)


def T(color, text, size, weight="heavy", italic=False, dy=0):
    return dict(color=color, text=text, size=size, weight=weight, italic=italic, dy=dy)


MARKS = {
    # ---- batch 1 (approved) ----
    "tesla": ("#E31937", [
        F(W, g("M10 12 C34 3 66 3 90 12 L89 16 C66 8 34 8 11 16 Z")),
        F(W, g("M3 26 C30 16 70 16 97 26 C86 30 74 32 62 33 L38 33 C26 32 14 30 3 26 Z")),
        F(W, g("M35 36 L65 36 C59 38 57 42 56 48 L50 96 L44 48 C43 42 41 38 35 36 Z")),
    ]),
    "u-power": ("#017D87", [
        F(W, g("M20 0 L37 0 L37 46 C37 57 42 62 50 62 C58 62 63 57 63 46 L63 0 L80 0 L80 46 C80 68 69 78 50 78 C31 78 20 68 20 46 Z")),
        F("#FEC202", "M0 79.5 L100 79.5 L100 100 L0 100 Z"),
    ]),
    "evalue": ("#133656", [
        F(W, g("M4 10 L32 10 L54 70 L44 96 Z")),
        F("#F39A2B", g("M66 4 L96 4 L74 38 L88 38 L50 96 L60 52 L46 52 Z")),
    ]),
    "uspace": ("#0A0A0A", [
        F(W, g("M10 4 L30 4 L30 82 L70 82 L70 4 L90 4 L90 86 L82 96 L18 96 L10 86 Z")),
        F(W, g("M36 70 L47 70 L47 76 L36 76 Z M53 70 L64 70 L64 76 L53 76 Z")),
    ]),
    "tail": ("#DDFA46", [
        F("#5E5E64", g("M-6 58 C22 58 36 40 52 24 C64 12 78 6 106 6 L106 40 C84 40 72 48 60 62 C44 82 26 94 -6 94 Z")),
    ]),
    "dian-xiao-er": ("#241816", [
        F("#FCD202", g("M8 8 L66 8 L54 26 L26 26 L26 40 L8 40 Z")),
        F("#FCD202", g("M92 92 L34 92 L46 74 L74 74 L74 60 L92 60 Z")),
        F("#FCD202", g("M96 0 L70 40 L80 40 L8 100 L34 58 L24 58 L52 22 Z")),
    ]),
    "yes-charging": ("#39AB3C", [
        F(W, g(ring_arc(50, 50, 34, 12, 0, 320))),
        F(W, g("M84 44 L100 44 L100 56 L84 56 Z")),
        F(W, g("M41 30 L46 30 L46 40 L41 40 Z M54 30 L59 30 L59 40 L54 40 Z")),
        F(W, g("M36 40 L64 40 L64 54 C64 62 58 67 50 67 C42 67 36 62 36 54 Z M47 66 L53 66 L53 76 L47 76 Z")),
    ]),
    "evrun": ("#8CC63F", [
        F(W, g("M4 70 L4 56 C4 50 8 47 14 46 L26 30 C28 27 31 26 35 26 L64 26 C68 26 71 28 73 31 L84 46 C92 47 96 51 96 57 L96 70 Z"
               " M32 34 L26 45 L47 45 L47 34 Z M53 34 L53 45 L74 45 L67 36 C66 35 65 34 63 34 Z"), evenodd=True),
        F(W, g(circle(27, 68, 11) + " " + circle(73, 68, 11))),
    ]),
    "evbar": ("#1E1870", [
        F(W, g("M60 2 L22 56 L46 56 L34 98 L78 38 L54 38 L70 2 Z")),
        F(W, g("M74 76 L82 76 L82 68 L88 68 L88 76 L96 76 L96 82 L88 82 L88 90 L82 90 L82 82 L74 82 Z")),
    ]),
    "delta": ("#0087DC", [
        F(W, g("M50 6 L98 92 L2 92 Z M42 40 L68 80 L20 80 Z"), evenodd=True),
    ]),
    "icharging": ("#FFFFFF", [
        F("#C11919", g("M50 98 L18 64 C4 48 6 22 26 10 C42 0 62 2 76 12 C96 28 96 50 82 64 Z"
                       " M38 26 L38 70 L50 70 L50 56 L58 56 C68 56 74 48 74 40 C74 32 68 26 58 26 Z"
                       " M50 36 L57 36 C61 36 63 38 63 41 C63 44 61 46 57 46 L50 46 Z"), evenodd=True),
    ]),
    # ---- from the user's screenshot ----
    "starship": ("#FFFFFF", [
        F("#2B6FE0", g("M64 2 L22 58 L46 58 L32 98 L80 38 L56 38 L74 2 Z")),
    ]),
    "evez": ("#3FB3B0", [
        T("#F2E64B", "EVEZ", 31, italic=True),
    ]),
    # ---- batch 2 ----
    "fet-ev": ("#E2231A", [T(W, "FET", 30)]),
    "twn-taxi": ("#FBC600", [T("#111111", "55688", 27, italic=True)]),
    "palcom": ("#0B0B0B", [T("#5EE6D0", "EV", 38, weight="light")]),
    "teld": ("#FFFFFF", [
        F("#19A3E0", g("M2 20 L42 20 L62 0 L56 20 L98 20 L68 42 L58 42 L48 100 L40 42 L30 42 Z")),
    ]),
    "acon-eco": ("#FFFFFF", [
        F("#1E8FD0", g(ring_arc(34, 50, 26, 12, 40, 320))),
        F("#F08A1C", g(ring_arc(66, 54, 22, 10, -60, 240))),
        F("#F08A1C", g("M61 18 L71 18 L71 52 L61 52 Z")),
    ]),
    "jinpower": ("#FFFFFF", [
        F("#1E6FC8", g("M8 14 L52 14 L52 26 L36 26 L36 58 C36 74 26 84 12 84 L6 84 L6 72 L12 72 C20 72 24 66 24 58 L24 26 L8 26 Z")),
        F("#1E6FC8", g(ring_arc(66, 52, 22, 11, 0, 360))),
        F("#F7C21A", g("M38 74 L46 74 L46 64 L56 64 L56 74 L64 74 L64 82 L56 82 L56 92 L46 92 L46 82 L38 82 Z")),
    ]),
    "hiev": ("#0B4A52", [
        F("#3DBE8B", g("M12 6 L30 6 L50 30 L70 6 L88 6 L88 18 L56 46 L44 46 L12 18 Z")),
        F("#3DBE8B", g("M12 94 L30 94 L50 70 L70 94 L88 94 L88 82 L56 54 L44 54 L12 82 Z")),
    ]),
    "linbros": ("#1E9E9A", [
        F(W, g("M24 12 L76 12 C88 12 96 20 96 32 L96 40 L76 40 L76 32 L24 32 L24 68 L76 68 L76 60 L96 60 L96 68 C96 80 88 88 76 88 L24 88 C12 88 4 80 4 68 L4 32 C4 20 12 12 24 12 Z")),
        F(W, g("M36 44 L66 44 L66 56 L36 56 Z")),
    ]),
    "nio": ("#00B5C0", [
        F(W, g(ring_arc(50, 54, 36, 16, 180, 360))),
        F(W, g("M12 86 L50 58 L88 86 L76 98 L50 78 L24 98 Z")),
    ]),
    "noodoe": ("#3A0D5A", [
        F("#FF7A12", g("M16 96 L16 50 C16 24 30 8 50 8 C70 8 84 24 84 50 L84 96 L62 96 L62 50 C62 38 58 30 50 30 C42 30 38 38 38 50 L38 96 Z")),
    ]),
    "wincharge": ("#1E2A55", [
        F(W, g(" ".join(f"M{x} 74 L{x + 16} 74 L{x + 38} 28 L{x + 22} 28 Z" for x in (0, 26, 52)))),
    ]),
    "dara": ("#4DB39E", [
        F("#1F2A2A", g("M22 12 L74 12 C90 12 98 24 94 40 L88 62 C84 78 74 88 58 88 L4 88 L14 70 L52 70 C62 70 68 64 70 56 L74 42 C76 34 72 30 66 30 L34 30 L26 46 L8 46 Z")),
    ]),
    "gogoro": ("#14D38A", [
        F(W, g(ring_arc(30, 50, 20, 7, 0, 360) + " " + ring_arc(70, 50, 20, 7, 0, 360))),
        F(W, g("M21 48 L39 48 L39 52 L21 52 Z M28 41 L32 41 L32 59 L28 59 Z M61 48 L79 48 L79 52 L61 52 Z")),
    ]),
    "heyun": ("#D21C2C", [
        F(W, g("M4 70 L4 56 C4 50 8 47 14 46 L28 30 C30 27 33 26 37 26 L62 26 C66 26 69 28 71 31 L84 46 C92 47 96 51 96 57 L96 70 L86 70 L86 58 C86 56 84 55 82 55 L18 55 C16 55 14 56 14 58 L14 70 Z")),
        F(W, g(circle(27, 70, 9) + " " + circle(73, 70, 9))),
        F("#FFC21A", g("M56 30 L40 52 L50 52 L44 68 L62 44 L52 44 Z")),
    ]),
    "che-che": ("#16D91E", [
        F(W, g("M58 6 L74 6 L74 26 L94 26 L94 42 L74 42 L74 62 L58 62 L58 42 L38 42 L38 26 L58 26 Z")),
        F(W, g("M18 46 L32 46 L32 62 L48 62 L48 76 L32 76 L32 92 L18 92 L18 76 L2 76 L2 62 L18 62 Z")),
    ]),
    "acer-ats": ("#1BA9E1", [
        F(W, g("M50 98 L24 64 C12 48 14 26 30 14 C42 6 58 6 70 14 C86 26 88 48 76 64 Z"
               " M40 22 L40 66 L50 66 L50 52 L56 52 C66 52 72 45 72 37 C72 28 66 22 56 22 Z"
               " M50 31 L55 31 C59 31 61 33 61 37 C61 41 59 43 55 43 L50 43 Z"), evenodd=True),
    ]),
    "npc-express": ("#1F8BDA", [
        F("#FFD21A", g(ring_arc(50, 20, 60, 10, 50, 130))),
        F("#FFD21A", g("M70 40 L52 70 L64 70 L56 96 L84 58 L70 58 L80 40 Z")),
    ]),
    "shark-parking": ("#1E8C86", [
        F(W, g("M4 84 C4 40 24 14 50 14 C76 14 96 40 96 84 L80 84 C80 52 68 32 50 32 C32 32 20 52 20 84 Z")),
        F(W, g("M24 58 L34 50 L32 64 Z M36 44 L46 40 L42 54 Z M54 40 L64 44 L58 54 Z M66 50 L76 58 L68 64 Z")),
    ]),
    "star-charge": ("#FFFFFF", [
        F(c, petal(50, 50, a, 20, 16, 9))
        for a, c in zip(range(-90, 270, 45), ["#E5322D", "#F39A1E", "#F7D11E", "#7DC242", "#1FA463", "#1BA1D6", "#3D5BC8", "#8E3FB4"])
    ] + [F(W, star(50, 50, 14, 6))]),
}
EVEN_ODD = {"uspace", "delta", "evrun", "icharging", "acer-ats"}

if __name__ == "__main__":
    import sys
    json.dump(MARKS, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
