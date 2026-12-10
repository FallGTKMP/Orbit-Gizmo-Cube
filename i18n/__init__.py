# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Traducciones con el sistema propio de Blender (bpy.app.translations).

Todo el texto del add-on está en inglés. Si el usuario activa la traducción de la interfaz en
Edit > Preferences > Interface > Translation, Blender muestra estos textos en su idioma.

La tabla está en strings.tsv (una línea por texto: original, en, es, pt, sw, arc). Para corregir o añadir una
traducción basta con editar ese archivo. La clave es el texto inglés (columna "en"). La columna "arc" se conserva
en el archivo pero no se usa: Blender no ofrece arameo como idioma de interfaz."""

from __future__ import annotations

import os

import bpy

# columna del archivo -> códigos de idioma de Blender que la usan
LOCALES = {2: ("es",), 3: ("pt", "pt_BR"), 4: ("sw",)}
CONTEXTS = ("*", "Operator")          # contexto por defecto y el de las etiquetas de operadores
FACE_CTX = "OrbitGizmoCube face"      # contexto propio de los nombres dibujados sobre el cubo

# Nombres de las caras del cubo (se dibujan con letras vectoriales propias sobre cada cara).
FACE_WORDS = {
    "es": {"FRONT": "FRENTE", "BACK": "ATRÁS", "RIGHT": "DERECHA", "LEFT": "IZQUIERDA", "TOP": "ARRIBA", "BOTTOM": "ABAJO"},
    "pt": {"FRONT": "FRENTE", "BACK": "TRÁS", "RIGHT": "DIREITA", "LEFT": "ESQUERDA", "TOP": "TOPO", "BOTTOM": "BASE"},
    "sw": {"FRONT": "MBELE", "BACK": "NYUMA", "RIGHT": "KULIA", "LEFT": "KUSHOTO", "TOP": "JUU", "BOTTOM": "CHINI"},
}
FACE_WORDS["pt_BR"] = FACE_WORDS["pt"]


def build():
    """Diccionario en el formato de bpy.app.translations.register: {idioma: {(contexto, inglés): traducción}}."""
    out = {code: {} for codes in LOCALES.values() for code in codes}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strings.tsv")
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip() or line.startswith("#"):
                    continue
                cols = line.rstrip("\n").split("\t")
                if len(cols) < 5 or not cols[1]:
                    continue
                en = cols[1]
                for col, codes in LOCALES.items():
                    tr = cols[col] if col < len(cols) else ""
                    if not tr or tr == en:
                        continue
                    for code in codes:
                        for ctx in CONTEXTS:
                            out[code][(ctx, en)] = tr
    except OSError:
        pass
    for code, words in FACE_WORDS.items():
        for en, tr in words.items():
            out.setdefault(code, {})[(FACE_CTX, en)] = tr
    return out


def tr(s, ctx=None):
    """Texto en el idioma de la interfaz de Blender (si el usuario activó la traducción)."""
    if not s or not isinstance(s, str):
        return s
    return bpy.app.translations.pgettext_iface(s, ctx) if ctx else bpy.app.translations.pgettext_iface(s)


def face_word(label):
    """Nombre de una cara del cubo (FRONT, TOP...) en el idioma de la interfaz."""
    return bpy.app.translations.pgettext_iface(label, FACE_CTX)


_KEY = __package__.rsplit(".", 1)[0] if __package__ else "orbit_gizmo_cube"


def register():
    try:
        bpy.app.translations.unregister(_KEY)
    except Exception:
        pass
    bpy.app.translations.register(_KEY, build())


def unregister():
    try:
        bpy.app.translations.unregister(_KEY)
    except Exception:
        pass
