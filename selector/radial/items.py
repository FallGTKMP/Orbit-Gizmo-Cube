# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Opciones de los pie menus del selector (malla, objeto y bucles). Cada opción sabe qué hacer (run) y con qué
texto e icono nativo de Blender se muestra. Los textos van en inglés; Blender los traduce con su propio sistema."""

import math

import bpy

from ..detect import analyzer as AZ
from ..ops import features as FT
from ..loops import core as LC


class Item:
    __slots__ = ("key", "label", "icon", "kind", "run", "count", "hint", "ang", "data")

    def __init__(self, key, label, icon, run, kind=None, hint=""):
        self.key, self.label, self.icon, self.run, self.kind, self.hint = key, label, icon, run, kind, hint
        self.count = None    # número de rasgos / elementos (None = no aplica)
        self.ang = None      # dirección en pantalla (rad, 0 = arriba, horario); solo bucles
        self.data = None     # candidato de bucle (índice o 'ALL')


def _op(fn, **kw):
    try:
        fn(**kw)
        return None
    except RuntimeError as ex:
        return str(ex).split("\n")[0].replace("Error: ", "")


# ----------------------------------------------------------------- malla

def _mesh_all(ctx, mode, st):
    act = 'DESELECT' if mode == 'SUB' else 'SELECT' if mode == 'ADD' else 'TOGGLE'
    return _op(bpy.ops.mesh.select_all, action=act)


def _mesh_invert(ctx, mode, st):
    return _op(bpy.ops.mesh.select_all, action='INVERT')


def _mesh_kind(kind):
    def run(ctx, mode, st):
        n = FT.select_kind(ctx, kind, mode, st.get("res"))
        name = FT.KIND_LABEL[kind].lower()
        return f"No {name} found" if n == 0 else f"{n} {name}"
    return run


def _mesh_similar(ctx, mode, st):
    n = FT.select_similar(ctx, mode, st.get("res"))
    if n is None:
        return "First select a face of a feature"
    return "The selection touches no feature" if n == 0 else f"{n} similar features"


def _mesh_linked(ctx, mode, st):
    return _op(bpy.ops.mesh.select_linked, delimit=set())


def mesh_items():
    return [
        Item("ALL", "All / None", 'RESTRICT_SELECT_OFF', _mesh_all, hint="Toggle the whole mesh"),
        Item("FILLET", "Fillets", 'MOD_BEVEL', _mesh_kind(AZ.FILLET), AZ.FILLET),
        Item("CHAMFER", "Chamfers", 'MOD_SOLIDIFY', _mesh_kind(AZ.CHAMFER), AZ.CHAMFER),
        Item("HOLE", "Holes", 'MESH_CIRCLE', _mesh_kind(AZ.HOLE), AZ.HOLE),
        Item("INVERT", "Invert", 'ARROW_LEFTRIGHT', _mesh_invert, hint="Invert the selection"),
        Item("BOSS", "Shafts / Bosses", 'MESH_CYLINDER', _mesh_kind(AZ.BOSS), AZ.BOSS),
        Item("SIMILAR", "Similar", 'SELECT_EXTEND', _mesh_similar, hint="Same type and radius as the selection"),
        Item("LINKED", "Linked", 'LINKED', _mesh_linked, hint="The whole connected island"),
    ]


# ----------------------------------------------------------------- objeto

def _obj_all(ctx, mode, st):
    act = 'DESELECT' if mode == 'SUB' else 'SELECT' if mode == 'ADD' else 'TOGGLE'
    return _op(bpy.ops.object.select_all, action=act)


def _obj_invert(ctx, mode, st):
    return _op(bpy.ops.object.select_all, action='INVERT')


def _grouped(kind, always_extend=False):
    def run(ctx, mode, st):
        if ctx.view_layer.objects.active is None:
            return "You need an active object"
        return _op(bpy.ops.object.select_grouped, type=kind, extend=always_extend or mode == 'ADD')
    return run


def _linked(kind):
    def run(ctx, mode, st):
        if ctx.view_layer.objects.active is None:
            return "You need an active object"
        return _op(bpy.ops.object.select_linked, type=kind, extend=mode == 'ADD')
    return run


def _family(up):
    """Ascendientes (up) o descendientes del activo, en toda la cadena. Respeta SET / ADD / SUB."""
    def run(ctx, mode, st):
        act = ctx.view_layer.objects.active
        if act is None:
            return "You need an active object"
        if up:
            fam, p = [], act.parent
            while p is not None:
                fam.append(p)
                p = p.parent
        else:
            fam = list(act.children_recursive)
        vl = ctx.view_layer
        fam = [o for o in fam if o.name in vl.objects and o.visible_get(view_layer=vl)]
        if not fam:
            return "Has no ancestors" if up else "Has no descendants"
        if mode == 'SET':
            for o in ctx.selected_objects:
                o.select_set(False)
            act.select_set(True)
        on = mode != 'SUB'
        for o in fam:
            try:
                o.select_set(on)
            except RuntimeError:
                pass
        return f"{len(fam)} ancestors" if up else f"{len(fam)} descendants"
    return run


def object_items():
    return [
        Item("ALL", "All / None", 'RESTRICT_SELECT_OFF', _obj_all, hint="Toggle all objects"),
        Item("TYPE", "Same Type", 'OBJECT_DATA', _grouped('TYPE'), hint="Meshes, curves, lights…"),
        Item("DESCENDANTS", "Descendants", 'TRIA_DOWN_BAR', _family(False),
             hint="Children, grandchildren… the whole line below the active"),
        Item("ANCESTORS", "Ancestors", 'TRIA_UP_BAR', _family(True),
             hint="Parent, grandparent… up to the root of the active"),
        Item("INVERT", "Invert", 'ARROW_LEFTRIGHT', _obj_invert, hint="Invert the selection"),
        Item("COLLECTION", "Collection", 'OUTLINER_COLLECTION', _grouped('COLLECTION'),
             hint="Objects of the same collection"),
        Item("DATA", "Same Data", 'MESH_DATA', _linked('OBDATA'), hint="Instances of the same mesh"),
        Item("MATERIAL", "Material", 'MATERIAL', _linked('MATERIAL'), hint="Same material"),
    ]


# ----------------------------------------------------------------- bucles (pie "Loops")

KIND_ICON = {'VLOOP': 'VERTEXSEL', 'ELOOP': 'EDGESEL', 'ERING': 'MOD_ARRAY', 'FLOOP': 'FACESEL'}


def _loop_run(ses, choice):
    def run(ctx, mode, st):
        return ses.apply(choice, LC.current_pattern(ctx), mode)
    return run


def _path_run(ctx, mode, st):
    return LC.path_select(LC.current_pattern(ctx))


def loop_items(ses, region, rv3d):
    """Candidatos de bucle del elemento elegido. ang = dirección del bucle en pantalla, para colocarlo en el
    hueco del pie que apunta hacia donde va el bucle."""
    out = []
    nv = 0
    for i, c in enumerate(ses.cands):
        if c.kind == 'ELOOP':
            lab, hint = "Loop", "Loop along the edge"
        elif c.kind == 'ERING':
            lab, hint = "Ring", "Edges parallel to the chosen one"
        else:
            nv += 1
            lab, hint = f"Direction {nv}", "The loop going in this direction"
        it = Item(f"L{i}", lab, KIND_ICON[c.kind], _loop_run(ses, i), hint=hint)
        it.data = i
        it.ang = ses.screen_angle(i, region, rv3d)
        out.append(it)
    if len(ses.cands) >= 2:
        lab = {'VERT': "All", 'EDGE': "Loop + Ring", 'FACE': "Both"}[ses.mode]
        it = Item("ALL", lab, 'SELECT_EXTEND', _loop_run(ses, 'ALL'), hint="All directions at once")
        it.data = 'ALL'
        out.append(it)
    if ses.total_sel >= 2:
        out.append(Item("PATH", "Shortest Path", 'CURVE_PATH', _path_run,
                        hint="Shortest path between the last two picked"))
    pat = None
    for it in out:
        if it.data is not None:
            if pat is None:
                pat = LC.current_pattern(bpy.context)
            it.count = ses.count(it.data, pat)
    return out


# ----------------------------------------------------------------- huecos del pie

# Huecos del pie de Blender: (nombre, ángulo en grados desde arriba, sentido horario).
SLOTS = (("N", 0), ("NE", 45), ("E", 90), ("SE", 135), ("S", 180), ("SW", 225), ("W", 270), ("NW", 315))
# Orden en el que Blender reparte los elementos de layout.menu_pie().
PIE_ORDER = ("W", "E", "S", "N", "NW", "NE", "SW", "SE")


def place_by_angle(items, taken=()):
    """Coloca cada opción con dirección (ang) en el hueco libre más cercano; las demás, en los huecos que sobren."""
    free = [s for s, _ in SLOTS if s not in taken]
    deg = dict(SLOTS)
    out = {}
    for it in [i for i in items if i.ang is not None] + [i for i in items if i.ang is None]:
        if not free:
            break
        if it.ang is None:
            slot = free[0]
        else:
            a = math.degrees(it.ang) % 360.0
            slot = min(free, key=lambda s: min(abs(a - deg[s]), 360.0 - abs(a - deg[s])))
        free.remove(slot)
        out[slot] = it
    return out
