# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo 2D de la gema: polígonos rellenos y líneas con antialias (POLYLINE)."""

from __future__ import annotations


import gpu
from gpu_extras.batch import batch_for_shader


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
