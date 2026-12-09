import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty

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
    """Ajustes del selector, guardados dentro de las preferencias del Orbit Gizmo Cube."""

    # --- menú radial
    tap_time: FloatProperty(name="Tiempo de toque (s)", default=0.20, min=0.05, max=1.0,
                            description="Si sueltas A antes de este tiempo sin elegir nada, actúa como A normal")
    tap_action: EnumProperty(name="Toque rápido de A", default='TOGGLE', items=[
        ('TOGGLE', "Alternar todo", "Selecciona todo o nada"),
        ('SELECT', "Seleccionar todo", "Como Blender por defecto"),
        ('NONE', "Nada", "El toque solo abre el radial")])
    radius: IntProperty(name="Radio del menú (px)", default=110, min=70, max=260)
    bubble: IntProperty(name="Tamaño de icono (px)", default=25, min=16, max=48)
    animate: BoolProperty(name="Animaciones", default=True)
    preview: BoolProperty(name="Previsualizar al pasar el cursor", default=True,
                          description="Ilumina en el visor los rasgos de la opción bajo el cursor")
    auto_face_mode: BoolProperty(name="Pasar a modo cara", default=True,
                                 description="Al seleccionar rasgos cambia a selección por caras")
    frame_on_step: BoolProperty(name="Encuadrar al recorrer", default=True)
    grow_face_step: BoolProperty(name="Crecer por caras", default=True,
                                 description="Al crecer/reducir, avanzar por caras (más uniforme) en vez de por vértices")
    dbl_click: BoolProperty(name="Doble clic = bucle", default=True,
                            description="Doble clic selecciona el bucle (Shift añade, Ctrl quita, Alt anillo)")

    # --- detector
    flat_angle: FloatProperty(name="Ángulo plano (°)", default=1.0, min=0.01, max=10.0,
                              description="Por debajo de este ángulo dos caras se consideran la misma superficie plana")
    sharp_angle: FloatProperty(name="Ángulo vivo (°)", default=50.0, min=5.0, max=89.0,
                               description="Aristas por encima de este ángulo cortan una superficie curva")
    strip_factor: FloatProperty(name="Ancho de franja", default=0.06, min=0.005, max=0.5,
                                description="Ancho máximo de una franja de fillet/chaflán, relativo a la diagonal del objeto")
    fillet_max: FloatProperty(name="Radio máx. de fillet", default=0.12, min=0.005, max=1.0,
                              description="Radio máximo para llamar fillet a una superficie curva (relativo a la diagonal)")
    cham_min: FloatProperty(name="Chaflán ángulo mín. (°)", default=10.0, min=1.0, max=60.0)
    cham_max: FloatProperty(name="Chaflán ángulo máx. (°)", default=80.0, min=20.0, max=89.0)
    similar_tol: FloatProperty(name="Tolerancia de similares", default=0.05, min=0.0, max=1.0,
                               subtype='FACTOR', description="Diferencia de radio permitida (5% = 0.05)")

    def draw_into(self, lay):
        """Dibuja estos ajustes dentro de las preferencias del Orbit Gizmo Cube."""
        col = lay.column(heading="Menú radial (A)")
        col.prop(self, "tap_action")
        col.prop(self, "tap_time")
        row = col.row(align=True)
        row.prop(self, "radius")
        row.prop(self, "bubble")
        col.prop(self, "animate")
        col.prop(self, "preview")
        col.prop(self, "auto_face_mode")
        col.prop(self, "frame_on_step")
        col.prop(self, "dbl_click")
        col.prop(self, "grow_face_step")
        lay.separator()
        draw_detector(lay, self)


def draw_detector(lay, p):
    col = lay.column(align=True)
    col.label(text="Detector de rasgos")
    col.prop(p, "flat_angle")
    col.prop(p, "sharp_angle")
    col.prop(p, "strip_factor")
    col.prop(p, "fillet_max")
    row = col.row(align=True)
    row.prop(p, "cham_min", text="Chaflán mín.")
    row.prop(p, "cham_max", text="máx.")
    col.prop(p, "similar_tol")


classes = (OGCS_Settings,)
