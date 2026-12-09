# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Orbit Gizmo Cube: gema de órbita para la vista 3D con barra de herramientas y conversión de unidades de la cuadrícula.

Este archivo solo es la PUERTA DE ENTRADA. El código está repartido en carpetas:

    core/          datos y matemática del cubo (el cerebro)
    tools/         lo que hace cada botón (comandos), acciones de vista, cuadrícula
    properties/    ajustes y preferencias
    ui/            todo lo que se ve
    registration/  registro en Blender

Mira README.md para el mapa completo.

Créditos: Orbit Gizmo Cube - creado por FALL GT KMP. Copyright (C) 2026 FALL GT KMP.
Software libre bajo GNU GPL v3 o posterior (ver LICENSE y NOTICE.md). Sin garantía.
"""

import importlib
import sys


def _clean_old_modules():
    """Olvida lo que Blender tenga cargado de este addon en memoria, para no mezclar código viejo con el nuevo."""
    prefix = __name__ + "."
    for name in [n for n in sys.modules if n.startswith(prefix)]:
        del sys.modules[name]
    for attr in ("core", "tools", "properties", "ui", "registration", "selector"):
        globals().pop(attr, None)


_clean_old_modules()
registration = importlib.import_module(".registration", __name__)


def register():
    registration.register()


def unregister():
    registration.unregister()
