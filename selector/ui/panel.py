# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
import bpy
from bpy.app.translations import pgettext_iface as iface_

from ..detect import cache
from ..detect import analyzer as AZ
from ..ops import features as FT
from .. import prefs as P

ICON = {AZ.FILLET: 'MOD_BEVEL', AZ.CHAMFER: 'MOD_SOLIDIFY', AZ.HOLE: 'MESH_CIRCLE',
        AZ.BOSS: 'MESH_CYLINDER', AZ.CURVED: 'SPHERECURVE', AZ.PLANAR: 'MESH_PLANE'}
ORDER = (AZ.FILLET, AZ.CHAMFER, AZ.HOLE, AZ.BOSS, AZ.CURVED, AZ.PLANAR)


class OGCS_PT_main(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Select KMP"
    bl_label = "Select KMP"

    @classmethod
    def poll(cls, context):
        return P.enabled("panel")

    def draw(self, context):
        lay = self.layout
        sp = context.scene.ogc_select
        if context.mode != 'EDIT_MESH':
            col = lay.column()
            col.label(text="Hold A in the viewport: pie menu", icon='INFO')
            col.label(text="Enter Edit Mode to detect fillets,")
            col.label(text="chamfers, holes and shafts.")
            return

        row = lay.row(align=True)
        row.scale_y = 1.3
        row.operator("ogc_select.analyze", icon='VIEWZOOM')
        row = lay.row(align=True)
        row.prop(sp, "overlay", toggle=True, icon='HIDE_OFF' if sp.overlay else 'HIDE_ON')
        sub = row.row(align=True)
        sub.active = sp.overlay
        sub.prop(sp, "labels", toggle=True, text="", icon='SMALL_CAPS')
        sub.prop(sp, "xray", toggle=True, text="", icon='XRAY')

        res = [r for r in (cache.last(o) for o in cache.edit_objects(context)) if r is not None]
        box = lay.box()
        if not res:
            box.label(text="Press Analyze or open the pie menu (A)", icon='QUESTION')
        for kind in ORDER:
            n = sum(r.count(kind) for r in res)
            row = box.row(align=True)
            row.enabled = n > 0 or not res
            op = row.operator("ogc_select.select_kind", text="%s  (%d)" % (iface_(FT.KIND_LABEL[kind]), n) if res else
                              iface_(FT.KIND_LABEL[kind]), icon=ICON[kind], translate=False)
            op.kind = kind
            op.mode = 'SET'
            op = row.operator("ogc_select.step", text="", icon='TRIA_LEFT')
            op.kind, op.direction = kind, -1
            op = row.operator("ogc_select.step", text="", icon='TRIA_RIGHT')
            op.kind, op.direction = kind, 1

        lay.operator("ogc_select.select_similar", icon='SELECT_EXTEND')

        box = lay.box()
        box.label(text="Loops and patterns", icon='EDGESEL')
        box.prop(sp, "pattern", text="Pattern")
        if sp.pattern == 'CUSTOM':
            box.prop(sp, "pattern_custom", text="1 = yes, 0 = no")
        p = P.get()
        if p:
            box.prop(p, "dbl_click")
        col = box.column(align=True)
        col.scale_y = 0.8
        col.label(text="Double click: Shift adds · Ctrl removes · Alt ring")
        col.label(text="A pie > Loops…: choose direction")

        col = lay.column(align=True)
        col.prop(sp, "use_rfilter")
        sub = col.row(align=True)
        sub.active = sp.use_rfilter
        sub.prop(sp, "rmin")
        sub.prop(sp, "rmax")
        if sp.use_rfilter:
            col.label(text="Holes/shafts by diameter, the rest by radius", icon='INFO')

        lay.prop(sp, "show_settings", icon='TRIA_DOWN' if sp.show_settings else 'TRIA_RIGHT', emboss=False)
        if sp.show_settings:
            p = P.get()
            if p:
                P.draw_detector(lay.box(), p)


classes = (OGCS_PT_main,)
