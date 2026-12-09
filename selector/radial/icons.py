# Iconos vectoriales animados (propios). Cada icono es f(t, h) -> (líneas, rellenos)
#   t: segundos desde que se abrió el menú;  h: 0..1 cuánto está "encendido" (hover)
#   líneas: lista de polilíneas [(x, y), ...] en coordenadas -1..1
#   rellenos: lista de triángulos [(x, y), (x, y), (x, y)]
import math

TAU = math.tau


def arc(cx, cy, r, a0, a1, n=16):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def circle(cx, cy, r, n=24):
    return arc(cx, cy, r, 0.0, TAU, n)


def disc(cx, cy, r, n=16):
    pts = circle(cx, cy, r, n)
    return [((cx, cy), pts[i], pts[i + 1]) for i in range(n)]


def quad(x0, y0, x1, y1):
    return [((x0, y0), (x1, y0), (x1, y1)), ((x0, y0), (x1, y1), (x0, y1))]


def rot(pts, a, cx=0.0, cy=0.0):
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def wave(t, speed=1.0, phase=0.0):
    return 0.5 + 0.5 * math.sin(TAU * speed * t + phase)


# ----------------------------------------------------------------- edición de malla

def ic_all(t, h):
    fills = []
    for i in range(3):
        for j in range(3):
            k = i * 3 + j
            pop = 1.0 + 0.35 * h * max(0.0, math.sin(TAU * 1.2 * t - k * 0.55))
            s = 0.22 * pop
            cx, cy = -0.62 + j * 0.62, 0.62 - i * 0.62
            fills += quad(cx - s, cy - s, cx + s, cy + s)
    return [], fills


def ic_invert(t, h):
    a = h * 0.35 * math.sin(TAU * 0.8 * t)
    sq = [(-0.75, -0.75), (0.75, -0.75), (0.75, 0.75), (-0.75, 0.75), (-0.75, -0.75)]
    half = [((-0.75, -0.75), (0.75, -0.75), (0.75, 0.75))]
    return [rot(sq, a)], [tuple(rot(list(tr), a)) for tr in half]


def _corner(r_cut, rounded, n=10):
    pts = [(-0.75, 0.85), (-0.75, -0.75 + r_cut)]
    if rounded:
        pts += arc(-0.75 + r_cut, -0.75 + r_cut, r_cut, math.pi, 1.5 * math.pi, n)[1:]
    else:
        pts.append((-0.75 + r_cut, -0.75))
    pts.append((0.85, -0.75))
    return pts


def ic_fillet(t, h):
    r = 0.6 + 0.18 * h * math.sin(TAU * 0.9 * t)
    lines = [_corner(r, True)]
    # pequeño arco "de cota" que gira alrededor del centro del radio
    a0 = math.pi + h * 0.6 * math.sin(TAU * 0.9 * t)
    lines.append(arc(-0.75 + r, -0.75 + r, r * 0.45, a0, a0 + 0.5 * math.pi, 8))
    return lines, disc(-0.75 + r, -0.75 + r, 0.09, 8)


def ic_chamfer(t, h):
    c = 0.65 + 0.18 * h * math.sin(TAU * 0.9 * t)
    lines = [_corner(c, False)]
    k = 0.18 * (0.4 + 0.6 * h)
    lines.append([(-0.75 + c * 0.5 - k, -0.75 + c * 0.5 - k), (-0.75 + c * 0.5 + k * 0.4, -0.75 + c * 0.5 + k * 0.4)])
    return lines, []


def ic_hole(t, h):
    lines = [[(-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85), (-0.85, -0.85)],
             circle(0, 0, 0.5, 28)]
    a = h * TAU * 0.35 * t
    cross = [rot([(-0.75, 0), (-0.25, 0)], a), rot([(0.25, 0), (0.75, 0)], a),
             rot([(0, -0.75), (0, -0.25)], a), rot([(0, 0.25), (0, 0.75)], a)]
    return lines + cross, disc(0, 0, 0.08 + 0.06 * h * wave(t, 1.5), 8)


def ic_boss(t, h):
    b = 0.1 * h * math.sin(TAU * 1.0 * t)
    rx, ry, top, bot = 0.62, 0.22, 0.48 + b, -0.55
    lines = [[(rx * math.cos(a), top + ry * math.sin(a)) for a in [TAU * i / 24 for i in range(25)]],
             [(-rx, top), (-rx, bot)], [(rx, top), (rx, bot)],
             [(rx * math.cos(a), bot + ry * math.sin(a)) for a in [math.pi + math.pi * i / 12 for i in range(13)]]]
    return lines, []


def ic_similar(t, h):
    s1 = 0.36 * (1 + 0.18 * h * math.sin(TAU * 1.1 * t))
    s2 = 0.36 * (1 + 0.18 * h * math.sin(TAU * 1.1 * t + math.pi))
    lines = [circle(-0.42, 0.22, s1, 20), circle(0.42, 0.22, s2, 20),
             [(-0.4, -0.52), (0.4, -0.52)], [(-0.4, -0.78), (0.4, -0.78)]]
    return lines, []


def ic_linked(t, h):
    nodes = [(-0.65, -0.5), (0.0, 0.62), (0.65, -0.5), (0.0, -0.05)]
    lines = [[nodes[0], nodes[1], nodes[2], nodes[0]], [nodes[3], nodes[0]], [nodes[3], nodes[1]], [nodes[3], nodes[2]]]
    fills = []
    for k, (x, y) in enumerate(nodes):
        r = 0.13 + 0.1 * h * max(0.0, math.sin(TAU * 1.0 * t - k * 0.9))
        fills += disc(x, y, r, 10)
    return lines, fills


def ic_planar(t, h):
    sk = 0.35 + 0.1 * h * math.sin(TAU * t)
    pts = [(-0.85 + sk, 0.45), (0.85, 0.45), (0.85 - sk, -0.45), (-0.85, -0.45), (-0.85 + sk, 0.45)]
    return [pts], []


# ----------------------------------------------------------------- modo objeto

def ic_type(t, h):
    a = h * 0.5 * math.sin(TAU * 0.6 * t)
    f = [(-0.5, -0.6), (0.3, -0.6), (0.3, 0.2), (-0.5, 0.2), (-0.5, -0.6)]
    b = [(x + 0.32, y + 0.32) for x, y in f]
    lines = [rot(f, a), rot(b, a)] + [rot([f[i], b[i]], a) for i in range(4)]
    return lines, []


def _tree(t, h, up):
    root = (0.0, 0.6)
    kids = [(-0.6, -0.55), (0.0, -0.55), (0.6, -0.55)]
    lines = [[root, (0, 0.05)], [(-0.6, 0.05), (0.6, 0.05)]] + [[(x, 0.05), (x, y)] for x, y in kids]
    fills = []
    if up:
        fills += disc(root[0], root[1], 0.18 + 0.08 * h * wave(t, 1.4), 12)
        for x, y in kids:
            fills += disc(x, y, 0.1, 8)
    else:
        fills += disc(root[0], root[1], 0.12, 8)
        for k, (x, y) in enumerate(kids):
            fills += disc(x, y, 0.13 + 0.08 * h * max(0.0, math.sin(TAU * 1.1 * t - k)), 10)
    return lines, fills


def ic_descendants(t, h):
    return _tree(t, h, False)


def ic_ancestors(t, h):
    return _tree(t, h, True)


def ic_collection(t, h):
    lines = [[(-0.8, -0.7), (0.8, -0.7), (0.8, 0.5), (-0.8, 0.5), (-0.8, -0.7)],
             [(-0.8, 0.5), (-0.5, 0.8), (0.1, 0.8), (0.3, 0.5)]]
    fills = []
    for k in range(3):
        w = 0.25 + 0.25 * h * max(0.0, math.sin(TAU * 1.0 * t - k * 0.8))
        y = 0.2 - k * 0.3
        fills += quad(-0.55, y - 0.06, -0.05 + w, y + 0.06)
    return lines, fills


def ic_data(t, h):
    a = h * 0.4 * math.sin(TAU * 0.7 * t)
    tri = [(-0.7, -0.6), (0.7, -0.6), (0.0, 0.7), (-0.7, -0.6)]
    return [rot(tri, a), rot([(0.0, 0.7), (0.0, -0.6)], a)], disc(0, -0.15, 0.12, 8)


def ic_material(t, h):
    a0 = 0.6 * math.pi + h * 0.6 * math.sin(TAU * 0.8 * t)
    return [circle(0, 0, 0.75, 28), arc(0, 0, 0.5, a0, a0 + 0.45 * math.pi, 10)], disc(-0.25, 0.3, 0.1, 8)


# ----------------------------------------------------------------- bucles (dibujados en vertical:
# el radial los gira para que apunten hacia donde va el bucle en pantalla)

def _quad_outline(s=0.75):
    return [(-s, -s), (s, -s), (s, s), (-s, s), (-s, -s)]


def ic_m_vert(t, h):
    fills = []
    for k, (x, y) in enumerate(((-0.62, -0.62), (0.62, -0.62), (0.62, 0.62), (-0.62, 0.62))):
        r = 0.15 + 0.1 * h * max(0.0, math.sin(TAU * 1.1 * t - k * 1.2))
        fills += disc(x, y, r, 10)
    return [_quad_outline(0.62)], fills


def ic_m_edge(t, h):
    w = 0.08 + 0.05 * h * wave(t, 1.2)
    return [_quad_outline(0.62)], quad(-0.62 - w, -0.62, -0.62 + w, 0.62)


def ic_m_face(t, h):
    s = 0.36 + 0.12 * h * wave(t, 1.0)
    return [_quad_outline(0.72)], quad(-s, -s, s, s)


def ic_vloop(t, h):
    fills = []
    n = 5
    for k in range(n):
        y = -0.85 + 1.7 * k / (n - 1)
        lit = max(0.0, math.sin(TAU * 0.9 * t - k * 0.8))
        fills += disc(0, y, 0.13 + 0.09 * h * lit, 10)
    return [[(0, -0.85), (0, 0.85)]], fills


def ic_eloop(t, h):
    off = (t * 0.6 * h) % 0.425
    ticks = [[(-0.32, y), (0.32, y)] for y in (-0.85 + off + 0.425 * k for k in range(4)) if y <= 0.85]
    return [[(0, -0.9), (0, 0.9)]] + ticks, []


def ic_ering(t, h):
    lines = []
    for k in range(5):
        y = -0.8 + 0.4 * k
        s = 0.55 + 0.2 * h * max(0.0, math.sin(TAU * 0.9 * t - k * 0.9))
        lines.append([(-s, y), (s, y)])
    return [[(-0.75, -0.9), (-0.75, 0.9)], [(0.75, -0.9), (0.75, 0.9)]] + lines, []


def ic_floop(t, h):
    fills, lines = [], []
    for k in range(4):
        y = -0.66 + 0.44 * k
        lit = max(0.0, math.sin(TAU * 0.9 * t - k * 0.9))
        s = 0.16 + 0.06 * h * lit
        fills += quad(-s, y - s, s, y + s)
        lines.append([(-0.4, y - 0.22), (0.4, y - 0.22)])
    return [[(-0.4, -0.88), (-0.4, 0.88)], [(0.4, -0.88), (0.4, 0.88)]] + lines, fills


def ic_alldir(t, h):
    a = h * 0.4 * math.sin(TAU * 0.5 * t)
    lines = [rot([(0, -0.88), (0, 0.88)], a), rot([(-0.88, 0), (0.88, 0)], a)]
    return lines, disc(0, 0, 0.18 + 0.08 * h * wave(t, 1.4), 12)


def ic_path(t, h):
    pts = [(-0.7 + 1.4 * i / 16, 0.55 * math.sin(math.pi * i / 16 * 2) - 0.0) for i in range(17)]
    pts = [(x, y * (1 + 0.3 * h * math.sin(TAU * 0.8 * t))) for x, y in pts]
    return [pts], disc(-0.7, 0, 0.16, 10) + disc(0.7, 0, 0.16, 10)


def ic_pattern(t, h):
    fills, lines = [], []
    for k in range(4):
        x = -0.66 + 0.44 * k
        sq = [(x - 0.17, -0.17), (x + 0.17, -0.17), (x + 0.17, 0.17), (x - 0.17, 0.17), (x - 0.17, -0.17)]
        if k % 2 == 0:
            fills += quad(x - 0.17, -0.17, x + 0.17, 0.17)
        else:
            lines.append(sq)
    return lines, fills


def ic_grow(t, h):
    lines = []
    for k in range(3):
        f = ((t * 0.7 * max(h, 0.25)) + k / 3.0) % 1.0
        s = 0.2 + 0.7 * f
        lines.append(_quad_outline(s))
    return lines, quad(-0.12, -0.12, 0.12, 0.12)


ICONS_LOOP = {"grow": ic_grow, "m_vert": ic_m_vert, "m_edge": ic_m_edge, "m_face": ic_m_face, "vloop": ic_vloop,
              "eloop": ic_eloop, "ering": ic_ering, "floop": ic_floop, "alldir": ic_alldir,
              "path": ic_path, "pattern": ic_pattern}

ICONS = {
    "all": ic_all, "invert": ic_invert, "fillet": ic_fillet, "chamfer": ic_chamfer,
    "hole": ic_hole, "boss": ic_boss, "similar": ic_similar, "linked": ic_linked,
    "planar": ic_planar, "type": ic_type, "descendants": ic_descendants, "ancestors": ic_ancestors,
    "collection": ic_collection, "data": ic_data, "material": ic_material,
}


ICONS.update(ICONS_LOOP)


def get(name, t, h):
    fn = ICONS.get(name)
    return fn(t, h) if fn else ([], [])
