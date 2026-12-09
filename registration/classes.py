# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Lista de todas las clases de Blender del addon, en el orden en que se registran."""

from __future__ import annotations

from ..properties import preferences, settings
from ..tools import unit_commands, view_commands
from ..ui import gizmo, panels
from ..selector import prefs as selector_prefs

# Los ajustes del selector integrado van antes que las preferencias (que los contienen).
CLASSES = ((selector_prefs.OGCS_Settings, preferences.OGC_Preferences, settings.OGC_Settings, settings.OGC_UnitSettings)
           + view_commands.classes + unit_commands.classes + gizmo.classes + panels.classes)
