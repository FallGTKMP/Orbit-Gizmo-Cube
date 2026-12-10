# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Cálculo de posiciones y zonas seleccionables de los elementos del cubo. Aquí se determina dónde se dibuja cada control y qué elemento corresponde a cada clic."""

from __future__ import annotations

from . import constants
from .cube_math import point_in_convex


class Layout:
    """Contenedor sencillo que guarda las posiciones, dimensiones y zonas de interacción calculadas para el cubo, las flechas y la barra de herramientas."""


def build(right, top, ui_scale, size, show_navbar=True,
          buttons=constants.BUTTONS):
    """Calcula la distribución completa del cubo de navegación dentro de la región. Tiene en cuenta el espacio disponible, la escala de interfaz, el tamaño configurado y si la barra de herramientas está visible."""
    sc = ui_scale
    S = size * sc                       # tamaño nominal del widget del cubo
    H = S * 0.56                        # mitad del área que ocupa el cubo
    cx = right - 10 * sc - H
    cy = top - 10 * sc - H
    d = 34 * sc                         # una celda de la barra de herramientas, casi cuadrada

    L = Layout()
    L.sc, L.S, L.H = sc, S, H
    L.cx, L.cy = cx, cy
    L.s = S * 0.29                      # unidades del cubo -> píxeles
    L.arrow_size = 0.06 * S
    L.arrow_hit = 0.09 * S
    L.arrows = {
        "UP": (cx, cy + 0.5 * S), "DOWN": (cx, cy - 0.5 * S),
        "LEFT": (cx - 0.5 * S, cy), "RIGHT": (cx + 0.5 * S, cy),
        "ROLL_L": (cx - 0.46 * S, cy + 0.46 * S),
        "ROLL_R": (cx + 0.46 * S, cy + 0.46 * S),
    }

    # Barra de herramientas: un único panel redondeado con N celdas iguales apiladas debajo del cubo.
    # El área de interacción de cada celda coincide exactamente con su área dibujada.
    L.show_navbar = bool(show_navbar)
    L.btn_d = d
    L.btn_hw = d * 0.61                 # mitad del ancho de una celda
    L.btn_hh = d * 0.5                  # mitad de la altura de una celda
    y0 = cy - H - 8 * sc - d / 2        # centro de la primera celda
    L.buttons = [(name, (cx, y0 - k * d)) for k, name in enumerate(buttons)]
    n = len(buttons)
    pad = 5 * sc
    L.panel = (cx, y0 - (n - 1) * d / 2.0,      # centro X, centro Y
               L.btn_hw * 2, n * d + 2 * pad)   # ancho, alto
    return L


def button_at(L, x, y):
    """Comprueba qué botón de la barra de herramientas ocupa la coordenada indicada. Devuelve su nombre si el punto cae dentro de una celda o None si no coincide con ninguna."""
    if not L.show_navbar:
        return None
    for name, (bx, by) in L.buttons:
        if abs(x - bx) <= L.btn_hw and abs(y - by) <= L.btn_hh:
            return name
    return None


def arrow_at(L, x, y):
    """Comprueba si la coordenada indicada está dentro de alguna zona de las flechas de giro y devuelve la dirección correspondiente cuando encuentra una."""
    for name, (ax, ay) in L.arrows.items():
        if (x - ax) ** 2 + (y - ay) ** 2 < L.arrow_hit ** 2:
            return name
    return None


def cell_at(L, x, y, cells):
    """Zona del cubo bajo la coordenada: ("CELL", dirección) o None. Las flechas y los botones tienen prioridad
    (son gizmos nativos aparte), así que su área no cuenta como cubo."""
    if button_at(L, x, y) or arrow_at(L, x, y):
        return None
    for cell, poly, _facing in cells:
        if point_in_convex((x, y), poly):
            return ("CELL", cell["dir"])
    return None
