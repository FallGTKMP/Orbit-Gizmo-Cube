import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty

from .loops.core import PATTERN_ITEMS


def _redraw(self, context):
    for w in context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


class OGCS_SceneProps(bpy.types.PropertyGroup):
    overlay: BoolProperty(name="Marks in the viewport", default=False, update=_redraw,
                          description="Color the detected features in the viewport (last analysis)")
    labels: BoolProperty(name="Labels", default=True, update=_redraw,
                         description="Show F1, C2, H3… on each feature")
    xray: BoolProperty(name="See through", default=True, update=_redraw,
                       description="Marks are visible even behind other faces")
    use_rfilter: BoolProperty(name="Filter by radius", default=False)
    rmin: FloatProperty(name="Min.", default=0.0, min=0.0, unit='LENGTH')
    rmax: FloatProperty(name="Max.", default=1.0, min=0.0, unit='LENGTH')
    show_settings: BoolProperty(name="Detector settings", default=False)
    pattern: EnumProperty(name="Pattern", items=PATTERN_ITEMS, default='1',
                          description="Pattern for loops: double click and the Loops pie menu")
    pattern_custom: StringProperty(name="Own pattern", default="1101",
                                   description="1 = select, 0 = skip. E.g.: 1101, 10010")


classes = (OGCS_SceneProps,)


def register():
    bpy.types.Scene.ogc_select = PointerProperty(type=OGCS_SceneProps)


def unregister():
    del bpy.types.Scene.ogc_select
