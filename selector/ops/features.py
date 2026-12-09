import bpy
from bpy.props import EnumProperty, IntProperty, BoolProperty

from ..detect import cache
from ..detect import analyzer as AZ
from .. import prefs as P

KIND_LABEL = {AZ.FILLET: "Fillets", AZ.CHAMFER: "Chaflanes", AZ.HOLE: "Agujeros",
              AZ.BOSS: "Ejes / Bosses", AZ.PLANAR: "Caras planas", AZ.CURVED: "Superficies curvas"}
KIND_ONE = {AZ.FILLET: "Fillet", AZ.CHAMFER: "Chaflán", AZ.HOLE: "Agujero",
            AZ.BOSS: "Eje", AZ.PLANAR: "Cara plana", AZ.CURVED: "Curva"}
KIND_SHORT = {AZ.FILLET: "F", AZ.CHAMFER: "C", AZ.HOLE: "H", AZ.BOSS: "B", AZ.PLANAR: "P", AZ.CURVED: "S"}
KIND_ITEMS = [(k, KIND_LABEL[k], "") for k in AZ.KINDS]
MODE_ITEMS = [('SET', "Reemplazar", ""), ('ADD', "Añadir", ""), ('SUB', "Quitar", "")]

_step = {}


def fmt_len(context, v):
    us = context.scene.unit_settings
    if us.system == 'NONE':
        return f"{v:.4g}"
    try:
        return bpy.utils.units.to_string(us.system, 'LENGTH', v * us.scale_length, precision=3)
    except Exception:
        return f"{v:.4g}"


def describe(context, f):
    if f.kind in (AZ.HOLE, AZ.BOSS):
        return f"Ø {fmt_len(context, 2 * f.radius)}"
    if f.kind == AZ.CHAMFER:
        return f"ancho {fmt_len(context, f.radius)}"
    if f.kind in (AZ.FILLET, AZ.CURVED):
        return f"r {fmt_len(context, f.radius)}"
    return ""


def results(context, force=False):
    out = []
    for o in cache.edit_objects(context):
        try:
            out.append((o, cache.analyze(o, force)))
        except Exception as ex:  # malla rara: no tumbar la UI
            print("Select KMP: error analizando", o.name, ex)
    return out


def counts(context, res_list=None):
    res_list = res_list if res_list is not None else results(context)
    return {k: sum(r.count(k) for _, r in res_list) for k in AZ.KINDS}


def _passes(context, f, use_filter):
    if not use_filter:
        return True
    sp = context.scene.ogc_select
    if not sp.use_rfilter or f.kind == AZ.PLANAR:
        return True
    r = 2 * f.radius if f.kind in (AZ.HOLE, AZ.BOSS) else f.radius
    return sp.rmin <= r <= sp.rmax


def select_kind(context, kind, mode='SET', res_list=None, use_filter=True):
    import numpy as np
    res_list = res_list if res_list is not None else results(context)
    picks, nfeat = [], 0
    for obj, r in res_list:
        ids = [i for i in r.by_kind[kind] if _passes(context, r.features[i], use_filter)]
        if ids:
            picks.append((obj, np.concatenate([r.features[i].faces for i in ids])))
            nfeat += len(ids)
    if not picks:
        return 0
    cache.apply(context, picks, mode)
    return nfeat


def select_similar(context, mode='SET', res_list=None):
    import numpy as np
    p = P.get()
    tol = p.similar_tol if p else 0.05
    res_list = res_list if res_list is not None else results(context)
    picks, n, any_sel = [], 0, False
    # radios de referencia tomados de TODOS los objetos en edición
    refs = []
    for obj, r in res_list:
        sel = cache.selected_faces(obj)
        if sel:
            any_sel = True
            fids = set(int(i) for i in r.face_feature[np.asarray(sel)] if i >= 0)
            refs += [r.features[i] for i in fids]
    if not any_sel:
        return None
    if not refs:
        return 0
    for obj, r in res_list:
        ids = set()
        for f0 in refs:
            r0 = max(abs(f0.radius), 1e-12)
            for j in r.by_kind[f0.kind]:
                f = r.features[j]
                if f0.kind == AZ.PLANAR:
                    if f.axis is not None and f0.axis is not None and abs(float(f.axis @ f0.axis)) > 0.999:
                        ids.add(j)
                elif abs(f.radius - f0.radius) <= tol * r0:
                    ids.add(j)
        if ids:
            picks.append((obj, np.concatenate([r.features[i].faces for i in sorted(ids)])))
            n += len(ids)
    if picks:
        cache.apply(context, picks, mode)
    return n


def view3d_override(context):
    area = context.area if context.area and context.area.type == 'VIEW_3D' else None
    if area is None:
        for a in context.screen.areas:
            if a.type == 'VIEW_3D':
                area = a
                break
    if area is None:
        return None
    region = next((rg for rg in area.regions if rg.type == 'WINDOW'), None)
    return dict(area=area, region=region)


def frame_selected(context):
    ov = view3d_override(context)
    if not ov:
        return
    try:
        with context.temp_override(**ov):
            bpy.ops.view3d.view_selected(use_all_regions=False)
    except Exception:
        pass


# ----------------------------------------------------------------- operadores

class OGCS_OT_select_kind(bpy.types.Operator):
    bl_idname = "ogc_select.select_kind"
    bl_label = "Seleccionar rasgos"
    bl_description = "Selecciona todos los rasgos de este tipo (Shift: añadir, Ctrl: quitar)"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(items=KIND_ITEMS)
    mode: EnumProperty(items=MODE_ITEMS, default='SET')

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def invoke(self, context, event):
        self.mode = 'ADD' if event.shift else 'SUB' if event.ctrl else 'SET'
        return self.execute(context)

    def execute(self, context):
        n = select_kind(context, self.kind, self.mode)
        if n == 0:
            self.report({'INFO'}, f"No se encontraron {KIND_LABEL[self.kind].lower()}")
        else:
            self.report({'INFO'}, f"{n} {KIND_LABEL[self.kind].lower()}")
        return {'FINISHED'}


class OGCS_OT_select_similar(bpy.types.Operator):
    bl_idname = "ogc_select.select_similar"
    bl_label = "Seleccionar similares"
    bl_description = "Selecciona los rasgos del mismo tipo y radio que los que ya tienes seleccionados"
    bl_options = {'REGISTER', 'UNDO'}

    mode: EnumProperty(items=MODE_ITEMS, default='SET')

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def execute(self, context):
        n = select_similar(context, self.mode)
        if n is None:
            self.report({'WARNING'}, "Selecciona primero una cara de un fillet, agujero, etc.")
        elif n == 0:
            self.report({'WARNING'}, "La selección no toca ningún rasgo detectado")
        else:
            self.report({'INFO'}, f"{n} rasgos similares")
        return {'FINISHED'}


class OGCS_OT_analyze(bpy.types.Operator):
    bl_idname = "ogc_select.analyze"
    bl_label = "Analizar malla"
    bl_description = "Vuelve a detectar fillets, chaflanes, agujeros y ejes"
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def execute(self, context):
        rl = results(context, force=True)
        c = counts(context, rl)
        self.report({'INFO'}, "  ".join(f"{KIND_LABEL[k]}: {c[k]}" for k in AZ.KINDS if k != AZ.PLANAR))
        context.area.tag_redraw() if context.area else None
        return {'FINISHED'}


class OGCS_OT_step(bpy.types.Operator):
    bl_idname = "ogc_select.step"
    bl_label = "Recorrer rasgos"
    bl_description = "Selecciona y encuadra el rasgo siguiente / anterior de este tipo"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(items=KIND_ITEMS)
    direction: IntProperty(default=1)

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def execute(self, context):
        flat = []
        for obj, r in results(context):
            for i in r.by_kind[self.kind]:
                if _passes(context, r.features[i], True):
                    flat.append((obj, r.features[i]))
        if not flat:
            self.report({'INFO'}, f"No hay {KIND_LABEL[self.kind].lower()}")
            return {'CANCELLED'}
        idx = (_step.get(self.kind, -1 if self.direction > 0 else 0) + self.direction) % len(flat)
        _step[self.kind] = idx
        obj, f = flat[idx]
        cache.apply(context, [(obj, f.faces)], 'SET')
        p = P.get()
        if p is None or p.frame_on_step:
            frame_selected(context)
        extra = describe(context, f)
        self.report({'INFO'}, f"{KIND_ONE[self.kind]} {idx + 1}/{len(flat)}" + (f" · {extra}" if extra else ""))
        return {'FINISHED'}


classes = (OGCS_OT_select_kind, OGCS_OT_select_similar, OGCS_OT_analyze, OGCS_OT_step)
