# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Preferencias del addon (Edit > Preferences > Add-ons > Orbit Gizmo Cube): el tema de color y su sincronización con Sketch KMP.
El idioma lo pone Blender (Preferences > Interface > Translation)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, PointerProperty

from ..core import constants, themes
from . import settings


def load_theme():
    """Lee el tema de las preferencias del addon y lo aplica al gizmo."""
    try:
        name = bpy.context.preferences.addons[constants.ADDON_ID].preferences.theme
    except Exception:
        name = themes.DEFAULT
    from ..ui import hud
    hud.apply_theme(name if name in themes.THEMES else themes.DEFAULT)


def _on_theme(self, context):
    """Aplica el tema elegido y redibuja las vistas 3D."""
    from ..ui import hud
    hud.apply_theme(self.theme)
    settings.redraw_all()
    if self.sync_theme:
        push_theme(self.theme, "ARCH_Preferences", self)

def push_theme(name, other_class, mine):
    """Pone el mismo tema en el otro addon (si está activo y su opción de sincronizar está encendida)."""
    try:
        for a in bpy.context.preferences.addons.values():
            p = a.preferences
            if p is not None and type(p).__name__ == other_class and p != mine and getattr(p, "sync_theme", True) and p.theme != name:
                p.theme = name
    except Exception:
        pass


def _on_selector(self, context):
    """Enciende / apaga el selector radial integrado (tecla A, panel lateral, marcas)."""
    try:
        from ..selector import keymap
        keymap.sync()
    except Exception:
        pass
    settings.redraw_all()


from ..selector.prefs import OGCS_Settings as _SelSettings, standalone_active as _standalone


class OGC_Preferences(bpy.types.AddonPreferences):
    """Orbit Gizmo Cube preferences"""
    # Preferencias del addon (Edit > Preferences > Add-ons > Orbit Gizmo Cube): tema de color.
    bl_idname = constants.ADDON_ID

    theme: EnumProperty(name="Theme", description="Color theme of the gizmo and the navigation bar",
                        items=themes.THEME_ITEMS, default=themes.DEFAULT, update=_on_theme)
    sync_theme: BoolProperty(name="Sync theme with Sketch KMP", default=True,
                             description="Changing the theme here (or in Sketch KMP) changes it in both add-ons")


    # --- selector radial integrado (Select KMP)
    sel_enabled: BoolProperty(name="Selection pie menu", default=True, update=_on_selector,
                              description="Built-in Select KMP: selection pie menu and fillet / chamfer / hole detector")
    sel_key_a: BoolProperty(name="Use A key", default=True, update=_on_selector,
                            description="Tap A = select all as usual; hold A = selection pie menu")
    sel_panel: BoolProperty(name="Sidebar panel", default=True, update=_on_selector,
                            description="Show the 'Select KMP' tab in the 3D view sidebar (Edit Mode feature finder)")
    sel_show_settings: BoolProperty(name="Selector settings", default=False)
    selector: PointerProperty(type=_SelSettings)

    def draw(self, context):
        """Dibuja las preferencias."""
        lay = self.layout
        lay.prop(self, "theme")
        lay.prop(self, "sync_theme")
        lay.label(text="Language: Edit > Preferences > Interface > Translation", icon='WORLD')

        box = lay.box()
        row = box.row()
        row.prop(self, "sel_enabled", text="Selection pie menu (Select KMP)", icon='RESTRICT_SELECT_OFF')
        sub = box.column()
        sub.active = self.sel_enabled
        row = sub.row(align=True)
        row.prop(self, "sel_key_a", toggle=True)
        row.prop(self, "sel_panel", toggle=True)
        if _standalone():
            sub.label(text="Select KMP is also installed separately: that one is used instead", icon='INFO')
        sub.prop(self, "sel_show_settings", icon='TRIA_DOWN' if self.sel_show_settings else 'TRIA_RIGHT', emboss=False)
        if self.sel_show_settings:
            self.selector.draw_into(sub.box())


