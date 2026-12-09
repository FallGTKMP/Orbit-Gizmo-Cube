import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty

from .loops.core import PATTERN_ITEMS


def _redraw(self, context):
    for w in context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


class OGCS_SceneProps(bpy.types.PropertyGroup):
    overlay: BoolProperty(name="Marcas en el visor", default=False, update=_redraw,
                          description="Colorea en el visor los rasgos detectados (último análisis)")
    labels: BoolProperty(name="Etiquetas", default=True, update=_redraw,
                         description="Muestra F1, C2, H3… sobre cada rasgo")
    xray: BoolProperty(name="Ver a través", default=True, update=_redraw,
                       description="Las marcas se ven aunque estén detrás de otras caras")
    use_rfilter: BoolProperty(name="Filtrar por radio", default=False)
    rmin: FloatProperty(name="Mín.", default=0.0, min=0.0, unit='LENGTH')
    rmax: FloatProperty(name="Máx.", default=1.0, min=0.0, unit='LENGTH')
    show_settings: BoolProperty(name="Ajustes del detector", default=False)
    pattern: EnumProperty(name="Patrón", items=PATTERN_ITEMS, default='1',
                          description="Patrón para bucles: doble clic y botón central del radial")
    pattern_custom: StringProperty(name="Patrón propio", default="1101",
                                   description="1 = seleccionar, 0 = saltar. Ej.: 1101, 10010")


classes = (OGCS_SceneProps,)


def register():
    bpy.types.Scene.ogc_select = PointerProperty(type=OGCS_SceneProps)


def unregister():
    del bpy.types.Scene.ogc_select
