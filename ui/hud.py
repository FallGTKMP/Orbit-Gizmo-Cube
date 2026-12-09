# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo de lo que aparece encima de la vista 3D: la gema, los nombres de sus caras, las flechas de giro,
la barra de herramientas (con el cuadrito de unidades) y las ayudas emergentes.

Estilo 1.17: sin bordes grises ni blancos; nombres con letras vectoriales propias dibujadas SOBRE cada cara;
flechas y botones con iconos vivos (animados) y un cuadrito del color del tema que se enciende suave."""

from __future__ import annotations

import math

import bpy
import gpu

from ..core import constants, cube_math, layout, themes, units
from ..tools import actions
from . import anim
from . import draw2d as D2
from . import live_icons as LI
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
    """Distribución del HUD para la región actual (cubo, flechas, barra y, si está abierta, la lista de unidades)."""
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
    L = layout.build(right, top, context.preferences.system.ui_scale, s.size, s.show_navbar)
    if st(region).get("units_open"):
        layout.unit_options(L, constants.UNIT_CHOICES)
    return L


def pick(context, loc):
    """Elemento interactivo bajo una coordenada (lista de unidades, botón, flecha o zona del cubo)."""
    L = get_layout(context)
    _, cells = cube_math.project_cells(tuple(actions.current_rotation(context)), L.cx, L.cy, L.s)
    return layout.hit_test(L, loc[0], loc[1], cells)


def _tooltip_text(name, perspective):
    if name == "PROJECTION":
        return ("Perspective - click for Orthographic" if perspective
                else "Orthographic - click for Perspective")
    return constants.TOOLTIPS.get(name, "")


def _scene_unit(ctx):
    """(id de unidad o 'NONE', símbolo para mostrar)."""
    try:
        us = ctx.scene.unit_settings
        u = units.effective_unit(us.system, us.length_unit)
    except Exception:
        u = None
    return (u, units.symbol(u)) if u else ("NONE", "BU")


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

# Nombres de las caras en cada idioma (letras vectoriales propias; el arameo va en letras latinas).
FACE_WORDS = {
    "ES": {"FRONT": "FRENTE", "BACK": "ATRÁS", "RIGHT": "DERECHA", "LEFT": "IZQUIERDA", "TOP": "ARRIBA", "BOTTOM": "ABAJO"},
    "PT": {"FRONT": "FRENTE", "BACK": "TRÁS", "RIGHT": "DIREITA", "LEFT": "ESQUERDA", "TOP": "TOPO", "BOTTOM": "BASE"},
    "SW": {"FRONT": "MBELE", "BACK": "NYUMA", "RIGHT": "KULIA", "LEFT": "KUSHOTO", "TOP": "JUU", "BOTTOM": "CHINI"},
    "ARC": {"FRONT": "QDAM", "BACK": "BATAR", "RIGHT": "YAMINA", "LEFT": "SMALA", "TOP": "ELA", "BOTTOM": "THETH"},
}


def _word(label):
    from ..i18n import CURRENT
    return FACE_WORDS.get(CURRENT[0], {}).get(label, label)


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


def _draw_gem(ctx, L, R, cells, hit, alpha, rk):
    """La gema: juntas oscuras (sin bordes grises), piezas con esquinas suaves y la pieza bajo el ratón encendida."""
    order = sorted(cells, key=lambda t: t[2])
    # 1) fondo de juntas: todas las piezas a tamaño completo, del negro del panel
    for c, poly, facing in order:
        D2.poly(poly, (*D2.mix(PANEL_FILL, (0, 0, 0), 0.35), 0.92 * max(alpha, 0.85)))
    # 2) piezas
    hov_dir = hit[1] if hit and hit[0] == "CELL" else None
    for c, poly, facing in order:
        h = anim.follow((rk, "cell", c["dir"]), 1.0 if c["dir"] == hov_dir else 0.0, 16.0)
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
            h = anim.follow((rk, "cell", c["dir"]), 1.0 if c["dir"] == hov_dir else 0.0, 16.0)
            _draw_label(L, R, c, facing, h, alpha)


##------ FLECHAS ------##
def _draw_arrows(L, hit, alpha, rk, clk):
    rt = L.arrow_hit * 0.9
    for name, pos in L.arrows.items():
        hov = hit == ("ARROW", name)
        h = anim.follow((rk, "arrow", name), 1.0 if hov else 0.0, 16.0)
        if h > 0.01:
            anim.keep()
        x, y = pos
        D2.glow_disc(x, y, rt, NAV, h)
        D2.disc(x, y + -1.2, rt + 1.0, (0, 0, 0, 0.25 * alpha))                       # sombra
        D2.disc(x, y, rt * (1.0 + 0.08 * h), (*D2.mix(TILE, NAV, 0.85 * h), max(alpha, 0.8)))
        if h > 0.01:
            f = (clk * 1.1) % 1.0
            D2.ring(x, y, rt + f * 9 * L.sc, (*NAV, (1 - f) * 0.5 * h), 1.6 * L.sc)
        LI.draw(name, x, y, rt * 0.62, clk, h, D2.mix(TEXT, (1, 1, 1), h), 1.0, 1.7 * L.sc)


##------ BARRA DE HERRAMIENTAS ------##
def _draw_navbar(ctx, L, alpha, hit, s, rk, clk):
    sc = L.sc
    pcx, pcy, pw, ph = L.panel
    D2.shadow_rrect(pcx, pcy, pw, ph, 13 * sc, 0.45)
    D2.rrect(pcx, pcy, pw, ph, 13 * sc, (*PANEL_FILL, 0.97 * alpha))

    rv3d = ctx.region_data
    in_camera = rv3d.view_perspective == 'CAMERA'
    perspective = bool(rv3d.is_perspective)
    units_open = st(ctx.region).get("units_open", False)
    uid, usym = _scene_unit(ctx)
    hovered_name = None
    tw, th = L.btn_hw * 2 - 6 * sc, L.btn_hh * 2 - 5 * sc
    for name, (bx, by) in L.buttons:
        hov = hit == ("BUTTON", name)
        if hov:
            hovered_name = name
        active = ((name == "CAMERA" and in_camera) or (name == "PROJECTION" and perspective)
                  or (name == "UNITS" and units_open))
        h = anim.follow((rk, "btn", name), 1.0 if hov else 0.0, 16.0)
        a = anim.follow((rk, "act", name), 1.0 if active else 0.0, 12.0)
        if h > 0.01:
            anim.keep()
        grow = 1.5 * sc * h
        D2.glow_rrect(bx, by, tw + grow, th + grow, 8 * sc, NAV, max(h, a * 0.6))
        fillc = D2.mix(PANEL_FILL, D2.mix(TILE, NAV, 0.55), h)
        fillc = D2.mix(fillc, NAV, a * 0.9)
        if h > 0.01 or a > 0.01:
            D2.rrect(bx, by, tw + grow, th + grow, 8 * sc, (*fillc, 1.0))
        main = LI.color_of(name, NAV)
        on_acc = a * 0.75
        if name == "UNITS":
            D2.text(bx, by - 2 * sc, usym, 11.5 * sc * (1.0 + 0.06 * h),
                    (*D2.mix(TEXT, (1, 1, 1), max(h, a)), 1.0), center=True)
            LI.draw("UNITS", bx, by - 9.5 * sc, L.icon_k * 0.9, clk, h, main, 1.0, 1.3 * sc, False, on_acc)
        else:
            LI.draw(name, bx, by, L.icon_k * (1.0 + 0.1 * h), clk, h, main, 1.0, 1.7 * sc, perspective, on_acc)

    if units_open:
        _draw_units(ctx, L, hit, uid, rk)
    elif hovered_name and s.show_tooltips:
        text = _tooltip_text(hovered_name, perspective)
        f = anim.follow((rk, "tip"), 1.0, 18.0)
        w = D2.text_w(text, 11 * sc)
        by = dict(L.buttons)[hovered_name][1]
        right_edge = pcx - pw / 2 - 8 * sc - (1 - f) * 6 * sc
        bw, bh = w + 18 * sc, 22 * sc
        D2.shadow_rrect(right_edge - bw / 2, by, bw, bh, 7 * sc, 0.4 * f)
        D2.rrect(right_edge - bw / 2, by, bw, bh, 7 * sc, (*PANEL_FILL, 0.96 * f))
        D2.text(right_edge - bw + 9 * sc, by - 4 * sc, text, 11 * sc, (*TEXT, f))
    else:
        anim.follow((rk, "tip"), 0.0, 30.0)


def _draw_units(ctx, L, hit, cur, rk):
    """Lista de unidades: entra deslizándose, la opción bajo el ratón se enciende y la actual lleva su marca."""
    sc = L.sc
    opts = L.unit_opts
    if not opts:
        return
    t = anim.since((rk, "units_open"))
    xs = [o[1][0] for o in opts]
    ys = [o[1][1] for o in opts]
    w, rh = opts[0][1][2], opts[0][1][3]
    cx = xs[0]
    top, bot = max(ys) + rh / 2, min(ys) - rh / 2
    slide = (1.0 - anim.ease(t / 0.18)) * 14 * sc
    if t < 0.4:
        anim.keep()
    D2.shadow_rrect(cx + slide, (top + bot) / 2, w + 8 * sc, top - bot + 8 * sc, 10 * sc, 0.45)
    D2.rrect(cx + slide, (top + bot) / 2, w + 8 * sc, top - bot + 8 * sc, 10 * sc, (*PANEL_FILL, 0.98))
    for i, (uid, (ox, oy, ow, oh)) in enumerate(opts):
        ai = anim.ease((t - (len(opts) - 1 - i) * 0.025) / 0.16)
        if ai <= 0.001:
            continue
        hov = hit == ("UNIT", uid)
        h = anim.follow((rk, "unit", uid), 1.0 if hov else 0.0, 18.0)
        x = ox + slide + (1 - ai) * 8 * sc
        if h > 0.01:
            D2.glow_rrect(x, oy, ow - 4 * sc, oh - 3 * sc, 7 * sc, NAV, h * ai)
            D2.rrect(x, oy, ow - 4 * sc, oh - 3 * sc, 7 * sc, (*D2.mix(TILE, NAV, 0.75 * h), ai))
        is_cur = uid == cur
        if is_cur:
            D2.rrect(x - ow / 2 + 7 * sc, oy, 3 * sc, oh - 10 * sc, 1.5 * sc, (*NAV, ai))
        sym = "None" if uid == "NONE" else units.symbol(uid)
        name = "No units" if uid == "NONE" else units.label(uid)
        col = D2.mix(TEXT, (1, 1, 1), h) if not is_cur or h > 0.5 else D2.mix(NAV, (1, 1, 1), 0.35)
        D2.text(x - ow / 2 + 14 * sc, oy - 4.5 * sc, sym, 12 * sc, (*col, ai))
        D2.text(x - ow / 2 + 50 * sc, oy - 4 * sc, name, 10 * sc, (*D2.mix(DIM, TEXT, h), ai * 0.95))


##------ DIBUJO PRINCIPAL ------##
def draw_viewcube():
    """Dibuja la gema, sus nombres, las flechas, la barra y las ayudas."""
    ctx = bpy.context
    s = getattr(ctx.window_manager, constants.PROP, None)
    region, rv3d = ctx.region, ctx.region_data
    if s is None or not s.enabled or region is None or rv3d is None:
        return
    try:                                        # un workspace nuevo trae su propio gizmo nativo: se vuelve a ocultar
        sp = ctx.space_data
        if s.hide_native and sp is not None and sp.type == 'VIEW_3D' and sp.show_gizmo_navigate:
            sp.show_gizmo_navigate = False
    except Exception:
        pass
    anim.frame()
    L = get_layout(ctx)
    state = st(region)
    hit = state.get("hit")
    alpha = s.opacity
    rk = region.as_pointer()
    clk = anim.clock()
    try:
        gpu.state.blend_set('ALPHA')
    except (AttributeError, TypeError, RuntimeError):
        return
    try:
        R, cells = cube_math.project_cells(tuple(actions.current_rotation(ctx)), L.cx, L.cy, L.s)
        _draw_gem(ctx, L, R, cells, hit, alpha, rk)
        _draw_arrows(L, hit, alpha, rk, clk)
        if L.show_navbar:
            _draw_navbar(ctx, L, alpha, hit, s, rk, clk)
    except Exception:
        import traceback
        traceback.print_exc()
    try:
        gpu.state.blend_set('NONE')
    except (AttributeError, TypeError, RuntimeError):
        pass
    anim.request()


##------ REGISTRO DEL CONTROLADOR DE DIBUJO ------##
def install():
    global _handle
    if _handle is None:
        _handle = bpy.types.SpaceView3D.draw_handler_add(draw_viewcube, (), 'WINDOW', 'POST_PIXEL')


def remove():
    global _handle
    anim.stop()
    if _handle is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        except Exception:
            pass
        _handle = None
    _state.clear()
