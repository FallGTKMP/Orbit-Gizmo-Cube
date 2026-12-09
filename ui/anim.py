# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Animaciones del HUD: números que se acercan suave a su objetivo y un temporizador que pide redibujar
solo mientras algo se mueve (si nada se mueve, no gasta nada).

    anim.frame()                     al empezar cada dibujo
    h = anim.follow(key, objetivo)   valor 0..1 suavizado (hover, activo...)
    t = anim.since(key)              segundos desde que algo apareció
    anim.keep()                      seguir animando (iconos que se mueven bajo el ratón)
    anim.request()                   al terminar el dibujo: si algo se mueve, programa el siguiente fotograma
"""

from __future__ import annotations

import time

import bpy

_val = {}
_born = {}
_seen = set()
_state = {"last": time.perf_counter(), "dt": 0.0, "busy": False, "keep": False, "timer": False}
ENABLED = [True]                 # preferencia "UI animations"


def now():
    return time.perf_counter()


def frame():
    t = now()
    _state["dt"] = min(0.1, t - _state["last"])
    _state["last"] = t
    for k in [k for k in _born if k not in _seen]:
        del _born[k]
    _seen.clear()
    _state["busy"] = _state["keep"]
    _state["keep"] = False


def follow(key, target, speed=14.0):
    if not ENABLED[0]:
        _val[key] = target
        return target
    v = _val.get(key, 0.0)
    v += (target - v) * min(1.0, _state["dt"] * speed)
    if abs(target - v) < 0.004:
        v = target
    else:
        _state["busy"] = True
    _val[key] = v
    return v


def since(key):
    _seen.add(key)
    t = now()
    if key not in _born:
        _born[key] = t
    return (t - _born[key]) if ENABLED[0] else 99.0


def keep():
    if ENABLED[0]:
        _state["keep"] = True
        _state["busy"] = True


def clock():
    return now() if ENABLED[0] else 0.0


def ease(x):
    x = 0.0 if x < 0.0 else 1.0 if x > 1.0 else x
    return 1.0 - (1.0 - x) ** 3


def _tick():
    """Temporizador: redibuja las vistas 3D mientras haya animación."""
    if not _state["busy"]:
        _state["timer"] = False
        return None
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    except Exception:
        _state["timer"] = False
        return None
    return 1.0 / 60.0


def request():
    if _state["busy"] and not _state["timer"]:
        _state["timer"] = True
        try:
            bpy.app.timers.register(_tick, first_interval=1.0 / 60.0)
        except Exception:
            _state["timer"] = False


def stop():
    _state["busy"] = False
    try:
        if bpy.app.timers.is_registered(_tick):
            bpy.app.timers.unregister(_tick)
    except Exception:
        pass
    _state["timer"] = False
    _val.clear()
    _born.clear()
