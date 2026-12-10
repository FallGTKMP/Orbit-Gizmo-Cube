# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Paneles de la barra lateral de la vista 3D. Desde aquí se muestran y organizan los ajustes del cubo, las unidades y la cuadrícula."""

from __future__ import annotations

import bpy
from bpy.app.translations import pgettext_iface as iface_

from ..core import constants, units
from ..tools import grid

CATEGORY = "Orbit Gizmo Cube"


class OGC_PT_panel(bpy.types.Panel):
    """Orbit Gizmo Cube: show, size and behavior of the orbit gem"""
    # Panel principal del complemento en la barra lateral de la vista 3D. Muestra los controles generales para activ
    bl_label = "Navigation"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = CATEGORY

    def draw(self, context):
        """Construye los controles del panel principal para activar el complemento y ajustar su apariencia."""
        s = getattr(context.window_manager, constants.PROP)
        col = self.layout.column()
        col.prop(s, "enabled")
        col.prop(s, "show_navbar")
        col.prop(s, "show_tooltips")
        col.prop(s, "hide_native")
        col.separator()
        col.prop(s, "size")
        col.prop(s, "opacity")
        col.prop(s, "anim_time")
        col.prop(s, "frame_margin")
        col.prop(s, "step_angle")
        col.prop(s, "auto_clip")
        col.prop(s, "axis_ortho")


def _unit_button(row, uid, active):
    """Añade a la fila un botón para elegir la unidad indicada. Marca visualmente la unidad activa y contempla versiones de Blender que no admiten el parámetro visual depress."""
    try:
        op = row.operator("viewcube_nav.set_units", text=units.symbol(uid),
                          depress=active)
    except TypeError:              
        op = row.operator("viewcube_nav.set_units", text=units.symbol(uid))
    op.unit = uid


class OGC_PT_units(bpy.types.Panel):
    """Scene units, viewport grid and unit converter"""
    # Panel de herramientas de unidades y cuadrícula. Permite cambiar la unidad de la escena, ajustar el tamaño de l
    bl_label = "Units & Grid"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = CATEGORY

    def draw(self, context):
        """Construye la interfaz de unidades y cuadrícula: muestra la unidad actual, los botones de cambio, los ajustes de la cuadrícula y los resultados del conversor."""
        layout = self.layout
        scene = context.scene
        us = scene.unit_settings
        u = grid.settings_for(scene)
        if u is None:
            layout.label(text="Units settings unavailable", icon='ERROR')
            return
        unit = units.effective_unit(us.system, us.length_unit)

        ##------ ESTADO ACTUAL DE LAS UNIDADES ------##
        box = layout.box()
        col = box.column(align=True)
        if unit:
            col.label(text=iface_("Shown in: %s (%s)") % (iface_(units.label(unit)), units.symbol(unit)),
                      translate=False)
            col.label(text=iface_("Unit Scale: %s") % units.fmt(us.scale_length), translate=False)
        else:
            col.label(text="Unit system: None")
        cell, fine = units.describe_grid(u.grid_step, unit,
                                         u.grid_subdivisions, us.system)
        col.label(text=iface_("Grid cell: %s") % cell, translate=False)
        col.label(text=iface_("Finest line: %s") % fine, translate=False)

        ##------ CAMBIO RÁPIDO DE UNIDADES ------##
        layout.label(text="Switch units")
        for ids in (units.QUICK_UNITS[:4], units.QUICK_UNITS[4:]):
            row = layout.row(align=True)
            for uid in ids:
                _unit_button(row, uid, uid == unit)
        layout.prop(u, "scale_mode", text="")
        layout.prop(u, "native_primitives")

        ##------ CONFIGURACIÓN DE LA CUADRÍCULA ------##
        layout.separator()
        layout.label(text="Grid")
        layout.prop(u, "auto_grid")
        col = layout.column(align=True)
        label = iface_("Cell (%s)") % (units.symbol(unit) if unit else "BU")
        col.prop(u, "grid_step", text=label, translate=False)
        col.prop(u, "grid_subdivisions")
        row = layout.row(align=True)
        op = row.operator("viewcube_nav.grid_step", text="\u00f710")
        op.factor = 0.1
        op = row.operator("viewcube_nav.grid_step", text="\u00d710")
        op.factor = 10.0
        if not u.auto_grid:
            layout.operator("viewcube_nav.apply_grid", icon='MESH_GRID')
        space = context.space_data
        if space and space.type == 'VIEW_3D':
            layout.prop(space.overlay, "show_floor")

        ##------ CONVERSOR DE UNIDADES ------##
        layout.separator()
        layout.label(text="Converter")
        col = layout.column(align=True)
        col.prop(u, "convert_value")
        col.prop(u, "convert_from", text="")
        col = layout.column(align=True)
        for uid, _label, symbol, value in units.all_conversions(
                u.convert_value, u.convert_from):
            if uid == u.convert_from:
                continue
            row = col.row(align=True)
            row.label(text="%s %s" % (units.fmt(value), symbol), translate=False)
            op = row.operator("viewcube_nav.copy_value", text="",
                              icon='COPYDOWN')
            op.text = units.fmt(value)


class VIEW3D_MT_viewcube_units(bpy.types.Menu):
    """Scene length unit"""
    # Menú de unidades que abre el botón de la regla del gizmo (menú nativo de Blender).
    bl_label = "Units"

    def draw(self, context):
        us = context.scene.unit_settings
        cur = units.effective_unit(us.system, us.length_unit) or "NONE"
        lay = self.layout
        for uid in constants.UNIT_CHOICES:
            icon = 'CHECKMARK' if uid == cur else 'BLANK1'
            if uid == "NONE":
                lay.separator()
                lay.operator("viewcube_nav.set_units_none", text="No units", icon=icon)
            else:
                text = "%s (%s)" % (iface_(units.label(uid)), units.symbol(uid))
                op = lay.operator("viewcube_nav.set_units", text=text, icon=icon, translate=False)
                op.unit = uid


classes = (OGC_PT_panel, OGC_PT_units, VIEW3D_MT_viewcube_units)
