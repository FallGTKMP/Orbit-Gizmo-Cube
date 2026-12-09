from ...i18n import UI
import bpy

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
        lay = UI(self.layout)
        sp = context.scene.ogc_select
        if context.mode != 'EDIT_MESH':
            col = lay.column()
            col.label(text="Mantén A en el visor: menú radial", icon='INFO')
            col.label(text="Entra a Edit Mode para detectar fillets,")
            col.label(text="chaflanes, agujeros y ejes.")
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
            box.label(text="Pulsa Analizar o abre el radial (A)", icon='QUESTION')
        for kind in ORDER:
            n = sum(r.count(kind) for r in res)
            row = box.row(align=True)
            row.enabled = n > 0 or not res
            op = row.operator("ogc_select.select_kind", text=f"{FT.KIND_LABEL[kind]}  ({n})" if res else
                              FT.KIND_LABEL[kind], icon=ICON[kind])
            op.kind = kind
            op.mode = 'SET'
            op = row.operator("ogc_select.step", text="", icon='TRIA_LEFT')
            op.kind, op.direction = kind, -1
            op = row.operator("ogc_select.step", text="", icon='TRIA_RIGHT')
            op.kind, op.direction = kind, 1

        lay.operator("ogc_select.select_similar", icon='SELECT_EXTEND')

        box = lay.box()
        box.label(text="Bucles y patrones", icon='EDGESEL')
        box.prop(sp, "pattern", text="Patrón")
        if sp.pattern == 'CUSTOM':
            box.prop(sp, "pattern_custom", text="1 = sí, 0 = no")
        p = P.get()
        if p:
            box.prop(p, "dbl_click")
        col = box.column(align=True)
        col.scale_y = 0.8
        col.label(text="Doble clic: Shift añade · Ctrl quita · Alt anillo")
        col.label(text="A + centro (o L): elegir dirección")

        col = lay.column(align=True)
        col.prop(sp, "use_rfilter")
        sub = col.row(align=True)
        sub.active = sp.use_rfilter
        sub.prop(sp, "rmin")
        sub.prop(sp, "rmax")
        if sp.use_rfilter:
            col.label(text="Agujeros/ejes por diámetro, resto por radio", icon='INFO')

        lay.prop(sp, "show_settings", icon='TRIA_DOWN' if sp.show_settings else 'TRIA_RIGHT', emboss=False)
        if sp.show_settings:
            p = P.get()
            if p:
                P.draw_detector(lay.box(), p)


classes = (OGCS_PT_main,)
