# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Selector en la tecla A con pie menus NATIVOS de Blender (sin dibujo propio).

    Toque rápido de A  -> seleccionar todo / nada, como siempre.
    Mantener A         -> pie menu de selección (malla u objeto).
    Pie de malla       -> "Loops" abre un segundo pie con los bucles del elemento elegido, cada uno en el hueco
                          que apunta hacia donde va el bucle; "Grow / Shrink" crece o encoge con la rueda
                          (el estado se muestra en la barra de estado de Blender)."""

import time

import bpy
from bpy.props import StringProperty

from . import items as IT
from ..ops import features as FT
from ..loops import core as LC
from .. import prefs as P

# Estado compartido entre el operador que abre el pie, el pie y la opción elegida.
_S = {"items": [], "res": [], "info": {}, "ses": None, "loops": []}

PIE_MESH = "OGCS_MT_pie_mesh"
PIE_OBJECT = "OGCS_MT_pie_object"
PIE_LOOPS = "OGCS_MT_pie_loops"
WARN = ("No ", "You need", "First select", "The selection", "Has no", "Error")


def _prepare_mesh(context):
    """Analiza la malla (fillets, chaflanes...) una vez, al abrir el pie, y guarda los conteos."""
    items = IT.mesh_items()
    try:
        res = FT.results(context)
    except Exception as ex:
        print("Select KMP:", ex)
        res = []
    info = {}
    for it in items:
        if not it.kind:
            continue
        feats = [r.features[i] for _, r in res for i in r.by_kind[it.kind]]
        it.count = len(feats)
        if feats:
            rs = [2 * f.radius if it.kind in ("HOLE", "BOSS") else f.radius for f in feats]
            lo, hi = min(rs), max(rs)
            pre = "Ø" if it.kind in ("HOLE", "BOSS") else "r"
            rng = (f"{pre} {FT.fmt_len(context, lo)}" if abs(hi - lo) <= 1e-6 * max(hi, 1e-9)
                   else f"{pre} {FT.fmt_len(context, lo)} – {FT.fmt_len(context, hi)}")
            info[it.key] = f"{len(feats)} {it.label.lower()} · {rng}"
    _S.update(items=items, res=res, info=info)


def open_pie(context):
    if context.mode == 'EDIT_MESH':
        _prepare_mesh(context)
        name = PIE_MESH
    else:
        _S.update(items=IT.object_items(), res=[], info={})
        name = PIE_OBJECT
    bpy.ops.wm.call_menu_pie('INVOKE_DEFAULT', name=name)


# ----------------------------------------------------------------- tecla A

class OGCS_OT_radial(bpy.types.Operator):
    bl_idname = "ogc_select.radial"
    bl_label = "Select KMP Pie Menu"
    bl_description = "Tap: select all. Hold: selection pie menu"
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        return (P.enabled() and context.area is not None and context.area.type == 'VIEW_3D'
                and context.mode in {'EDIT_MESH', 'OBJECT'})

    def invoke(self, context, event):
        p = P.get()
        self.tap_time = p.tap_time if p else 0.2
        self.tap_action = p.tap_action if p else 'TOGGLE'
        if self.tap_action == 'NONE':
            open_pie(context)
            return {'FINISHED'}
        self.t0 = time.perf_counter()
        self.start = (event.mouse_x, event.mouse_y)
        self._timer = context.window_manager.event_timer_add(0.02, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _stop(self, context):
        if getattr(self, "_timer", None):
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None

    def _tap(self, context):
        try:
            if context.mode == 'EDIT_MESH':
                bpy.ops.mesh.select_all(action=self.tap_action)
            else:
                bpy.ops.object.select_all(action=self.tap_action)
            bpy.ops.ed.undo_push(message="Select KMP: All")
        except RuntimeError:
            pass

    def modal(self, context, event):
        held = time.perf_counter() - self.t0
        if event.type == 'A' and event.value == 'RELEASE':
            self._stop(context)
            if held < self.tap_time:
                self._tap(context)
                return {'FINISHED'}
            open_pie(context)
            return {'FINISHED'}
        moved = abs(event.mouse_x - self.start[0]) + abs(event.mouse_y - self.start[1]) > 12
        if (event.type == 'TIMER' and held >= self.tap_time) or (event.type == 'MOUSEMOVE' and moved):
            self._stop(context)
            open_pie(context)
            return {'FINISHED'}
        if event.type == 'ESC':
            self._stop(context)
            return {'CANCELLED'}
        return {'RUNNING_MODAL'}

    def cancel(self, context):
        self._stop(context)


# ----------------------------------------------------------------- opción elegida

def _find(key, group):
    pool = _S["loops"] if group == 'LOOPS' else _S["items"]
    return next((it for it in pool if it.key == key), None)


class OGCS_OT_pie_pick(bpy.types.Operator):
    bl_idname = "ogc_select.pie_pick"
    bl_label = "Select"
    bl_description = "Shift adds · Ctrl removes"
    bl_options = {'REGISTER', 'UNDO', 'INTERNAL'}

    key: StringProperty(options={'SKIP_SAVE'})
    group: StringProperty(default='MAIN', options={'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        it = _find(properties.key, properties.group)
        if it is None:
            return cls.bl_description
        head = _S["info"].get(it.key) or ("None detected" if it.count == 0 else it.hint) or it.label
        return bpy.app.translations.pgettext_tip(head) + "\n" + bpy.app.translations.pgettext_tip(cls.bl_description)

    def invoke(self, context, event):
        self.mode = 'ADD' if event.shift else 'SUB' if event.ctrl else 'SET'
        return self.execute(context)

    def execute(self, context):
        it = _find(self.key, self.group)
        if it is None or it.run is None:
            return {'CANCELLED'}
        try:
            msg = it.run(context, getattr(self, "mode", 'SET'), _S)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            msg = f"Error: {ex}"
        if msg:
            self.report({'WARNING'} if msg.startswith(WARN) else {'INFO'}, msg)
        return {'FINISHED'}


class OGCS_OT_loops(bpy.types.Operator):
    bl_idname = "ogc_select.loops"
    bl_label = "Loops"
    bl_description = "Loops, rings and paths from the selected element, with the active pattern"
    bl_options = {'REGISTER', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def invoke(self, context, event):
        try:
            ses = LC.Session(context)
        except Exception as ex:
            self.report({'ERROR'}, f"Error: {ex}")
            return {'CANCELLED'}
        if ses.ref is None:
            self.report({'WARNING'}, f"First select a {LC.MODE_LABEL[LC.elem_mode(context)].lower()}")
            return {'CANCELLED'}
        _S["ses"] = ses
        _S["loops"] = IT.loop_items(ses, context.region, context.region_data)
        bpy.ops.wm.call_menu_pie('INVOKE_DEFAULT', name=PIE_LOOPS)
        return {'FINISHED'}


# ----------------------------------------------------------------- crecer / reducir

class OGCS_OT_grow(bpy.types.Operator):
    bl_idname = "ogc_select.grow"
    bl_label = "Grow / Shrink"
    bl_description = "Wheel grows or shrinks the selection; click or Enter accepts, Esc undoes"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def _snapshot(self, context):
        import bmesh
        snap = []
        for o in FT.cache.edit_objects(context):
            bm = bmesh.from_edit_mesh(o.data)
            act = bm.select_history.active
            snap.append((o, [v.index for v in bm.verts if v.select], [e.index for e in bm.edges if e.select],
                         [f.index for f in bm.faces if f.select],
                         (type(act).__name__, act.index) if act is not None else None))
        return snap

    def _restore(self, snap):
        import bmesh
        for o, vs, es, fs, act in snap:
            try:
                bm = bmesh.from_edit_mesh(o.data)
            except ReferenceError:
                continue
            for seq in (bm.verts, bm.edges, bm.faces):
                seq.ensure_lookup_table()
                for x in seq:
                    x.select = False
            for seq, ids in ((bm.verts, vs), (bm.edges, es), (bm.faces, fs)):
                for i in ids:
                    if i < len(seq):
                        seq[i].select = True
            bm.select_history.clear()
            if act:
                seq = {"BMVert": bm.verts, "BMEdge": bm.edges, "BMFace": bm.faces}[act[0]]
                if act[1] < len(seq):
                    bm.select_history.add(seq[act[1]])
            bmesh.update_edit_mesh(o.data, loop_triangles=False, destructive=False)

    def _count(self, context):
        import bmesh
        n = 0
        for o in FT.cache.edit_objects(context):
            bm = bmesh.from_edit_mesh(o.data)
            seq = bm.verts if self.el == 'VERT' else bm.edges if self.el == 'EDGE' else bm.faces
            n += sum(1 for x in seq if x.select)
        return n

    def _status(self, context, note=""):
        how = "faces" if self.face_step else "vertices"
        text = (f"Grow / Shrink: {self.lvl:+d}  ·  {self.n} {LC.ELEM_PLURAL[self.el]}"
                f"  ·  Wheel ↑ grow · ↓ shrink  ·  F: step by {how}  ·  Click / Enter accept  ·  Esc undo")
        if note:
            text += "  ·  " + note
        if context.area:
            context.area.header_text_set(text)
        try:
            context.workspace.status_text_set(text)
        except Exception:
            pass

    def _clear(self, context):
        if context.area:
            context.area.header_text_set(None)
        try:
            context.workspace.status_text_set(None)
        except Exception:
            pass

    def invoke(self, context, event):
        self.el = LC.elem_mode(context)
        self.snap = self._snapshot(context)
        if not any(s[1] for s in self.snap):
            self.report({'WARNING'}, f"First select a {LC.MODE_LABEL[self.el].lower()}")
            return {'CANCELLED'}
        p = P.get()
        self.face_step = p.grow_face_step if p else True
        self.lvl = 0
        self.n = self._count(context)
        self._status(context)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _step(self, context, step):
        try:
            if step > 0:
                bpy.ops.mesh.select_more(use_face_step=self.face_step)
            else:
                bpy.ops.mesh.select_less(use_face_step=self.face_step)
        except RuntimeError as ex:
            self._status(context, str(ex).split("\n")[0])
            return
        n = self._count(context)
        if n == self.n:
            self._status(context, "It can't grow any more" if step > 0 else "It can't shrink any more")
            return
        self.lvl += step
        self.n = n
        self._status(context)

    def modal(self, context, event):
        et, ev = event.type, event.value
        if et in {'WHEELUPMOUSE', 'NUMPAD_PLUS', 'EQUAL', 'UP_ARROW'} and ev in {'PRESS', 'ANY', 'NOTHING'}:
            self._step(context, 1)
        elif et in {'WHEELDOWNMOUSE', 'NUMPAD_MINUS', 'MINUS', 'DOWN_ARROW'} and ev in {'PRESS', 'ANY', 'NOTHING'}:
            self._step(context, -1)
        elif et == 'F' and ev == 'PRESS':
            self.face_step = not self.face_step
            p = P.get()
            if p:
                p.grow_face_step = self.face_step
            self._status(context)
        elif et in {'LEFTMOUSE', 'RET', 'NUMPAD_ENTER', 'SPACE'} and ev == 'PRESS':
            self._clear(context)
            return {'FINISHED'}
        elif et in {'ESC', 'RIGHTMOUSE'} and ev == 'PRESS':
            self._restore(self.snap)
            self._clear(context)
            return {'CANCELLED'}
        elif et in {'MIDDLEMOUSE', 'TRACKPADPAN', 'TRACKPADZOOM'}:
            return {'PASS_THROUGH'}
        return {'RUNNING_MODAL'}

    def cancel(self, context):
        self._clear(context)


# ----------------------------------------------------------------- pie menus nativos

def _pick(lay, it, group='MAIN'):
    """Botón de una opción: texto con el conteo y desactivado si no hay nada que elegir."""
    text = bpy.app.translations.pgettext_iface(it.label)
    if it.count is not None:
        text = f"{text} ({it.count})"
    col = lay.column()
    col.enabled = it.count != 0
    op = col.operator(OGCS_OT_pie_pick.bl_idname, text=text, icon=it.icon, translate=False)
    op.key = it.key
    op.group = group


def _emit(pie, slots):
    """Rellena el pie en el orden de Blender (W, E, S, N, NW, NE, SW, SE); un hueco vacío queda en blanco."""
    for name in IT.PIE_ORDER:
        content = slots.get(name)
        if content is None:
            pie.separator()
        else:
            content(pie)


class OGCS_MT_pie_mesh(bpy.types.Menu):
    bl_idname = PIE_MESH
    bl_label = "Select KMP"

    def draw(self, context):
        by = {it.key: it for it in _S["items"]}

        def one(key):
            return lambda pie: _pick(pie, by[key])

        def bottom(pie):
            col = pie.column(align=True)
            _pick(col, by["INVERT"])
            col.operator(OGCS_OT_loops.bl_idname, text="Loops…", icon='EDGESEL')
            col.operator(OGCS_OT_grow.bl_idname, icon='ADD')

        # Mismo orden que el radial anterior (horario desde arriba): All, Fillets, Chamfers, Holes,
        # Invert (+ Loops y Grow), Bosses, Similar, Linked.
        _emit(self.layout.menu_pie(), {"N": one("ALL"), "NE": one("FILLET"), "E": one("CHAMFER"),
                                       "SE": one("HOLE"), "S": bottom, "SW": one("BOSS"),
                                       "W": one("SIMILAR"), "NW": one("LINKED")})


class OGCS_MT_pie_object(bpy.types.Menu):
    bl_idname = PIE_OBJECT
    bl_label = "Select KMP"

    def draw(self, context):
        by = {it.key: it for it in _S["items"]}

        def one(key):
            return lambda pie: _pick(pie, by[key])

        _emit(self.layout.menu_pie(), {"N": one("ALL"), "NE": one("TYPE"), "E": one("DESCENDANTS"),
                                       "SE": one("ANCESTORS"), "S": one("INVERT"), "SW": one("COLLECTION"),
                                       "W": one("DATA"), "NW": one("MATERIAL")})


class OGCS_MT_pie_loops(bpy.types.Menu):
    bl_idname = PIE_LOOPS
    bl_label = "Loops"

    def draw(self, context):
        placed = IT.place_by_angle(_S["loops"])
        slots = {name: (lambda pie, it=it: _pick(pie, it, 'LOOPS')) for name, it in placed.items()}
        ses = _S.get("ses")
        if ses is not None:
            free = [s for s, _ in IT.SLOTS if s not in slots]
            if free:                                        # el patrón activo, en el hueco que quede libre
                sp = context.scene.ogc_select
                slots[free[-1]] = lambda pie: pie.prop(sp, "pattern", text="")
        _emit(self.layout.menu_pie(), slots)


classes = (OGCS_OT_radial, OGCS_OT_pie_pick, OGCS_OT_loops, OGCS_OT_grow,
           OGCS_MT_pie_mesh, OGCS_MT_pie_object, OGCS_MT_pie_loops)
