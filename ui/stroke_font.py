# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Letras vectoriales propias para los nombres de las caras (FRONT, BACK, RIGHT, LEFT, TOP, BOTTOM).
Se dibujan SOBRE la cara (en 3D, con su inclinación), con trazo parejo: nunca se ven deformadas ni pixeladas.

Cada letra: (ancho, [polilíneas]) en una celda de alto 1 (y de 0 a 1)."""

from __future__ import annotations

import math


def _arc(cx, cy, rx, ry, a0, a1, n=12):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _bowl(x0, y0, y1, w):
    """Panza de P/B/R: de (x0, y1) a la derecha, curva y vuelve a (x0, y0)."""
    r = (y1 - y0) / 2
    xc = x0 + w - r
    return [(x0, y1), (xc, y1)] + _arc(xc, (y0 + y1) / 2, r, r, 90, -90, 10)[1:] + [(x0, y0)]


GLYPHS = {
    "A": (0.66, [[(0, 0), (0.33, 1), (0.66, 0)], [(0.13, 0.36), (0.53, 0.36)]]),
    "B": (0.60, [[(0, 0), (0, 1)], _bowl(0, 0.53, 1.0, 0.54), _bowl(0, 0.0, 0.53, 0.60)]),
    "C": (0.62, [_arc(0.36, 0.5, 0.36, 0.5, 48, 312, 18)]),
    "E": (0.54, [[(0.54, 1), (0, 1), (0, 0), (0.54, 0)], [(0, 0.52), (0.44, 0.52)]]),
    "F": (0.52, [[(0.52, 1), (0, 1), (0, 0)], [(0, 0.52), (0.42, 0.52)]]),
    "G": (0.66, [_arc(0.36, 0.5, 0.36, 0.5, 48, 330, 18) + [(0.68, 0.45), (0.40, 0.45)]]),
    "H": (0.62, [[(0, 0), (0, 1)], [(0.62, 0), (0.62, 1)], [(0, 0.52), (0.62, 0.52)]]),
    "I": (0.10, [[(0.05, 0), (0.05, 1)]]),
    "K": (0.60, [[(0, 0), (0, 1)], [(0.60, 1), (0.03, 0.40)], [(0.22, 0.60), (0.62, 0)]]),
    "L": (0.50, [[(0, 1), (0, 0), (0.50, 0)]]),
    "M": (0.78, [[(0, 0), (0, 1), (0.39, 0.38), (0.78, 1), (0.78, 0)]]),
    "N": (0.64, [[(0, 0), (0, 1), (0.64, 0), (0.64, 1)]]),
    "O": (0.74, [_arc(0.37, 0.5, 0.37, 0.5, 0, 360, 24)]),
    "P": (0.58, [[(0, 0)] + _bowl(0, 0.46, 1.0, 0.58)]),
    "R": (0.60, [[(0, 0)] + _bowl(0, 0.48, 1.0, 0.58), [(0.28, 0.48), (0.62, 0)]]),
    "T": (0.62, [[(0, 1), (0.62, 1)], [(0.31, 1), (0.31, 0)]]),
    "D": (0.62, [[(0, 0), (0, 1), (0.28, 1)] + _arc(0.28, 0.5, 0.34, 0.5, 90, -90, 14)[1:] + [(0, 0)]]),
    "J": (0.52, [[(0.5, 1), (0.5, 0.28)] + _arc(0.26, 0.28, 0.24, 0.28, 0, -180, 10)[1:]]),
    "Q": (0.78, [_arc(0.37, 0.5, 0.37, 0.5, 0, 360, 24), [(0.44, 0.26), (0.8, -0.04)]]),
    "S": (0.62, [_arc(0.32, 0.75, 0.3, 0.25, 25, 270, 12) + _arc(0.32, 0.25, 0.3, 0.25, 90, -155, 12)[1:]]),
    "U": (0.62, [[(0, 1), (0, 0.32)] + _arc(0.31, 0.32, 0.31, 0.32, 180, 360, 12)[1:] + [(0.62, 1)]]),
    "V": (0.64, [[(0, 1), (0.32, 0), (0.64, 1)]]),
    "W": (0.86, [[(0, 1), (0.2, 0), (0.43, 0.7), (0.66, 0), (0.86, 1)]]),
    "Y": (0.62, [[(0, 1), (0.31, 0.52), (0.62, 1)], [(0.31, 0.52), (0.31, 0)]]),
    "Z": (0.6, [[(0, 1), (0.6, 1), (0, 0), (0.6, 0)]]),
    " ": (0.35, []),
}
ACCENT = {"Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U"}
TRACK = 0.20               # espacio entre letras (en altos de letra)


def width(word):
    """Ancho total de la palabra en altos de letra."""
    ws = [GLYPHS.get(ACCENT.get(c, c), GLYPHS[" "])[0] for c in word]
    return sum(ws) + TRACK * max(0, len(ws) - 1)


def strokes(word):
    """Polilíneas de la palabra centrada en (0, 0), alto 1 (de -0.5 a 0.5)."""
    W = width(word)
    x = -W / 2
    out = []
    for c in word:
        w, lines = GLYPHS.get(ACCENT.get(c, c), GLYPHS[" "])
        for ln in lines:
            out.append([(x + px, py - 0.5) for px, py in ln])
        if c in ACCENT:                                  # tilde: un trazo corto encima
            out.append([(x + w * 0.42, 0.62), (x + w * 0.62, 0.8)])
        x += w + TRACK
    return out
