# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Gizmos de la vista 3D, todos dentro de un GizmoGroup (como el gizmo de navegación nativo de Blender):

    - el cubo (gema de 26 vistas): un gizmo propio que se dibuja en su draw() y recibe clics y arrastres;
    - las 6 flechas de giro y la columna de botones (inicio, zoom, mover, cámara, proyección, unidades):
      gizmos nativos GIZMO_GT_button_2d con iconos de Blender, cada uno conectado a un operador;
    - la barra redondeada detrás de la columna (un solo fondo para todos los botones, como el gizmo de Blender).

No hay controladores de dibujo aparte: Blender dibuja y gestiona todos los gizmos."""

from __future__ import annotations

import bpy
from mathutils import Vector

from ..core import constants, cube_math
from ..tools import actions
from . import draw2d as D2
from . import hud


class OGC_GT_cube(bpy.types.Gizmo):
    """The orbit gem: click a face, edge or corner to turn the view; drag to orbit"""
    bl_idname = "VIEW3D_GT_viewcube_nav_cube"

    def draw(self, context):
        hud.draw_gem(context)

    def test_select(self, context, location):
        """Zona del cubo bajo el cursor (0) o nada (-1). Guarda la zona para iluminarla al dibujar."""
        try:
            hit = hud.pick(context, location)
        except Exception:
            hit = None
        state = hud.st(context.region)
        if state.get("hit") != hit:
            state["hit"] = hit
            context.region.tag_redraw()
        return 0 if hit else -1

    def invoke(self, context, event):
        state = hud.st(context.region)
        press = (event.mouse_region_x, event.mouse_region_y)
        # Se vuelve a identificar la zona justo al pulsar, en lugar de confiar en el último movimiento del cursor.
        state.update(press=press, last=press, dragging=False, press_hit=hud.pick(context, press), left_camera=False)
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        """Arrastrar desde el cubo gira la vista libremente."""
        if event.type not in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            return {'RUNNING_MODAL'}
        state = hud.st(context.region)
        x, y = event.mouse_region_x, event.mouse_region_y
        last = state["last"]
        if state.get("press_hit"):
            if (not state["dragging"]
                    and (Vector((x, y)) - Vector(state["press"])).length > constants.DRAG_START_PX):
                state["dragging"] = True
            if state["dragging"]:
                if not state["left_camera"]:
                    actions.leave_camera(context)
                    actions.unlock_axis_view(context)
                    state["left_camera"] = True
                actions.rotate_drag(context, x - last[0], y - last[1])
        state["last"] = (x, y)
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        """Un clic (sin arrastre) sobre una zona orienta la vista hacia ella."""
        state = hud.st(context.region)
        if cancel or state.get("dragging"):
            return
        hit = state.get("press_hit")
        if not hit:
            return
        if hud.pick(context, state.get("last", state["press"])) != hit:
            return                       # se soltó fuera de la zona: clic abandonado
        val = hit[1]
        q = cube_math.rotation_from_dir(val)
        bpy.ops.viewcube_nav.set_view('INVOKE_DEFAULT', rotation=q, frame=True,
                                      axis=actions.AXIS_VIEWS.get(tuple(val), ""))
        actions.redraw(context)


class OGC_GT_bar(bpy.types.Gizmo):
    """Background of the navigation buttons"""
    bl_idname = "VIEW3D_GT_viewcube_nav_bar"

    def setup(self):
        self.rect = None                 # (cx, y_arriba, y_abajo, mitad del ancho) en píxeles de la región

    def draw(self, context):
        if not self.rect:
            return
        import gpu
        cx, top, bot, hw = self.rect
        pts = [(cx + hw * c, top - hw + hw * s_) for c, s_ in _arc(0, 180)] + \
              [(cx + hw * c, bot + hw + hw * s_) for c, s_ in _arc(180, 360)]
        gpu.state.blend_set('ALPHA')
        D2.poly(pts, (*self.color, self.alpha))
        gpu.state.blend_set('NONE')

    def test_select(self, context, location):
        return -1                        # el fondo no se puede pulsar: los clics van a los botones


def _arc(a0, a1, n=12):
    import math
    return [(math.cos(math.radians(a0 + (a1 - a0) * i / n)), math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


# Botones de la columna: (operador, icono de Blender, arrastrar). Iconos clásicos del gizmo de navegación de Blender.
BUTTON_OPS = {
    "HOME": ("viewcube_nav.home", 'HOME', False),
    "ZOOM": ("view3d.zoom", 'VIEW_ZOOM', True),
    "PAN": ("view3d.move", 'VIEW_PAN', True),
    "CAMERA": ("viewcube_nav.toggle_camera", 'VIEW_CAMERA_UNSELECTED', False),
    "PROJECTION": ("viewcube_nav.toggle_projection", 'VIEW_PERSPECTIVE', False),
    "UNITS": ("viewcube_nav.units_menu", 'DRIVER_DISTANCE', False),
}
ARROW_ICON = {"UP": 'TRIA_UP', "DOWN": 'TRIA_DOWN', "LEFT": 'TRIA_LEFT', "RIGHT": 'TRIA_RIGHT',
              "ROLL_L": 'LOOP_BACK', "ROLL_R": 'LOOP_FORWARDS'}
BUTTON_R = 14.0          # radio de un botón (px a escala 1), como los botones nativos
ARROW_R = 10.0           # radio de una flecha
BAR_PAD = 3.0            # margen de la barra alrededor de los botones


class OGC_GGT_nav(bpy.types.GizmoGroup):
    """Orbit Gizmo Cube: orbit gem, rotation arrows and navigation buttons"""
    bl_idname = "VIEW3D_GGT_viewcube_nav"
    bl_label = "Orbit Gizmo Cube"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'PERSISTENT', 'SCALE'}

    @classmethod
    def poll(cls, context):
        s = getattr(context.window_manager, constants.PROP, None)
        return bool(s and s.enabled and context.region_data)

    def setup(self, context):
        self.cube = self.gizmos.new(OGC_GT_cube.bl_idname)
        self.bar = self.gizmos.new(OGC_GT_bar.bl_idname)          # antes que los botones: se dibuja detrás
        self.arrows = {}
        for name, icon in ARROW_ICON.items():
            gz = self.gizmos.new("GIZMO_GT_button_2d")
            props = gz.target_set_operator("viewcube_nav.orbit_step")
            props.direction = name
            gz.icon = icon
            gz.draw_options = {'BACKDROP'}
            gz.scale_basis = ARROW_R
            self.arrows[name] = gz
        self.buttons = {}
        for name in constants.BUTTONS:
            op, icon, drag = BUTTON_OPS[name]
            gz = self.gizmos.new("GIZMO_GT_button_2d")
            gz.target_set_operator(op)
            gz.icon = icon
            gz.show_drag = drag
            gz.draw_options = {'BACKDROP'}          # el círculo solo se ve al pasar el ratón (fondo común: la barra)
            gz.scale_basis = BUTTON_R
            self.buttons[name] = gz

    def draw_prepare(self, context):
        s = getattr(context.window_manager, constants.PROP)
        try:                                     # un workspace nuevo trae su propio gizmo nativo: se vuelve a ocultar
            sp = context.space_data
            if s.hide_native and sp is not None and sp.type == 'VIEW_3D' and sp.show_gizmo_navigate:
                sp.show_gizmo_navigate = False
        except Exception:
            pass
        L = hud.get_layout(context)
        acc = hud.NAV
        rv3d = context.region_data
        sc = context.preferences.system.ui_scale
        for name, gz in self.arrows.items():
            x, y = L.arrows[name]
            gz.matrix_basis[0][3], gz.matrix_basis[1][3] = x, y
            gz.color, gz.alpha = (0.0, 0.0, 0.0), 0.25 * s.opacity
            gz.color_highlight, gz.alpha_highlight = acc, 0.9
            gz.use_tooltip = s.show_tooltips
        persp = bool(rv3d and rv3d.is_perspective)
        in_cam = bool(rv3d and rv3d.view_perspective == 'CAMERA')
        for name, (x, y) in L.buttons:
            gz = self.buttons[name]
            gz.hide = not L.show_navbar
            gz.matrix_basis[0][3], gz.matrix_basis[1][3] = x, y
            gz.color, gz.alpha = acc, 0.0                  # sin burbuja propia: el fondo es la barra común
            gz.color_highlight, gz.alpha_highlight = acc, 0.9
            gz.use_tooltip = s.show_tooltips
            if name == "PROJECTION":
                gz.icon = 'VIEW_PERSPECTIVE' if persp else 'VIEW_ORTHO'
            elif name == "CAMERA":
                gz.icon = 'VIEW_CAMERA' if in_cam else 'VIEW_CAMERA_UNSELECTED'
        bar = self.bar
        bar.hide = not L.show_navbar or not L.buttons
        if L.buttons:
            ys = [p[1] for _n, p in L.buttons]
            hw = (BUTTON_R + BAR_PAD) * sc
            bar.rect = (L.buttons[0][1][0], max(ys) + hw, min(ys) - hw, hw)
        bar.color, bar.alpha = (0.09, 0.09, 0.1), 0.6 * s.opacity


classes = (OGC_GT_cube, OGC_GT_bar, OGC_GGT_nav)
