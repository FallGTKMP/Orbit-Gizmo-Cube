# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo 2D suave: polígonos, discos, líneas con antialias (POLYLINE), halos, sombras y texto."""

from __future__ import annotations

import math

import blf
import gpu
from gpu_extras.batch import batch_for_shader

from ..i18n import tr as _tr   # idioma del add-on

_sh = {}


def _shader(name):
    s = _sh.get(name)
    if s is None:
        try:
            s = gpu.shader.from_builtin(name)
        except Exception:
            s = False
        _sh[name] = s
    return s


def mix(a, b, f):
    return tuple(a[i] + (b[i] - a[i]) * f for i in range(3))


def tris(pts, color):
    """pts: lista plana de vértices (de 3 en 3)."""
    sh = _shader('UNIFORM_COLOR')
    if not sh or len(pts) < 3:
        return
    b = batch_for_shader(sh, 'TRIS', {"pos": [(p[0], p[1], 0.0) for p in pts]})
    sh.bind()
    sh.uniform_float("color", color)
    b.draw(sh)


def poly(pts, color):
    """Polígono convexo relleno (abanico desde el primer punto)."""
    if len(pts) < 3:
        return
    out = []
    for i in range(1, len(pts) - 1):
        out += (pts[0], pts[i], pts[i + 1])
    tris(out, color)


def lines(segs, color, width=1.5):
    """segs: lista plana de puntos (de 2 en 2), con antialias."""
    if len(segs) < 2:
        return
    sh = _shader('POLYLINE_UNIFORM_COLOR')
    if not sh:
        return
    vp = gpu.state.viewport_get()
    b = batch_for_shader(sh, 'LINES', {"pos": [(p[0], p[1], 0.0) for p in segs]})
    sh.bind()
    sh.uniform_float("viewportSize", (vp[2], vp[3]))
    sh.uniform_float("lineWidth", width)
    sh.uniform_float("color", color)
    b.draw(sh)


def strip(pts, color, width=1.5, closed=False):
    pts = list(pts) + ([pts[0]] if closed and pts else [])
    segs = []
    for i in range(len(pts) - 1):
        segs += (pts[i], pts[i + 1])
    lines(segs, color, width)


def circle_pts(cx, cy, r, n=32, a0=0.0, a1=math.tau):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def disc(cx, cy, r, color, n=32):
    if r > 0.3:
        poly([(cx, cy)] + circle_pts(cx, cy, r, n), color)


def ring(cx, cy, r, color, width=1.5, n=40):
    strip(circle_pts(cx, cy, r, n), color, width)


def rrect_pts(cx, cy, w, h, r, seg=6):
    r = max(0.0, min(r, w / 2, h / 2))
    pts = []
    for x, y, a0 in ((cx + w / 2 - r, cy + h / 2 - r, 0), (cx - w / 2 + r, cy + h / 2 - r, 90),
                     (cx - w / 2 + r, cy - h / 2 + r, 180), (cx + w / 2 - r, cy - h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    return pts


def rrect(cx, cy, w, h, r, color):
    poly([(cx, cy)] + rrect_pts(cx, cy, w, h, r) + [rrect_pts(cx, cy, w, h, r)[0]], color)


def glow_rrect(cx, cy, w, h, r, col, amount, layers=3, step=3.0):
    if amount <= 0.01:
        return
    for k in range(layers, 0, -1):
        g = k * step
        rrect(cx, cy, w + 2 * g, h + 2 * g, r + g, (*col[:3], 0.06 * amount))


def glow_disc(cx, cy, r, col, amount, layers=3, step=3.0):
    if amount <= 0.01:
        return
    for k in range(layers, 0, -1):
        disc(cx, cy, r + k * step, (*col[:3], 0.07 * amount))


def shadow_rrect(cx, cy, w, h, r, alpha=0.35, spread=6.0, dy=-2.0):
    """Sombra suave bajo un panel (sin bordes grises)."""
    for k in range(4, 0, -1):
        g = spread * k / 4
        rrect(cx, cy + dy, w + 2 * g, h + 2 * g, r + g, (0.0, 0.0, 0.0, alpha * 0.18))


def font_size(px):
    try:
        blf.size(0, px)
    except TypeError:
        blf.size(0, px, 72)


def text_w(s, px):
    s = _tr(s)
    font_size(px)
    return blf.dimensions(0, s)[0]


def text(x, y, s, px, color, center=False, shadow=True):
    s = _tr(s)
    font_size(px)
    w, h = blf.dimensions(0, s)
    if center:
        x -= w / 2
    if shadow:
        try:
            blf.enable(0, blf.SHADOW)
            blf.shadow(0, 3, 0.0, 0.0, 0.0, 0.7 * color[3])
            blf.shadow_offset(0, 1, -1)
        except Exception:
            shadow = False
    blf.color(0, *color)
    blf.position(0, x, y, 0)
    blf.draw(0, s)
    if shadow:
        try:
            blf.disable(0, blf.SHADOW)
        except Exception:
            pass
    return w, h
