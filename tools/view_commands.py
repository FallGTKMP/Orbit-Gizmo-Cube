# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Operadores de Blender que realizan los cambios de orientación con animación y alternan el tipo de proyección de la vista."""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatVectorProperty, StringProperty
from mathutils import Quaternion

from . import actions
from ..core import constants, cube_math


class OGC_OT_set_view(bpy.types.Operator):
    """Operador encargado de cambiar la orientación de la vista hacia una cara, arista o esquina del cubo. Puede animar la transición para que el movimiento no sea brusco."""
    bl_idname = "viewcube_nav.set_view"
    bl_label = "Set View"
    bl_description = "Turn the view to a direction, optionally framing the selection"
    bl_options = {'INTERNAL'}

    rotation: FloatVectorProperty(size=4, subtype='QUATERNION',
                                  default=(1, 0, 0, 0))
    frame: BoolProperty(default=True)
    axis: StringProperty(default="")   # FRONT, BACK, TOP... o vacío si no es una cara

    @classmethod
    def poll(cls, context):
        """Comprueba que el operador se esté ejecutando desde una vista 3D válida y que exista la información de región necesaria para modificar la orientación."""
        return bool(context.space_data and context.space_data.type == 'VIEW_3D'
                    and context.region_data)

    def invoke(self, context, event):
        """Inicia el cambio de vista solicitado. Guarda la orientación, el centro y la distancia actuales, prepara el temporizador de animación y determina el destino de la transición."""
        rv3d = context.region_data
        s = getattr(context.window_manager, constants.PROP)
        # La vista de la cámara no tiene rotación propia a partir de la cual animar.
        actions.leave_camera(context)
        actions.unlock_axis_view(context)
        self.q0 = actions.current_rotation(context)
        self.q1 = Quaternion(self.rotation).normalized()
        if self.q0.dot(self.q1) < 0:
            self.q1 = Quaternion([-c for c in self.q1])
        # La proyección, ya sea en perspectiva u ortográfica, se deja tal cual.
        self.l0, self.d0 = rv3d.view_location.copy(), rv3d.view_distance
        self.l1, self.d1 = self.l0.copy(), self.d0
        if self.frame:
            res = actions.compute_frame(context, self.q1)
            if res:
                self.l1, self.d1 = res[0], res[1] * s.frame_margin
        self.dur = s.anim_time
        if self.dur <= 0.001:
            self._apply(context, 1.0)
            self._finish(context)
            return {'FINISHED'}
        self.t0 = time.time()
        wm = context.window_manager
        self._timer = wm.event_timer_add(1 / 90, window=context.window)
        wm.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _apply(self, context, e):
        """Aplica un punto intermedio de la animación. Interpola la orientación y la distancia entre el estado inicial y el destino para producir un movimiento progresivo."""
        rv3d = context.region_data
        if rv3d is None:
            return
        rv3d.view_rotation = self.q0.slerp(self.q1, e)
        rv3d.view_location = self.l0.lerp(self.l1, e)
        rv3d.view_distance = self.d0 + (self.d1 - self.d0) * e
        actions.redraw(context)

    def _finish(self, context):
        """Al llegar a una cara del cubo, deja la vista registrada como Frontal / Trasera / Superior... para que Blender dibuje la cuadrícula y los ejes del plano."""
        if not self.axis:
            return
        s = getattr(context.window_manager, constants.PROP)
        actions.snap_axis_view(context, self.axis, s.axis_ortho)

    def _end(self, context):
        """Detiene la animación y elimina el temporizador que se había registrado para actualizar la vista."""
        context.window_manager.event_timer_remove(self._timer)

    def modal(self, context, event):
        """Recibe los eventos mientras se reproduce la animación. Actualiza la vista en cada intervalo, termina al llegar al destino y permite cancelar o interrumpir el movimiento con la entrada del usuario."""
        if event.type == 'TIMER':
            t = min((time.time() - self.t0) / self.dur, 1.0)
            self._apply(context, 1 - (1 - t) ** 3)
            if t >= 1.0:
                self._end(context)
                self._finish(context)
                return {'FINISHED'}
            return {'RUNNING_MODAL'}
        if event.value == 'PRESS' and event.type in {
                'ESC', 'LEFTMOUSE', 'MIDDLEMOUSE', 'RIGHTMOUSE',
                'WHEELUPMOUSE', 'WHEELDOWNMOUSE'}:
            self._end(context)
            return {'FINISHED', 'PASS_THROUGH'}
        return {'PASS_THROUGH'}

    def cancel(self, context):
        """Limpia los recursos de la animación cuando Blender cancela el operador. Comprueba que el temporizador pueda retirarse sin provocar un error adicional."""
        try:
            self._end(context)
        except Exception:  
            pass


class OGC_OT_toggle_projection(bpy.types.Operator):
    """Operador que alterna la proyección de la vista 3D entre perspectiva y ortográfica mediante la función central de acciones."""
    bl_idname = "viewcube_nav.toggle_projection"
    bl_label = "Perspective / Orthographic"
    bl_description = "Switch the 3D view between perspective and orthographic"
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        """Comprueba que el operador se esté ejecutando desde una vista 3D válida y que exista la información de región necesaria para modificar la orientación."""
        return bool(context.space_data and context.space_data.type == 'VIEW_3D'
                    and context.region_data)

    def execute(self, context):
        """Ejecuta el cambio de proyección y comunica a Blender que la operación terminó correctamente."""
        actions.toggle_projection(context)
        return {'FINISHED'}


def _in_view3d(context):
    return bool(context.space_data and context.space_data.type == 'VIEW_3D' and context.region_data)


class OGC_OT_home(bpy.types.Operator):
    """Vista de inicio: isométrica y encuadrando la selección (botón de la casa)."""
    bl_idname = "viewcube_nav.home"
    bl_label = "Home View"
    bl_description = "Home view (isometric, frames the selection)"
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return _in_view3d(context)

    def invoke(self, context, event):
        q = cube_math.rotation_from_dir(constants.HOME_DIRECTION)
        bpy.ops.viewcube_nav.set_view('INVOKE_DEFAULT', rotation=q, frame=True)
        return {'FINISHED'}


class OGC_OT_orbit_step(bpy.types.Operator):
    """Flechas alrededor del cubo: giran la vista un paso (Arrow Step) en su dirección."""
    bl_idname = "viewcube_nav.orbit_step"
    bl_label = "Orbit Step"
    bl_description = "Orbit the view one step in this direction"
    bl_options = {'INTERNAL'}

    direction: EnumProperty(name="Direction", items=[
        ('UP', "Up", ""), ('DOWN', "Down", ""), ('LEFT', "Left", ""), ('RIGHT', "Right", ""),
        ('ROLL_L', "Roll Left", ""), ('ROLL_R', "Roll Right", "")])

    @classmethod
    def poll(cls, context):
        return _in_view3d(context)

    def invoke(self, context, event):
        s = getattr(context.window_manager, constants.PROP)
        q = actions.arrow_rotation(actions.current_rotation(context), self.direction, s.step_angle)
        bpy.ops.viewcube_nav.set_view('INVOKE_DEFAULT', rotation=tuple(q), frame=False)
        return {'FINISHED'}


class OGC_OT_toggle_camera(bpy.types.Operator):
    """Entra o sale de la vista de la cámara activa."""
    bl_idname = "viewcube_nav.toggle_camera"
    bl_label = "Toggle Camera View"
    bl_description = "Enter or leave the active camera view"
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return _in_view3d(context)

    def execute(self, context):
        actions.toggle_camera(context)
        return {'FINISHED'}


class OGC_OT_units_menu(bpy.types.Operator):
    """Abre el menú nativo de unidades (botón de la regla)."""
    bl_idname = "viewcube_nav.units_menu"
    bl_label = "Units"
    bl_description = "Units: click to change"
    bl_options = {'INTERNAL'}

    def invoke(self, context, event):
        bpy.ops.wm.call_menu('INVOKE_DEFAULT', name="VIEW3D_MT_viewcube_units")
        return {'FINISHED'}


classes = (OGC_OT_set_view, OGC_OT_toggle_projection, OGC_OT_home, OGC_OT_orbit_step, OGC_OT_toggle_camera,
           OGC_OT_units_menu)
