# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo de las marcas de rasgos en el visor (opción "Marks in the viewport" del panel Select KMP).
Solo colorea las caras detectadas y escribe su etiqueta corta (F1, C2...). No es interfaz: es una vista del análisis."""

import math

import blf
import gpu
from gpu_extras.batch import batch_for_shader

_sh = {}


def _shader(name):
    s = _sh.get(name)
    if s is None:
        s = _sh[name] = gpu.shader.from_builtin(name)
    return s


def _disc(cx, cy, r, n=12):
    pts = [(cx + r * math.cos(math.tau * i / n), cy + r * math.sin(math.tau * i / n)) for i in range(n + 1)]
    return [((cx, cy), pts[i], pts[i + 1]) for i in range(n)]


def _tris(tri_list, col):
    if not tri_list:
        return
    sh = _shader('UNIFORM_COLOR')
    pos = [(p[0], p[1], 0.0) for tr in tri_list for p in tr]
    b = batch_for_shader(sh, 'TRIS', {"pos": pos})
    sh.bind()
    sh.uniform_float("color", col)
    b.draw(sh)


def pill(x0, y0, x1, y1, col):
    r = (y1 - y0) * 0.5
    t = [((x0 + r, y0), (x1 - r, y0), (x1 - r, y1)), ((x0 + r, y0), (x1 - r, y1), (x0 + r, y1))]
    t += _disc(x0 + r, y0 + r, r) + _disc(x1 - r, y0 + r, r)
    _tris(t, col)


def text_size(txt, size):
    blf.size(0, size)
    return blf.dimensions(0, txt)


def text(x, y, txt, size, col):
    blf.size(0, size)
    blf.position(0, x, y, 0)
    blf.color(0, *col)
    blf.draw(0, txt)


def tris3d(pos):
    """pos: array (N*3, 3) float32 en coordenadas de mundo."""
    if pos is None or len(pos) == 0:
        return None
    return batch_for_shader(_shader('UNIFORM_COLOR'), 'TRIS', {"pos": pos})


def draw_batch3d(batch, col, xray=True):
    if batch is None:
        return
    sh = _shader('UNIFORM_COLOR')
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_mask_set(False)
    gpu.state.depth_test_set('NONE' if xray else 'LESS_EQUAL')
    sh.bind()
    sh.uniform_float("color", col)
    batch.draw(sh)
    gpu.state.depth_test_set('NONE')
    gpu.state.depth_mask_set(True)
    gpu.state.blend_set('NONE')
