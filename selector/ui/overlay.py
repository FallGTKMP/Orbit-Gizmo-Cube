# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# Marcas persistentes en el visor: colorea los rasgos del último análisis y los numera.
import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d

from ..detect import cache
from ..detect import analyzer as AZ
from . import marks_draw as D
from ..ops.features import KIND_SHORT

KIND_COLOR = {AZ.FILLET: (0.20, 0.88, 0.75), AZ.CHAMFER: (1.00, 0.62, 0.22), AZ.HOLE: (0.64, 0.52, 1.00),
              AZ.BOSS: (0.55, 0.92, 0.32), AZ.PLANAR: (0.55, 0.70, 0.85), AZ.CURVED: (0.95, 0.55, 0.85)}

SHOW = (AZ.FILLET, AZ.CHAMFER, AZ.HOLE, AZ.BOSS, AZ.CURVED)
_batches = {}   # (id(res), kind) -> batch
_h3d = _h2d = None


def _objs(context):
    if context.mode != 'EDIT_MESH':
        return []
    return cache.edit_objects(context)


def _enabled(context):
    sc = context.scene
    from .. import prefs as P
    return P.enabled() and sc is not None and hasattr(sc, "ogc_select") and sc.ogc_select.overlay


def _draw3d():
    ctx = bpy.context
    try:
        if not _enabled(ctx):
            return
        sp = ctx.scene.ogc_select
        live = set()
        for obj in _objs(ctx):
            res = cache.last(obj)
            if res is None:
                continue
            for kind in SHOW:
                key = (id(res), kind)
                live.add(key)
                if key not in _batches:
                    _batches[key] = D.tris3d(res.tri_pos.get(kind))
                D.draw_batch3d(_batches[key], (*KIND_COLOR[kind], 0.33), xray=sp.xray)
        for k in [k for k in _batches if k not in live]:
            del _batches[k]
    except Exception:
        import traceback
        traceback.print_exc()


def _draw2d():
    ctx = bpy.context
    try:
        if not _enabled(ctx) or not ctx.scene.ogc_select.labels:
            return
        rg, rv3d = ctx.region, ctx.region_data
        if rg is None or rv3d is None:
            return
        u = ctx.preferences.system.ui_scale
        fs = 11 * u
        gpu.state.blend_set('ALPHA')
        num = {k: 0 for k in SHOW}
        for obj in _objs(ctx):
            res = cache.last(obj)
            if res is None:
                continue
            for kind in SHOW:
                for i in res.by_kind[kind]:
                    num[kind] += 1
                    f = res.features[i]
                    p = location_3d_to_region_2d(rg, rv3d, tuple(f.center))
                    if p is None:
                        continue
                    s = f"{KIND_SHORT[kind]}{num[kind]}"
                    tw, th = D.text_size(s, fs)
                    pad = 4 * u
                    col = KIND_COLOR[kind]
                    D.pill(p.x - tw / 2 - pad, p.y - th / 2 - pad, p.x + tw / 2 + pad, p.y + th / 2 + pad,
                           (*col, 0.9))
                    D.text(p.x - tw / 2, p.y - th / 2, s, fs, (0.04, 0.05, 0.06, 1.0))
        gpu.state.blend_set('NONE')
    except Exception:
        import traceback
        traceback.print_exc()


def register():
    global _h3d, _h2d
    _h3d = bpy.types.SpaceView3D.draw_handler_add(_draw3d, (), 'WINDOW', 'POST_VIEW')
    _h2d = bpy.types.SpaceView3D.draw_handler_add(_draw2d, (), 'WINDOW', 'POST_PIXEL')


def unregister():
    global _h3d, _h2d
    if _h3d:
        bpy.types.SpaceView3D.draw_handler_remove(_h3d, 'WINDOW')
    if _h2d:
        bpy.types.SpaceView3D.draw_handler_remove(_h2d, 'WINDOW')
    _h3d = _h2d = None
    _batches.clear()
