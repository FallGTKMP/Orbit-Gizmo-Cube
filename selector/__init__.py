# Select KMP 0.3.0 (integrado en Orbit Gizmo Cube): pie menu nativo en A, bucles por patrón y detección de fillets.
# FALL GT KMP (Kreative Mechanic Project) · GPL-3.0-or-later
#
# Se enciende / apaga desde Edit > Preferences > Add-ons > Orbit Gizmo Cube > "Radial selector".
# Sus ajustes (OGCS_Settings) se registran junto a las preferencias del gizmo (registration/classes.py).

import bpy

from . import keymap, props
from .detect import cache
from .ops import features
from .radial import operator
from .ui import overlay, panel
from .loops import core as loops

_classes = (*props.classes, *features.classes, *loops.classes, *operator.classes, *panel.classes)


def register():
    for c in _classes:
        bpy.utils.register_class(c)
    props.register()
    overlay.register()
    keymap.register()


def unregister():
    keymap.unregister()
    overlay.unregister()
    props.unregister()
    for c in reversed(_classes):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
    cache.clear()
