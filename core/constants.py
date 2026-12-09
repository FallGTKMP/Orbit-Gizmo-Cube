# SPDX-License-Identifier: GPL-3.0-or-later
# Orbit Gizmo Cube - Copyright (C) 2026 FALL GT KMP
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Nombres, identificadores y valores compartidos por los distintos archivos del complemento. Mantenerlos aquí evita repetir cadenas y números en varias partes del código."""

# Aquí se guardan las propiedades: la apariencia del cubo pertenece a la sesión de Blender
# (WindowManager), mientras que las unidades y la cuadrícula se guardan dentro del archivo .blend (Scene).
# Nombre del paquete raíz del addon (sirve igual instalado como extensión o como carpeta suelta).
ADDON_ID = __name__.rsplit(".", 2)[0]

PROP = "viewcube_nav"
UNITS_PROP = "viewcube_units"

# Orden de los botones de la barra situada debajo del cubo, de arriba hacia abajo.
# El último botón siempre permite cambiar entre perspectiva y ortográfica.
BUTTONS = ("HOME", "ZOOM", "PAN", "CAMERA", "PROJECTION", "UNITS")

# Estos botones se activan con un clic; ZOOM y PAN funcionan mientras se arrastra el ratón.
CLICK_BUTTONS = ("HOME", "CAMERA", "PROJECTION", "UNITS")
DRAG_BUTTONS = ("ZOOM", "PAN")

# Distancia mínima, en píxeles, que debe recorrer el cursor para considerar que se está arrastrando.
DRAG_START_PX = 6

# Dirección isométrica inicial (x, y, z) desde la que se observa la escena al usar la vista de inicio.
HOME_DIRECTION = (1.0, -1.0, 1.0)

TOOLTIPS = {
    "HOME": "Home view (isometric, frames the selection)",
    "ZOOM": "Zoom: drag up / down",
    "PAN": "Pan: drag",
    "CAMERA": "Camera view",
    "UNITS": "Units: click to change",
}

# Lista del cuadrito de unidades (de arriba hacia abajo). NONE = sin sistema de unidades.
UNIT_CHOICES = ("MILLIMETERS", "CENTIMETERS", "METERS", "KILOMETERS", "INCHES", "FEET", "MILES", "NONE")
