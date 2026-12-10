# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo de la gema (el cubo de 26 vistas) y sus nombres. Lo llama el gizmo del cubo (ui/gizmo.py) desde su
propio draw(): no hay controladores de dibujo aparte. Los botones y las flechas son gizmos nativos de Blender."""

from __future__ import annotations

import gpu

from ..core import constants, cube_math, layout, themes
from ..i18n import face_word
from ..tools import actions
from . import draw2d as D2
from . import stroke_font as SF

_state = {}
_handle = None

FACE, EDGE, CORNER = (0.69, 0.38, 0.14), (0.07, 0.07, 0.08), (0.07, 0.07, 0.08)
SEL = (0.90, 0.50, 0.17)                          # pieza bajo el cursor
NAV = (0.69, 0.38, 0.14)                          # acento del tema (cuadrito de hover / activo)
PANEL_FILL = (0.095, 0.100, 0.112)
TILE = (0.150, 0.157, 0.175)
TEXT = (0.93, 0.93, 0.95)
DIM = (0.56, 0.57, 0.62)
LABEL = (1.0, 0.98, 0.95)


def apply_theme(name):
    """Cambia los colores del gizmo, la barra y las flechas al tema elegido."""
    global FACE, EDGE, CORNER, SEL, NAV, PANEL_FILL, TILE, TEXT, DIM
    p = themes.palette(name)
    FACE, EDGE, CORNER, SEL = p["face"], p["strip"], p["corner"], p["sel"]
    NAV, PANEL_FILL, TEXT = p["nav"], p["panel"], p["text"]
    th = themes.THEMES.get(name) or themes.THEMES[themes.DEFAULT]
    TILE, DIM = th[2], th[7]


apply_theme(themes.DEFAULT)


def st(region):
    """Datos temporales de dibujo/interacción por región de vista."""
    return _state.setdefault(region.as_pointer(), {})


##------ DISTRIBUCIÓN Y DETECCIÓN DE CLICS ------##
def get_layout(context):
    """Distribución para la región actual: el cubo, las flechas y la columna de botones (a la izquierda del panel N)."""
    region, area = context.region, context.area
    s = getattr(context.window_manager, constants.PROP)
    right, top = region.width, region.height
    if area:
        own = region.as_pointer()
        for r in area.regions:
            if r.as_pointer() == own:
                continue
            if r.type == 'UI' and r.width > 1 and r.alignment == 'RIGHT':
                right = min(right, r.x - region.x)
            elif r.type in {'HEADER', 'TOOL_HEADER'} and r.alignment == 'TOP':
                top = min(top, r.y - region.y)
    return layout.build(right, top, context.preferences.system.ui_scale, s.size, s.show_navbar)


def pick(context, loc):
    """Zona del cubo (cara, arista o esquina) bajo una coordenada, o None. Los botones son gizmos aparte."""
    L = get_layout(context)
    _, cells = cube_math.project_cells(tuple(actions.current_rotation(context)), L.cx, L.cy, L.s)
    return layout.cell_at(L, loc[0], loc[1], cells)


##------ GEMA ------##
def _round_poly(poly, k=0.22, n=3):
    """Esquinas redondeadas (solo para dibujar)."""
    m = len(poly)
    out = []
    for i in range(m):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % m]
        a = (p1[0] + (p0[0] - p1[0]) * k, p1[1] + (p0[1] - p1[1]) * k)
        b = (p1[0] + (p2[0] - p1[0]) * k, p1[1] + (p2[1] - p1[1]) * k)
        for j in range(n + 1):
            t = j / n
            out.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * p1[0] + t * t * b[0],
                        (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * p1[1] + t * t * b[1]))
    return out


def _shrink(poly, f):
    cx0 = sum(p[0] for p in poly) / len(poly)
    cy0 = sum(p[1] for p in poly) / len(poly)
    return [(cx0 + (p[0] - cx0) * f, cy0 + (p[1] - cy0) * f) for p in poly], (cx0, cy0)


_label_fit = {}

def _word(label):
    return face_word(label)


def _fit(cell):
    """Tamaño de letra (en unidades del cubo) para que la palabra quepa dentro de su cara, con margen."""
    word = _word(cell["label"])
    key = (cell["dir"], word)
    if key in _label_fit:
        return _label_fit[key]
    n, u = cell["n"], cube_math.normalize(tuple(float(c) for c in cell["u"]))
    v = cube_math.cross(n, u)
    c3 = n
    loc = [(sum((p[a] - c3[a]) * u[a] for a in range(3)), sum((p[a] - c3[a]) * v[a] for a in range(3))) for p in cell["pts"]]
    W = SF.width(word)
    lo, hi = 0.0, 2.0
    for _ in range(24):                       # búsqueda binaria del alto que entra (rectángulo de la palabra)
        hgt = (lo + hi) / 2
        hw, hh = W * hgt / 2 * 1.12, hgt / 2 * 1.25
        if all(cube_math.point_in_convex(q, loc) for q in ((hw, hh), (-hw, hh), (hw, -hh), (-hw, -hh))):
            lo = hgt
        else:
            hi = hgt
    _label_fit[key] = (min(lo * 0.86, 0.36), u, v)
    return _label_fit[key]


def _draw_label(L, R, cell, facing, lit, alpha):
    """Nombre de la cara dibujado sobre ella, con su inclinación real (letras vectoriales, trazo parejo)."""
    hgt, u, v = _fit(cell)
    if hgt <= 0.01:
        return
    n = cell["n"]
    su = cube_math.mul_mv(R, u)
    if su[0] < -0.02 or (abs(su[0]) <= 0.02 and su[1] < 0):      # nunca al revés: si la cara está girada, se voltea
        u, v = tuple(-c for c in u), tuple(-c for c in v)
    fade = max(0.0, min(1.0, (facing - 0.22) / 0.35))
    if fade <= 0.0:
        return

    def proj(x, y):
        p = tuple(n[a] * 1.002 + u[a] * x * hgt + v[a] * y * hgt for a in range(3))
        q = cube_math.mul_mv(R, p)
        return (L.cx + q[0] * L.s, L.cy + q[1] * L.s)

    segs = []
    for ln in SF.strokes(_word(cell["label"])):
        pts = [proj(x, y) for x, y in ln]
        for i in range(len(pts) - 1):
            segs += (pts[i], pts[i + 1])
    px_h = hgt * L.s * (0.55 + 0.45 * facing)
    w = max(1.2, px_h * 0.15)
    D2.lines([(p[0] + 0.8, p[1] - 0.9) for p in segs], (0.0, 0.0, 0.0, 0.35 * fade * alpha), w + 0.6)   # sombra
    col = D2.mix(LABEL, (1.0, 1.0, 1.0), lit)
    D2.lines(segs, (*col, (0.9 + 0.1 * lit) * fade * alpha), w * (1.0 + 0.12 * lit))


def _draw_gem(ctx, L, R, cells, hit, alpha):
    """La gema: juntas oscuras (sin bordes grises), piezas con esquinas suaves y la pieza bajo el ratón encendida."""
    order = sorted(cells, key=lambda t: t[2])
    # 1) fondo de juntas: todas las piezas a tamaño completo, del negro del panel
    for c, poly, facing in order:
        D2.poly(poly, (*D2.mix(PANEL_FILL, (0, 0, 0), 0.35), 0.92 * max(alpha, 0.85)))
    # 2) piezas
    hov_dir = hit[1] if hit and hit[0] == "CELL" else None
    for c, poly, facing in order:
        h = 1.0 if c["dir"] == hov_dir else 0.0
        base = FACE if c["cat"] == 1 else (EDGE if c["cat"] == 2 else CORNER)
        f = 0.80 + 0.20 * facing
        col = (base[0] * f, base[1] * f, base[2] * f)
        col = D2.mix(col, SEL, h)
        piece, ctr = _shrink(poly, 0.955 + 0.02 * h)
        soft = _round_poly(piece)
        if h > 0.01:                                           # halo suave del color de selección
            for g, ga in ((1.10, 0.10), (1.05, 0.16)):
                halo, _ = _shrink(poly, g * (0.955 + 0.02 * h))
                D2.poly(_round_poly(halo), (*SEL, ga * h))
        D2.poly([ctr] + soft + [soft[0]], (*col, max(alpha, 0.85)))
    # 3) nombres
    for c, poly, facing in cells:
        if c["label"]:
            h = 1.0 if c["dir"] == hov_dir else 0.0
            _draw_label(L, R, c, facing, h, alpha)


##------ DIBUJO (lo llama el gizmo del cubo) ------##
def draw_gem(ctx):
    """Dibuja la gema y los nombres de sus caras en la región actual (coordenadas de píxel)."""
    s = getattr(ctx.window_manager, constants.PROP, None)
    region = ctx.region
    if s is None or not s.enabled or region is None or ctx.region_data is None:
        return
    L = get_layout(ctx)
    hit = st(region).get("hit")
    gpu.state.blend_set('ALPHA')
    try:
        R, cells = cube_math.project_cells(tuple(actions.current_rotation(ctx)), L.cx, L.cy, L.s)
        _draw_gem(ctx, L, R, cells, hit, s.opacity)
    except Exception:
        import traceback
        traceback.print_exc()
    gpu.state.blend_set('NONE')


def clear():
    _state.clear()
