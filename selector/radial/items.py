# Opciones del radial. Orden = sentido horario empezando arriba.
import math

import bpy

from ..detect import analyzer as AZ
from ..ops import features as FT
from ..loops import core as LC

ACCENT = {
    "all": (0.40, 0.66, 1.00), "invert": (0.80, 0.82, 0.90),
    "fillet": (0.20, 0.88, 0.75), "chamfer": (1.00, 0.62, 0.22),
    "hole": (0.64, 0.52, 1.00), "boss": (0.55, 0.92, 0.32),
    "similar": (1.00, 0.45, 0.66), "linked": (0.98, 0.84, 0.30),
    "planar": (0.55, 0.70, 0.85),
    "type": (0.40, 0.80, 1.00), "descendants": (0.55, 0.92, 0.32), "ancestors": (1.00, 0.62, 0.22),
    "collection": (0.98, 0.84, 0.30), "data": (0.64, 0.52, 1.00), "material": (1.00, 0.45, 0.66),
}
KIND_COLOR = {AZ.FILLET: ACCENT["fillet"], AZ.CHAMFER: ACCENT["chamfer"], AZ.HOLE: ACCENT["hole"],
              AZ.BOSS: ACCENT["boss"], AZ.PLANAR: ACCENT["planar"], AZ.CURVED: (0.95, 0.55, 0.85)}


class Item:
    __slots__ = ("key", "label", "icon", "kind", "run", "count", "hint", "ang", "col", "data", "spin")

    def __init__(self, key, label, icon, run, kind=None, hint=""):
        self.key, self.label, self.icon, self.run, self.kind, self.hint = key, label, icon, run, kind, hint
        self.count = None
        self.ang = None      # ángulo propio (rad, 0 = arriba, horario); None = reparto uniforme
        self.col = None
        self.data = None
        self.spin = False    # girar el icono hacia su ángulo

    @property
    def color(self):
        return self.col or ACCENT.get(self.icon, (0.6, 0.7, 1.0))


def _op(fn, **kw):
    try:
        fn(**kw)
        return None
    except RuntimeError as ex:
        msg = str(ex).split("\n")[0]
        return msg.replace("Error: ", "")


# ----------------------------------------------------------------- malla

def _mesh_all(ctx, mode, st):
    act = 'DESELECT' if mode == 'SUB' else 'SELECT' if mode == 'ADD' else 'TOGGLE'
    return _op(bpy.ops.mesh.select_all, action=act)


def _mesh_invert(ctx, mode, st):
    return _op(bpy.ops.mesh.select_all, action='INVERT')


def _mesh_kind(kind):
    def run(ctx, mode, st):
        n = FT.select_kind(ctx, kind, mode, st.get("res"))
        return f"No se encontraron {FT.KIND_LABEL[kind].lower()}" if n == 0 else f"{n} {FT.KIND_LABEL[kind].lower()}"
    return run


def _mesh_similar(ctx, mode, st):
    n = FT.select_similar(ctx, mode, st.get("res"))
    if n is None:
        return "Selecciona primero una cara de un rasgo"
    return "La selección no toca ningún rasgo" if n == 0 else f"{n} rasgos similares"


def _mesh_linked(ctx, mode, st):
    return _op(bpy.ops.mesh.select_linked, delimit=set())


def mesh_items():
    return [
        Item("ALL", "Todo / Nada", "all", _mesh_all, hint="Alterna toda la malla"),
        Item("FILLET", "Fillets", "fillet", _mesh_kind(AZ.FILLET), AZ.FILLET),
        Item("CHAMFER", "Chaflanes", "chamfer", _mesh_kind(AZ.CHAMFER), AZ.CHAMFER),
        Item("HOLE", "Agujeros", "hole", _mesh_kind(AZ.HOLE), AZ.HOLE),
        Item("INVERT", "Invertir", "invert", _mesh_invert, hint="Invierte la selección"),
        Item("BOSS", "Ejes / Bosses", "boss", _mesh_kind(AZ.BOSS), AZ.BOSS),
        Item("SIMILAR", "Similares", "similar", _mesh_similar,
             hint="Mismo tipo y radio que lo seleccionado"),
        Item("LINKED", "Enlazado", "linked", _mesh_linked, hint="Toda la isla conectada"),
    ]


# ----------------------------------------------------------------- objeto

def _obj_all(ctx, mode, st):
    act = 'DESELECT' if mode == 'SUB' else 'SELECT' if mode == 'ADD' else 'TOGGLE'
    return _op(bpy.ops.object.select_all, action=act)


def _obj_invert(ctx, mode, st):
    return _op(bpy.ops.object.select_all, action='INVERT')


def _grouped(kind, always_extend=False):
    def run(ctx, mode, st):
        if ctx.view_layer.objects.active is None:
            return "Necesitas un objeto activo"
        return _op(bpy.ops.object.select_grouped, type=kind, extend=always_extend or mode == 'ADD')
    return run


def _linked(kind):
    def run(ctx, mode, st):
        if ctx.view_layer.objects.active is None:
            return "Necesitas un objeto activo"
        return _op(bpy.ops.object.select_linked, type=kind, extend=mode == 'ADD')
    return run


def _family(up):
    """Ascendientes (up) o descendientes del activo, en toda la cadena. Respeta SET / ADD / SUB."""
    def run(ctx, mode, st):
        act = ctx.view_layer.objects.active
        if act is None:
            return "Necesitas un objeto activo"
        if up:
            fam, p = [], act.parent
            while p is not None:
                fam.append(p)
                p = p.parent
        else:
            fam = list(act.children_recursive)
        vl = ctx.view_layer
        fam = [o for o in fam if o.name in vl.objects and o.visible_get(view_layer=vl)]
        if not fam:
            return "No tiene ascendientes" if up else "No tiene descendientes"
        if mode == 'SET':
            for o in ctx.selected_objects:
                o.select_set(False)
            act.select_set(True)
        on = mode != 'SUB'
        for o in fam:
            try:
                o.select_set(on)
            except RuntimeError:
                pass
        return f"{len(fam)} ascendientes" if up else f"{len(fam)} descendientes"
    return run


def object_items():
    return [
        Item("ALL", "Todo / Nada", "all", _obj_all, hint="Alterna todos los objetos"),
        Item("TYPE", "Mismo tipo", "type", _grouped('TYPE'), hint="Mallas, curvas, luces…"),
        Item("DESCENDANTS", "Descendientes", "descendants", _family(False),
             hint="Hijos, nietos… de todo el linaje del activo"),
        Item("ANCESTORS", "Ascendientes", "ancestors", _family(True),
             hint="Padre, abuelo… hasta la raíz del activo"),
        Item("INVERT", "Invertir", "invert", _obj_invert, hint="Invierte la selección"),
        Item("COLLECTION", "Colección", "collection", _grouped('COLLECTION'),
             hint="Objetos de la misma colección"),
        Item("DATA", "Mismos datos", "data", _linked('OBDATA'), hint="Instancias de la misma malla"),
        Item("MATERIAL", "Material", "material", _linked('MATERIAL'), hint="Mismo material"),
    ]


# ----------------------------------------------------------------- bucles (segundo anillo)

MODE_ICON = {'VERT': "m_vert", 'EDGE': "m_edge", 'FACE': "m_face"}
KIND_ICON = {'VLOOP': "vloop", 'ELOOP': "eloop", 'ERING': "ering", 'FLOOP': "floop"}
LOOP_COLS = [(0.25, 0.85, 1.00), (1.00, 0.60, 0.20), (0.95, 0.40, 0.75),
             (0.55, 0.92, 0.32), (0.98, 0.84, 0.30), (0.64, 0.52, 1.00)]


def _loop_run(ses, choice):
    def run(ctx, mode, st):
        return ses.apply(choice, LC.current_pattern(ctx), mode)
    return run


def _path_run(ctx, mode, st):
    return LC.path_select(LC.current_pattern(ctx))


def _spread(items, gap=math.radians(52)):
    n = len(items)
    free = [it for it in items if it.ang is None]
    for k, it in enumerate(free):
        it.ang = (math.pi + (k + 1) * math.tau / (len(free) + 1)) % math.tau
    if n < 2:
        return
    gap = min(gap, math.tau / n * 0.95)
    for _ in range(80):
        moved = False
        order = sorted(range(n), key=lambda k: items[k].ang)
        for a, b in zip(order, order[1:] + order[:1]):
            d = (items[b].ang - items[a].ang) % math.tau
            if d < gap:
                push = (gap - d) / 2 + 1e-4
                items[a].ang = (items[a].ang - push) % math.tau
                items[b].ang = (items[b].ang + push) % math.tau
                moved = True
        if not moved:
            break


def loop_items(ses, region, rv3d):
    out = []
    nv = 0
    for i, c in enumerate(ses.cands):
        if c.kind == 'ELOOP':
            lab, hint = "Bucle", "Bucle a lo largo de la arista"
        elif c.kind == 'ERING':
            lab, hint = "Anillo", "Aristas paralelas a la elegida"
        else:
            nv += 1
            lab, hint = f"Dirección {nv}", "El bucle que va en esta dirección"
        it = Item(f"L{i}", lab, KIND_ICON[c.kind], _loop_run(ses, i), hint=hint)
        it.col, it.data, it.spin = LOOP_COLS[i % len(LOOP_COLS)], i, True
        it.ang = ses.screen_angle(i, region, rv3d)
        out.append(it)
    if len(ses.cands) >= 2:
        lab = {'VERT': "Todas", 'EDGE': "Bucle + anillo", 'FACE': "Ambas"}[ses.mode]
        it = Item("ALL", lab, "alldir", _loop_run(ses, 'ALL'), hint="Todas las direcciones a la vez")
        it.col, it.data, it.ang = (0.90, 0.92, 0.98), 'ALL', math.pi
        out.append(it)
    it = Item("GROW", "Crecer / Reducir", "grow", None, hint="Rueda: expande o encoge la selección")
    it.col = (0.55, 0.92, 0.32)
    it.ang = math.pi * 1.28 if ses.cands else None
    out.append(it)
    if ses.total_sel >= 2:
        it = Item("PATH", "Ruta", "path", _path_run, hint="Ruta más corta entre los dos últimos elegidos")
        it.col = (0.98, 0.84, 0.30)
        it.ang = math.pi * 0.72 if len(ses.cands) >= 2 else math.pi
        out.append(it)
    _spread(out)
    return out
