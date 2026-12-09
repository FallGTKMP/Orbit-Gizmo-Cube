# Bucles, anillos y patrones sobre la selección en Edit Mode (usa walk.py para recorrer).
import math

import bmesh
import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d

from . import walk as W
from ..detect import cache

MODE_LABEL = {'VERT': "Vértice", 'EDGE': "Arista", 'FACE': "Cara"}
ELEM_PLURAL = {'VERT': "vértices", 'EDGE': "aristas", 'FACE': "caras"}
PATTERN_ITEMS = [
    ('1', "Continuo", "Todo el bucle"),
    ('10', "1 · 1", "Uno sí, uno no (intercalado)"),
    ('100', "1 · 2", "Uno sí, dos no"),
    ('110', "2 · 1", "Dos sí, uno no"),
    ('1100', "2 · 2", "Dos sí, dos no"),
    ('1000', "1 · 3", "Uno sí, tres no"),
    ('CUSTOM', "Propio", "Patrón escrito a mano con 1 y 0"),
]
PATTERN_KEYS = [k for k, _, _ in PATTERN_ITEMS]
SEAM_NOTE = " (el bucle no es múltiplo del patrón: hay un salto en la unión)"


def elem_mode(context):
    v, e, f = context.tool_settings.mesh_select_mode
    return 'EDGE' if e else 'VERT' if v else 'FACE'


def current_pattern(context):
    sp = context.scene.ogc_select
    if sp.pattern == 'CUSTOM':
        return W.clean_pattern(sp.pattern_custom)
    return sp.pattern


def cycle_pattern(context, step):
    sp = context.scene.ogc_select
    i = PATTERN_KEYS.index(sp.pattern) if sp.pattern in PATTERN_KEYS else 0
    sp.pattern = PATTERN_KEYS[(i + step) % len(PATTERN_KEYS)]
    return current_pattern(context)


def _seq(bm, mode):
    return bm.verts if mode == 'VERT' else bm.edges if mode == 'EDGE' else bm.faces


def _type(mode):
    return bmesh.types.BMVert if mode == 'VERT' else bmesh.types.BMEdge if mode == 'EDGE' else bmesh.types.BMFace


def ctr(el):
    if isinstance(el, bmesh.types.BMVert):
        return el.co.copy()
    if isinstance(el, bmesh.types.BMEdge):
        return (el.verts[0].co + el.verts[1].co) * 0.5
    return el.calc_center_median()


def seeds(bm, mode, limit=256):
    """Elementos seleccionados del modo actual, con el activo primero."""
    T = _type(mode)
    sel = [x for x in _seq(bm, mode) if x.select and not x.hide]
    n = len(sel)
    act = bm.select_history.active
    if isinstance(act, T) and act.select:
        sel = [act] + [x for x in sel if x is not act]
    return sel[:limit], n


def write_sel(bm, mode, final, active=None):
    for v in bm.verts:
        v.select = False
    for e in bm.edges:
        e.select = False
    for f in bm.faces:
        f.select = False
    for x in final:
        x.select_set(True)
    bm.select_history.clear()
    if active is not None and active.select:
        bm.select_history.add(active)
    bm.select_flush_mode()


def _dir(c, M):
    """(p0 local, p1 local, bidireccional) para orientar el candidato en pantalla."""
    L, s = len(c.items), c.seed
    el = c.items[s]
    if L < 2:
        if isinstance(el, bmesh.types.BMEdge):
            return el.verts[0].co.copy(), el.verts[1].co.copy(), True
        return None
    if c.closed or s + 1 < L:
        nb, bidi = c.items[(s + 1) % L], (c.closed or s > 0)
    else:
        nb, bidi = c.items[s - 1], False
    return ctr(el), ctr(nb), bidi


def _wdir(c, M):
    d = _dir(c, M)
    if d is None:
        return None
    v = M.to_3x3() @ (d[1] - d[0])
    return v.normalized() if v.length > 1e-12 else None


# ----------------------------------------------------------------- sesión del radial

class Session:
    def __init__(self, context):
        self.mode = elem_mode(context)
        self.rows = []          # [obj, bm, M, seeds]
        self.total_sel = 0
        act = context.view_layer.objects.active
        for o in cache.edit_objects(context):
            bm = bmesh.from_edit_mesh(o.data)
            sds, n = seeds(bm, self.mode)
            self.total_sel += n
            if sds:
                self.rows.append([o, bm, o.matrix_world.copy(), sds])
        self.rows.sort(key=lambda r: r[0] != act)
        self._picks = {}
        self.ref = None
        self.cands = []
        if self.rows:
            o, bm, M, sds = self.rows[0]
            self.ref = sds[0]
            self.refM = M
            self.cands = W.candidates(self.ref, self.mode)
            self.wdirs = [_wdir(c, M) for c in self.cands]

    @property
    def ok(self):
        return bool(self.cands)

    def screen_angle(self, i, region, rv3d):
        d = _dir(self.cands[i], self.refM)
        if d is None:
            return None
        M = self.refM
        a = location_3d_to_region_2d(region, rv3d, M @ d[0])
        b = location_3d_to_region_2d(region, rv3d, M @ d[1])
        if a is None or b is None:
            return None
        dx, dy = b.x - a.x, b.y - a.y
        if math.hypot(dx, dy) < 1e-3:
            return None
        ang = math.atan2(dx, dy)            # 0 = arriba, sentido horario
        if d[2]:                            # bucle en ambos sentidos: dejarlo en la mitad superior
            if ang > math.pi / 2:
                ang -= math.pi
            elif ang <= -math.pi / 2:
                ang += math.pi
        return ang % math.tau

    def seed_screen(self, region, rv3d):
        if self.ref is None:
            return None
        return location_3d_to_region_2d(region, rv3d, self.refM @ ctr(self.ref))

    def picks(self, choice, pat):
        """{obj.name: (elegidos, saltados)}, salto_en_unión, nº de secuencias."""
        key = (choice, pat)
        if key in self._picks:
            return self._picks[key]
        out, seam, nseq = {}, False, 0
        K = D = None
        if choice != 'ALL':
            K, D = self.cands[choice].kind, self.wdirs[choice]
        for o, bm, M, sds in self.rows:
            chosen, inseq, covered = set(), set(), set()
            for s in sds:
                if s in covered:
                    continue
                cands = self.cands if s is self.ref else W.candidates(s, self.mode)
                if not cands:
                    continue
                if choice == 'ALL':
                    use = cands
                elif s is self.ref:
                    use = [cands[choice]]
                else:
                    same = [c for c in cands if c.kind == K]
                    if not same:
                        continue
                    if D is not None and len(same) > 1:
                        def score(c):
                            w = _wdir(c, M)
                            return abs(w.dot(D)) if w is not None else -1.0
                        use = [max(same, key=score)]
                    else:
                        use = [same[0]]
                for c in use:
                    sel, sm = W.apply_pattern(c, pat)
                    seam |= sm
                    nseq += 1
                    chosen.update(sel)
                    inseq.update(c.items)
                    covered.update(c.items)
            out[o.name] = (chosen, inseq - chosen)
        res = (out, seam, nseq)
        self._picks[key] = res
        return res

    def count(self, choice, pat):
        return sum(len(c) for c, _ in self.picks(choice, pat)[0].values())

    def geometry(self, choice, pat):
        """Posiciones de mundo para la vista previa: {'on': {...}, 'off': {...}}."""
        pk = self.picks(choice, pat)[0]
        on = {"pts": [], "lines": [], "tris": []}
        off = {"pts": [], "lines": [], "tris": []}
        for o, bm, M, sds in self.rows:
            ch, sk = pk.get(o.name, (set(), set()))
            for dst, els in ((on, ch), (off, sk)):
                for el in els:
                    if isinstance(el, bmesh.types.BMVert):
                        dst["pts"].append(tuple(M @ el.co))
                    elif isinstance(el, bmesh.types.BMEdge):
                        dst["lines"] += [tuple(M @ el.verts[0].co), tuple(M @ el.verts[1].co)]
                    else:
                        vs = [tuple(M @ v.co) for v in el.verts]
                        for k in range(1, len(vs) - 1):
                            dst["tris"] += [vs[0], vs[k], vs[k + 1]]
            if self.mode == 'VERT':      # el camino del bucle, tenue, para ver la dirección
                allv = ch | sk
                es = {e for v in allv for e in v.link_edges if e.verts[0] in allv and e.verts[1] in allv}
                for e in es:
                    off["lines"] += [tuple(M @ e.verts[0].co), tuple(M @ e.verts[1].co)]
        return on, off

    def apply(self, choice, pat, op_mode):
        pk, seam, nseq = self.picks(choice, pat)
        n = 0
        for o, bm, M, sds in self.rows:
            chosen = pk.get(o.name, (set(), set()))[0]
            prev = {x for x in _seq(bm, self.mode) if x.select}
            final = chosen if op_mode == 'SET' else prev | chosen if op_mode == 'ADD' else prev - chosen
            n += len(chosen)
            act = self.ref if self.ref in final else None
            write_sel(bm, self.mode, final, act)
            bmesh.update_edit_mesh(o.data, loop_triangles=False, destructive=False)
        if n == 0:
            return "No se encontró ningún bucle"
        msg = f"{n} {ELEM_PLURAL[self.mode]} · {W.describe_pattern(pat)}"
        return msg + (SEAM_NOTE if seam else "")


def path_select(pat):
    nth = W.simple_nth(pat) or (1, 0)
    try:
        bpy.ops.mesh.shortest_path_select(use_fill=False, nth=nth[0], skip=nth[1], offset=0)
    except RuntimeError as ex:
        return str(ex).split("\n")[0].replace("Error: ", "")
    note = "" if W.simple_nth(pat) else " (patrón propio no aplica a la ruta: continuo)"
    return "Ruta más corta · " + W.describe_pattern(pat if W.simple_nth(pat) else "1") + note


# ----------------------------------------------------------------- doble clic

def _nearest(els, M, region, rv3d, mxy):
    best, bd = None, 1e30
    for el in els:
        p = location_3d_to_region_2d(region, rv3d, M @ ctr(el))
        if p is None:
            continue
        d = (p.x - mxy[0]) ** 2 + (p.y - mxy[1]) ** 2
        if d < bd:
            best, bd = el, d
    return best


def _native(ring, **kw):
    """Bucle/anillo nativo bajo el cursor. En Blender 5.x 'ring' ya no es propiedad de loop_select:
    el anillo es su propio operador (edgering_select)."""
    op = bpy.ops.mesh.edgering_select if ring else bpy.ops.mesh.loop_select
    kw["toggle"] = False
    try:
        return op('INVOKE_DEFAULT', **kw)
    except TypeError:                     # versiones donde alguna propiedad no existe
        kw.pop("toggle", None)
        return op('INVOKE_DEFAULT', **kw)


class OGCS_OT_loop_pick(bpy.types.Operator):
    bl_idname = "ogc_select.loop_pick"
    bl_label = "Bucle con doble clic"
    bl_description = "Doble clic: bucle continuo o con el patrón activo (Shift añade, Ctrl quita, Alt anillo)"
    bl_options = {'REGISTER', 'UNDO'}

    mode: bpy.props.EnumProperty(items=[('SET', "Reemplazar", ""), ('ADD', "Añadir", ""), ('SUB', "Quitar", "")])
    ring: bpy.props.BoolProperty(name="Anillo", default=False)

    @classmethod
    def poll(cls, context):
        from .. import prefs as P
        p = P.get()
        return (P.enabled() and (p is None or p.dbl_click) and context.mode == 'EDIT_MESH'
                and context.area is not None and context.area.type == 'VIEW_3D')

    def invoke(self, context, event):
        pat = current_pattern(context)
        mode = elem_mode(context)
        if pat == "1" or (self.ring and mode == 'VERT'):
            try:
                r = _native(self.ring, extend=self.mode == 'ADD', deselect=self.mode == 'SUB')
            except RuntimeError:
                return {'CANCELLED'}
            return {'FINISHED'} if 'FINISHED' in r else {'CANCELLED'}

        objs = cache.edit_objects(context)
        snap = {}
        for o in objs:
            sq = _seq(bmesh.from_edit_mesh(o.data), mode)
            snap[o.name] = [i for i, x in enumerate(sq) if x.select]
        try:
            r = _native(self.ring, extend=False, deselect=False)
        except RuntimeError:
            return {'CANCELLED'}
        if 'FINISHED' not in r:
            return {'CANCELLED'}

        region, rv3d = context.region, context.region_data
        mxy = (event.mouse_region_x, event.mouse_region_y)
        seam, n = False, 0
        for o in objs:
            bm = bmesh.from_edit_mesh(o.data)
            sq = _seq(bm, mode)
            sq.ensure_lookup_table()
            M = o.matrix_world
            now = [x for x in sq if x.select]
            picked, seed = set(), None
            if now:
                seed = _nearest(now, M, region, rv3d, mxy) or now[0]
                nowset = set(now)
                cands = W.candidates(seed, mode)
                if cands:
                    best = max(cands, key=lambda c: len(nowset.intersection(c.items)))
                    sel, sm = W.apply_pattern(best, pat)
                    picked, seam = set(sel), seam or sm
                else:
                    picked = nowset
            prev = {sq[i] for i in snap.get(o.name, []) if i < len(sq)}
            final = picked if self.mode == 'SET' else prev | picked if self.mode == 'ADD' else prev - picked
            n += len(picked)
            write_sel(bm, mode, final, seed if seed in final else None)
            bmesh.update_edit_mesh(o.data, loop_triangles=False, destructive=False)
        if n:
            self.report({'INFO'}, f"{'Anillo' if self.ring else 'Bucle'} · {W.describe_pattern(pat)}"
                        + (SEAM_NOTE if seam else ""))
        return {'FINISHED'}


classes = (OGCS_OT_loop_pick,)
