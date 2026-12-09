# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos vivos (vectoriales y animados) de la barra y de las flechas, con la paleta "Blender x FreeCAD" de Sketch KMP.

Cada icono: f(t, h, estado) -> capas, en coordenadas -1..1:
    ("L", puntos, papel, grosor)   ("F", triángulos, papel)   ("D", (x, y, r), papel)
Papel: "main" color del botón, "ink" blanco, "hot" color de contraste, "ghost" guía tenue.
t = reloj en segundos, h = 0..1 (ratón encima)."""

from __future__ import annotations

import math

from . import draw2d as D2

TAU = math.tau
EMBER = (0.96, 0.57, 0.20)      # naranja tipo Blender
SKY = (0.38, 0.62, 0.97)        # azul tipo Blender
CORAL = (0.94, 0.36, 0.36)      # rojo tipo FreeCAD
AMBER = (1.00, 0.80, 0.30)      # amarillo tipo FreeCAD
LEAF = (0.47, 0.85, 0.44)       # verde tipo FreeCAD
LILAC = (0.70, 0.58, 0.98)      # toque KMP
INK = (0.94, 0.95, 0.97)
COLOR = {"HOME": EMBER, "ZOOM": SKY, "PAN": LEAF, "CAMERA": CORAL, "PROJECTION": AMBER, "UNITS": LILAC}
WARM = (EMBER, CORAL, AMBER)
STYLE = ["FUSION"]              # FUSION (cada botón su color) o THEME (todo con el acento del tema)


def color_of(name, theme_acc):
    if STYLE[0] != "FUSION":
        return tuple(theme_acc[:3])
    return COLOR.get(name, tuple(theme_acc[:3]))


def _hot(main):
    if STYLE[0] != "FUSION":
        return tuple(min(1.0, c * 0.5 + 0.5) for c in main)
    return SKY if main in WARM else EMBER


def _wave(t, s=1.0, ph=0.0):
    return 0.5 + 0.5 * math.sin(TAU * s * t + ph)


def _loop(t, s=1.0):
    return (t * s) % 1.0


def _arc(cx, cy, r, a0, a1, n=16, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def _rot(pts, deg, cx=0.0, cy=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def _head(tip, frm, size=0.3):
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    b = (tip[0] - ux * size, tip[1] - uy * size)
    return [(tip, (b[0] - uy * size * 0.6, b[1] + ux * size * 0.6), (b[0] + uy * size * 0.6, b[1] - ux * size * 0.6))]


# ----------------------------------------------------------------- barra de navegación
def _caps(x0, y0, x1, y1, r, n=8):
    """Cápsula (segmento con puntas redondas) como triángulos rellenos."""
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    pts = _arc(x1, y1, r, ang - 90, ang + 90, n) + _arc(x0, y0, r, ang + 90, ang + 270, n)
    return [(pts[0], pts[i], pts[i + 1]) for i in range(1, len(pts) - 1)]


def home(t, h, _s):
    """Mira de francotirador: el anillo se cierra, la cruz converge y el punto rojo late."""
    s = 1.0 - 0.12 * h * _wave(t, 1.1)
    spin = 30 * h * math.sin(TAU * 0.5 * t)
    out = [("L", _arc(0, 0, 0.86 * s, 0, 360, 36), "main", 1.15), ("L", _arc(0, 0, 0.34, 0, 360, 20), "ghost", 0.8)]
    g = 0.22 + 0.08 * h * _wave(t, 1.1)                    # hueco del centro
    for a in (0, 90, 180, 270):
        out.append(("L", _rot([(g, 0), (1.0 * s, 0)], a), "ink", 1.0))
    for a in (0, 90, 180, 270):                             # marcas de distancia sobre la cruz
        for d in (0.5, 0.68):
            out.append(("L", _rot([(d * s, -0.07), (d * s, 0.07)], a), "ink", 0.7))
    out.append(("L", _rot(_arc(0, 0, 0.86 * s, 35, 55, 6), spin), "hot", 1.6))
    out.append(("L", _rot(_arc(0, 0, 0.86 * s, 215, 235, 6), spin), "hot", 1.6))
    out.append(("D", (0, 0, 0.09 + 0.05 * h * _wave(t, 2.0)), "red"))
    return out


def zoom(t, h, _s):
    s = 1.0 + 0.16 * h * math.sin(TAU * 1.0 * t)
    lens = _arc(-0.15, 0.15, 0.6 * s, 0, 360, 26)
    out = [("L", lens, "main", 1.15), ("L", [(0.3, -0.3), (0.92, -0.92)], "ink", 1.7)]
    k = 0.28 * s
    out += [("L", [(-0.15 - k, 0.15), (-0.15 + k, 0.15)], "hot", 1.0), ("L", [(-0.15, 0.15 - k), (-0.15, 0.15 + k)], "hot", 1.0)]
    return out


def pan(t, h, _s):
    """Manito para desplazar: arrastra la vista en un pequeño círculo y mueve los dedos."""
    dx = 0.1 * h * math.cos(TAU * 0.8 * t)
    dy = 0.1 * h * math.sin(TAU * 0.8 * t)
    tris = []
    fingers = ((-0.41, 0.70), (-0.13, 0.86), (0.15, 0.80), (0.43, 0.58))
    for k, (x, top) in enumerate(fingers):
        flex = 0.07 * h * math.sin(TAU * 1.4 * t - k * 0.9)
        tris += _caps(x + dx, -0.05 + dy, x + dx, top + flex + dy, 0.1)       # dedos separados
    tris += _caps(-0.50 + dx, -0.38 + dy, -0.86 + dx, 0.12 + dy, 0.13)          # pulgar
    palm = _arc(0.02 + dx, -0.38 + dy, 0.56, 180, 360, 10, 0.5)
    palm = [(-0.55 + dx, 0.02 + dy)] + palm + [(0.57 + dx, 0.02 + dy)]
    tris += [(palm[0], palm[i], palm[i + 1]) for i in range(1, len(palm) - 1)]
    tris += [((-0.55 + dx, 0.02 + dy), (0.57 + dx, 0.02 + dy), (0.57 + dx, -0.38 + dy)),
             ((-0.55 + dx, 0.02 + dy), (0.57 + dx, -0.38 + dy), (-0.54 + dx, -0.38 + dy))]
    return [("F", tris, "main")]


def camera(t, h, _s):
    body = [(-0.92, -0.5), (0.3, -0.5), (0.3, 0.5), (-0.92, 0.5), (-0.92, -0.5)]
    lens = [((0.3, 0.16), (0.96, 0.56), (0.96, -0.56)), ((0.3, 0.16), (0.96, -0.56), (0.3, -0.16))]
    blink = 1.0 if h < 0.01 else (1.0 if _loop(t, 1.2) < 0.55 else 0.25)
    flash = 0.18 * h * _wave(t, 1.6)
    return [("L", body, "ink", 1.0), ("F", lens, "main"), ("D", (-0.62, 0.22, 0.12 * blink + 0.02), "hot"),
            ("L", _arc(-0.3, 0.0, 0.22 + flash, 0, 360, 18), "main", 0.9)]


def projection(t, h, persp):
    sl = 0.25 * h * _loop(t, 0.6)
    if persp:
        frame = [(-0.95, -0.72), (0.95, -0.72), (0.45, 0.72), (-0.45, 0.72), (-0.95, -0.72)]
        out = [("L", frame, "main", 1.1)]
        for x0, x1 in ((-0.32, -0.15), (0.32, 0.15)):
            out.append(("L", [(x0, -0.72), (x1, 0.72)], "ink", 0.8))
        y = -0.72 + ((0.72 + sl * 1.4) % 1.44)
        w = 0.95 - (y + 0.72) / 1.44 * 0.5
        out.append(("L", [(-w, y), (w, y)], "hot", 0.9))
        return out
    sq = [(-0.76, -0.76), (0.76, -0.76), (0.76, 0.76), (-0.76, 0.76), (-0.76, -0.76)]
    out = [("L", sq, "main", 1.1)]
    for k in (-0.25, 0.25):
        out.append(("L", [(k + sl, -0.76), (k + sl, 0.76)], "ink", 0.8))
        out.append(("L", [(-0.76, k), (0.76, k)], "hot" if k > 0 else "ink", 0.8))
    return out


def units_ruler(t, h, _s):
    """Regla con marcas que se deslizan (bajo el símbolo de la unidad)."""
    out = [("L", [(-0.95, -0.15), (0.95, -0.15), (0.95, 0.35), (-0.95, 0.35), (-0.95, -0.15)], "main", 1.0)]
    sh = 0.25 * _loop(t, 0.8) * h
    for i in range(9):
        x = -0.85 + (i * 0.25 + sh) % 2.0
        if x < 0.9:
            out.append(("L", [(x, 0.35), (x, 0.35 - (0.28 if i % 2 == 0 else 0.15))], "ink" if i % 4 else "hot", 0.8))
    return out


# ----------------------------------------------------------------- flechas del cubo
_DIRS = {"UP": 90, "DOWN": -90, "LEFT": 180, "RIGHT": 0}


def arrow(name, t, h):
    a = _DIRS[name]
    push = 0.18 * h * math.sin(TAU * 1.3 * t)
    chev = _rot([(-0.25 + push, 0.55), (0.3 + push, 0.0), (-0.25 + push, -0.55)], a)
    ghost = _rot([(-0.62 + push * 0.4, 0.42), (-0.2 + push * 0.4, 0.0), (-0.62 + push * 0.4, -0.42)], a)
    return [("L", ghost, "ghost", 1.0), ("L", chev, "main", 1.4)]


def roll(name, t, h):
    sgn = 1 if name == "ROLL_L" else -1
    sw = 18 * h * math.sin(TAU * 0.9 * t) * sgn
    pts = _rot(_arc(0, -0.1, 0.62, 150 if sgn < 0 else 30, 30 if sgn < 0 else 150, 14), sw, 0, -0.1)
    return [("L", pts, "main", 1.3), ("F", _head(pts[-1], pts[-3], 0.36), "main")]


ICONS = {"HOME": home, "ZOOM": zoom, "PAN": pan, "CAMERA": camera, "PROJECTION": projection, "UNITS": units_ruler}


def layers_for(name, t, h, state=False):
    if name in ICONS:
        return ICONS[name](t, h, state)
    if name in _DIRS:
        return arrow(name, t, h)
    if name in ("ROLL_L", "ROLL_R"):
        return roll(name, t, h)
    return []


def draw(name, cx, cy, k, t, h, main, alpha=1.0, width=1.7, state=False, on_accent=0.0):
    """Dibuja el icono vivo. on_accent: la ficha ya está pintada de color -> el trazo se aclara."""
    main = tuple(main[:3])
    hot = _hot(main)
    m = D2.mix(D2.mix(main, (1, 1, 1), 0.18 * h), (1, 1, 1), 0.7 * on_accent)
    cols = {"main": (*m, alpha), "ink": (*INK, alpha), "ghost": (*m, 0.38 * alpha),
            "hot": (*D2.mix(hot, (1, 1, 1), 0.15 * h + 0.35 * on_accent), alpha),
            "red": (*D2.mix(CORAL, (1, 1, 1), 0.2 * on_accent), alpha)}
    segs, tris = {}, {}
    for lay in layers_for(name, t, h, state):
        kind, data, role = lay[0], lay[1], lay[2]
        if kind == "L" and len(data) >= 2:
            s = segs.setdefault((role, lay[3] if len(lay) > 3 else 1.0), [])
            pts = [(cx + x * k, cy + y * k) for x, y in data]
            for i in range(len(pts) - 1):
                s += (pts[i], pts[i + 1])
        elif kind == "F":
            t_ = tris.setdefault(role, [])
            for tri in data:
                t_ += [(cx + x * k, cy + y * k) for x, y in tri]
        elif kind == "D":
            x, y, r = data
            rr = max(1.1, r * k)
            ring = D2.circle_pts(cx + x * k, cy + y * k, rr, 12)
            t_ = tris.setdefault(role, [])
            for i in range(12):
                t_ += [(cx + x * k, cy + y * k), ring[i], ring[i + 1]]
    for role, pts in tris.items():
        D2.tris(pts, cols.get(role, cols["main"]))
    for (role, w), pts in segs.items():
        D2.lines(pts, cols.get(role, cols["main"]), width * w)
    return True
