# Extrae la malla a numpy, analiza y guarda el resultado por objeto.
import bpy
import bmesh
import numpy as np

from . import analyzer as AZ
from .. import prefs as P

_cache = {}   # (obj.name, data.name) -> (firma, Analysis)
_last = {}    # obj.name -> Analysis (último resultado, para el overlay)


def cfg():
    p = P.get()
    if p is None:
        return AZ.Cfg()
    return AZ.Cfg(flat=p.flat_angle, sharp=p.sharp_angle, strip=p.strip_factor,
                  fillet_max=p.fillet_max, cham_min=p.cham_min, cham_max=p.cham_max)


def mesh_arrays(obj):
    if obj.mode == 'EDIT':
        obj.update_from_editmode()
    me = obj.data
    nv, nl, npoly = len(me.vertices), len(me.loops), len(me.polygons)
    V = np.empty(nv * 3, np.float32)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3).astype(np.float64)
    M = np.array(obj.matrix_world, dtype=np.float64)
    V = V @ M[:3, :3].T + M[:3, 3]
    lv = np.empty(nl, np.int32)
    me.loops.foreach_get("vertex_index", lv)
    ps = np.empty(npoly, np.int32)
    pt = np.empty(npoly, np.int32)
    me.polygons.foreach_get("loop_start", ps)
    me.polygons.foreach_get("loop_total", pt)
    if hasattr(me, "calc_loop_triangles"):
        me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tv = np.empty(nt * 3, np.int32)
    tp = np.empty(nt, np.int32)
    me.loop_triangles.foreach_get("vertices", tv)
    me.loop_triangles.foreach_get("polygon_index", tp)
    return V, lv, ps, pt, tv.reshape(-1, 3), tp


def analyze(obj, force=False):
    V, lv, ps, pt, tv, tp = mesh_arrays(obj)
    c = cfg()
    sig = (len(V), len(ps), round(float(V.sum()), 6), round(float(np.abs(V).sum()), 6)) + c.key()
    key = (obj.name, obj.data.name)
    hit = _cache.get(key)
    if hit and hit[0] == sig and not force:
        _last[obj.name] = hit[1]
        return hit[1]
    res = AZ.analyze(V, lv, ps, pt, c, tv, tp)
    _cache[key] = (sig, res)
    _last[obj.name] = res
    return res


def last(obj):
    return _last.get(obj.name)


def clear():
    _cache.clear()
    _last.clear()


# ----------------------------------------------------------------- selección

def edit_objects(context):
    objs = getattr(context, "objects_in_mode_unique_data", None) or []
    out = [o for o in objs if o.type == 'MESH']
    if not out and context.edit_object and context.edit_object.type == 'MESH':
        out = [context.edit_object]
    return sorted(out, key=lambda o: o.name)


def selected_faces(obj):
    bm = bmesh.from_edit_mesh(obj.data)
    return [i for i, f in enumerate(bm.faces) if f.select]


def apply(context, picks, mode='SET'):
    """picks: lista de (obj, array de índices de cara). mode: SET / ADD / SUB."""
    p = P.get()
    ts = context.tool_settings
    if mode != 'SUB' and p and p.auto_face_mode and tuple(ts.mesh_select_mode) != (False, False, True):
        ts.mesh_select_mode = (False, False, True)
    if mode == 'SET':
        bpy.ops.mesh.select_all(action='DESELECT')
    total = 0
    for obj, faces in picks:
        me = obj.data
        bm = bmesh.from_edit_mesh(me)
        bm.faces.ensure_lookup_table()
        nf = len(bm.faces)
        faces = [int(i) for i in faces if 0 <= i < nf]
        if mode == 'SUB':
            for i in faces:
                bm.faces[i].select_set(False)
            for f in bm.faces:
                if f.select:
                    f.select_set(True)
        else:
            for i in faces:
                bm.faces[i].select_set(True)
        total += len(faces)
        bmesh.update_edit_mesh(me, loop_triangles=False, destructive=False)
    return total
