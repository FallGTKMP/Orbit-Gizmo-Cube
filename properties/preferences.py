# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Preferencias del addon (Edit > Preferences > Add-ons > Orbit Gizmo Cube): el tema de color y su sincronización con Sketch KMP."""

from __future__ import annotations

from .. import i18n
from ..i18n import UI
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



def _on_look(self, context):
    """Animaciones y estilo de iconos del HUD."""
    from ..ui import anim, live_icons
    anim.ENABLED[0] = bool(self.ui_animations)
    live_icons.STYLE[0] = self.icon_style
    settings.redraw_all()


def _on_selector(self, context):
    """Enciende / apaga el selector radial integrado (tecla A, panel lateral, marcas)."""
    try:
        from ..selector import keymap
        keymap.sync()
    except Exception:
        pass
    settings.redraw_all()


def load_look():
    try:
        p = bpy.context.preferences.addons[constants.ADDON_ID].preferences
        _on_look(p, None)
        i18n.set_language(getattr(p, "language", "EN"))
    except Exception:
        pass


from ..selector.prefs import OGCS_Settings as _SelSettings, standalone_active as _standalone


def _on_language(self, context):
    """Idioma del HUD, paneles y selector (y el mismo en Sketch KMP si está sincronizado)."""
    i18n.set_language(self.language)
    i18n.redraw_all()
    i18n.push_language(self, ("ARCH_Preferences",))


class OGC_Preferences(bpy.types.AddonPreferences):
    """Preferencias del addon (Edit > Preferences > Add-ons > Orbit Gizmo Cube): tema de color."""
    bl_idname = constants.ADDON_ID

    theme: EnumProperty(name="Theme", description="Color theme of the gizmo and the navigation bar",
                        items=themes.THEME_ITEMS, default=themes.DEFAULT, update=_on_theme)
    language: EnumProperty(name="Language", default="EN", update=_on_language, items=i18n.enum_items(),
                           description="Language of the gizmo labels, toolbar, panels and radial selector")
    sync_language: BoolProperty(name="Sync language with Sketch KMP", default=True,
                                description="Changing the language here (or in Sketch KMP) changes it in both add-ons")
    sync_theme: BoolProperty(name="Sync theme with Sketch KMP", default=True,
                             description="Changing the theme here (or in Sketch KMP) changes it in both add-ons")

    icon_style: EnumProperty(name="Icon style", default="FUSION", update=_on_look, items=[
        ("FUSION", "Blender x FreeCAD", "Animated icons, each button with its own color (same palette as Sketch KMP)"),
        ("THEME", "Theme accent", "Animated icons in the accent color of the theme")])
    ui_animations: BoolProperty(name="UI animations", default=True, update=_on_look,
                                description="Gem, arrows and toolbar light up smoothly and the icons move under the pointer")

    # --- selector radial integrado (Select KMP)
    sel_enabled: BoolProperty(name="Radial selector", default=True, update=_on_selector,
                              description="Built-in Select KMP: radial selection menu and fillet / chamfer / hole detector")
    sel_key_a: BoolProperty(name="Use A key", default=True, update=_on_selector,
                            description="Tap A = select all as usual; hold A = radial selection menu")
    sel_panel: BoolProperty(name="Sidebar panel", default=True, update=_on_selector,
                            description="Show the 'Select KMP' tab in the 3D view sidebar (Edit Mode feature finder)")
    sel_show_settings: BoolProperty(name="Selector settings", default=False)
    selector: PointerProperty(type=_SelSettings)

    def draw(self, context):
        """Dibuja las preferencias."""
        row = UI(self.layout).row(align=True)
        row.prop(self, "language", icon='WORLD')
        row.prop(self, "sync_language", text="", icon='LINKED' if self.sync_language else 'UNLINKED')
        UI(self.layout).prop(self, "theme")
        UI(self.layout).prop(self, "sync_theme")
        UI(self.layout).prop(self, "icon_style")
        UI(self.layout).prop(self, "ui_animations")

        box = UI(self.layout).box()
        row = box.row()
        row.prop(self, "sel_enabled", text="Radial selector (Select KMP)", icon='RESTRICT_SELECT_OFF')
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


