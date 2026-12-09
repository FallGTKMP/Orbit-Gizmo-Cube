# SPDX-License-Identifier: GPL-3.0-or-later
# FALL GT KMP (Kreative Mechanic Project) - idiomas compartidos por Sketch KMP y Orbit Gizmo Cube.
"""Idioma de la interfaz del add-on (independiente del idioma de Blender).

    tr("Finish sketch")  -> texto en el idioma elegido (si no está en la tabla, sale tal cual)
    UI(layout)           -> envoltorio de un layout de Blender que traduce los textos de label / operator / prop

La tabla está en strings.tsv (una línea por texto: original, en, es, pt, sw, arc). Para corregir o añadir una
traducción basta con editar ese archivo: no hay que tocar código.
El arameo va en letras latinas (transliteración): Blender no sabe unir ni escribir de derecha a izquierda el
alfabeto siríaco. Es una primera versión: conviene que la revise un hablante."""

from __future__ import annotations

import os

LANGS = (("EN", "English", "English"), ("ES", "Español", "Spanish"), ("PT", "Português", "Portuguese"),
         ("SW", "Kiswahili", "Swahili (East Africa)"), ("ARC", "Arāmāyā (beta)", "Aramaic, Latin letters (first version)"))
_COL = {"EN": 0, "ES": 1, "PT": 2, "SW": 3, "ARC": 4}
CURRENT = ["EN"]
_tab = {}


def _load():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strings.tsv")
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip() or line.startswith("#"):
                    continue
                p = line.rstrip("\n").split("\t")
                if len(p) >= 6:
                    _tab[p[0]] = p[1:6]
    except OSError:
        pass


_load()


def set_language(code):
    CURRENT[0] = code if code in _COL else "EN"


def tr(s):
    """Texto traducido al idioma actual (o el mismo si no hay traducción)."""
    if not s or not isinstance(s, str):
        return s
    row = _tab.get(s)
    if row is None:
        return s
    v = row[_COL.get(CURRENT[0], 0)]
    return v or s


def enum_items():
    return [(c, n, d) for c, n, d in LANGS]


# ----------------------------------------------------------------- layouts de Blender traducidos
def _op_label(idname):
    try:
        import bpy
        cat, _, name = idname.partition(".")
        return getattr(getattr(bpy.ops, cat), name).get_rna_type().name
    except Exception:
        return None


class UI:
    """Envuelve un UILayout: label / operator / prop / menu salen traducidos; row, column, box... devuelven otro UI."""
    __slots__ = ("_l",)

    def __init__(self, layout):
        object.__setattr__(self, "_l", layout)

    def __getattr__(self, name):
        return getattr(self._l, name)

    def __setattr__(self, name, value):
        setattr(self._l, name, value)

    def _wrap(self, v):
        return UI(v) if v is not None and hasattr(v, "operator") else v

    def row(self, *a, **k):
        if "heading" in k:
            k["heading"] = tr(k["heading"])
        return self._wrap(self._l.row(*a, **k))

    def column(self, *a, **k):
        if "heading" in k:
            k["heading"] = tr(k["heading"])
        return self._wrap(self._l.column(*a, **k))

    def box(self, *a, **k):
        return self._wrap(self._l.box(*a, **k))

    def split(self, *a, **k):
        return self._wrap(self._l.split(*a, **k))

    def grid_flow(self, *a, **k):
        return self._wrap(self._l.grid_flow(*a, **k))

    def column_flow(self, *a, **k):
        return self._wrap(self._l.column_flow(*a, **k))

    def label(self, *a, **k):
        if "text" in k:
            k["text"] = tr(k["text"])
        elif a:
            a = (tr(a[0]),) + a[1:]
        return self._l.label(*a, **k)

    def operator(self, idname, *a, **k):
        if "text" in k:
            k["text"] = tr(k["text"])
        else:
            lab = _op_label(idname)
            if lab:
                k["text"] = tr(lab)
        return self._l.operator(idname, *a, **k)

    def prop(self, data, prop, *a, **k):
        if "text" in k:
            k["text"] = tr(k["text"])
        else:
            try:
                k["text"] = tr(data.bl_rna.properties[prop].name)
            except Exception:
                pass
        return self._l.prop(data, prop, *a, **k)

    def menu(self, *a, **k):
        if "text" in k:
            k["text"] = tr(k["text"])
        return self._l.menu(*a, **k)


def push_language(mine, other_classes):
    """El mismo idioma en el otro add-on (Sketch KMP <-> Orbit Gizmo Cube) si ambos tienen 'Sync language' encendido."""
    if not getattr(mine, "sync_language", True):
        return
    try:
        import bpy
        for a in bpy.context.preferences.addons.values():
            p = a.preferences
            if p is not None and p != mine and type(p).__name__ in other_classes and getattr(p, "sync_language", True) \
                    and getattr(p, "language", None) not in (None, mine.language):
                p.language = mine.language
    except Exception:
        pass


def redraw_all():
    try:
        import bpy
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    except Exception:
        pass
