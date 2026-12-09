import bpy

from . import prefs as P

_items = []


def _select_button():
    try:
        sm = bpy.context.window_manager.keyconfigs.active.preferences.select_mouse
    except AttributeError:
        sm = 'LEFT'
    return 'RIGHTMOUSE' if sm == 'RIGHT' else 'LEFTMOUSE'


def register():
    """Tecla A (radial) y doble clic (bucles) solo si el selector integrado y 'Use A key' están encendidos."""
    unregister()
    if not P.enabled("key"):
        return
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        return
    for name in ("Mesh", "Object Mode"):
        km = kc.keymaps.new(name=name, space_type='EMPTY')
        kmi = km.keymap_items.new("ogc_select.radial", 'A', 'PRESS')
        _items.append((km, kmi))

    # doble clic: bucle (con el patrón activo)
    km = kc.keymaps.new(name="Mesh", space_type='EMPTY')
    btn = _select_button()
    for shift, ctrl, alt, mode, ring in ((0, 0, 0, 'SET', False), (1, 0, 0, 'ADD', False),
                                         (0, 1, 0, 'SUB', False), (0, 0, 1, 'SET', True),
                                         (1, 0, 1, 'ADD', True), (0, 1, 1, 'SUB', True)):
        kmi = km.keymap_items.new("ogc_select.loop_pick", btn, 'DOUBLE_CLICK',
                                  shift=shift, ctrl=ctrl, alt=alt)
        kmi.properties.mode = mode
        kmi.properties.ring = ring
        _items.append((km, kmi))


def unregister():
    for km, kmi in _items:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    _items.clear()


sync = register
