import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty

from ..core.constants import ADDON_ID     # el selector vive dentro del Orbit Gizmo Cube


def owner():
    """Preferencias del Orbit Gizmo Cube (donde están los interruptores del selector)."""
    try:
        return bpy.context.preferences.addons[ADDON_ID].preferences
    except (KeyError, AttributeError):
        return None


def get():
    """Ajustes del selector (radial, bucles y detector)."""
    o = owner()
    return getattr(o, "selector", None) if o else None


def standalone_active():
    """True si también está activo el addon Select KMP por separado (entonces se usa ese)."""
    try:
        for name in bpy.context.preferences.addons.keys():
            if name == "select_kmp" or name.endswith(".select_kmp"):
                return True
    except Exception:
        pass
    return False


def enabled(what="all"):
    """¿Está encendido el selector integrado? what: all / key / panel."""
    o = owner()
    if o is None or not getattr(o, "sel_enabled", True) or standalone_active():
        return False
    if what == "key":
        return getattr(o, "sel_key_a", True)
    if what == "panel":
        return getattr(o, "sel_panel", True)
    return True


class OGCS_Settings(bpy.types.PropertyGroup):
    """Select KMP settings (pie menu, loops and feature detector)"""
    # Ajustes del selector, guardados dentro de las preferencias del Orbit Gizmo Cube.

    # --- pie menu (tecla A)
    tap_time: FloatProperty(name="Tap time (s)", default=0.20, min=0.05, max=1.0,
                            description="Releasing A before this time acts like a normal A press")
    tap_action: EnumProperty(name="Quick tap of A", default='TOGGLE', items=[
        ('TOGGLE', "Toggle all", "Selects all or nothing"),
        ('SELECT', "Select all", "Like Blender by default"),
        ('NONE', "None", "Tap only opens the pie menu")])
    auto_face_mode: BoolProperty(name="Switch to face mode", default=True,
                                 description="Switch to face select mode when selecting features")
    frame_on_step: BoolProperty(name="Frame while stepping", default=True)
    grow_face_step: BoolProperty(name="Grow by faces", default=True,
                                 description="When growing / shrinking, step by faces (more even) instead of by vertices")
    dbl_click: BoolProperty(name="Double click = loop", default=True,
                            description="Double click selects the loop (Shift adds, Ctrl removes, Alt ring)")

    # --- detector
    flat_angle: FloatProperty(name="Flat angle (°)", default=1.0, min=0.01, max=10.0,
                              description="Below this angle two faces count as the same flat surface")
    sharp_angle: FloatProperty(name="Sharp angle (°)", default=50.0, min=5.0, max=89.0,
                               description="Edges above this angle split a curved surface")
    strip_factor: FloatProperty(name="Strip width", default=0.06, min=0.005, max=0.5,
                                description="Maximum width of a fillet / chamfer strip, relative to the object diagonal")
    fillet_max: FloatProperty(name="Max. fillet radius", default=0.12, min=0.005, max=1.0,
                              description="Maximum radius for a curved surface to count as a fillet (relative to the diagonal)")
    cham_min: FloatProperty(name="Chamfer min. angle (°)", default=10.0, min=1.0, max=60.0)
    cham_max: FloatProperty(name="Chamfer max. angle (°)", default=80.0, min=20.0, max=89.0)
    similar_tol: FloatProperty(name="Similar tolerance", default=0.05, min=0.0, max=1.0,
                               subtype='FACTOR', description="Allowed radius difference (5% = 0.05)")

    def draw_into(self, lay):
        """Dibuja estos ajustes dentro de las preferencias del Orbit Gizmo Cube."""
        col = lay.column(heading="Pie menu (A)")
        col.prop(self, "tap_action")
        col.prop(self, "tap_time")
        col.prop(self, "auto_face_mode")
        col.prop(self, "frame_on_step")
        col.prop(self, "dbl_click")
        col.prop(self, "grow_face_step")
        lay.separator()
        draw_detector(lay, self)


def draw_detector(lay, p):
    col = lay.column(align=True)
    col.label(text="Feature detector")
    col.prop(p, "flat_angle")
    col.prop(p, "sharp_angle")
    col.prop(p, "strip_factor")
    col.prop(p, "fillet_max")
    row = col.row(align=True)
    row.prop(p, "cham_min", text="Chamfer min.")
    row.prop(p, "cham_max", text="max.")
    col.prop(p, "similar_tol")


classes = (OGCS_Settings,)
