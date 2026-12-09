# Primitivas de dibujo 2D/3D con el módulo gpu (Blender 4.2+ / 5.x).
import math

import blf
import gpu
from gpu_extras.batch import batch_for_shader

from . import icons

from ...i18n import tr as _tr   # idioma del add-on

_sh = {}


def _shader(name):
    s = _sh.get(name)
    if s is None:
        s = _sh[name] = gpu.shader.from_builtin(name)
    return s


def _v3(pts):
    return [(x, y, 0.0) for x, y in pts]


def tris(tri_list, col):
    if not tri_list:
        return
    sh = _shader('UNIFORM_COLOR')
    pos = [(p[0], p[1], 0.0) for tr in tri_list for p in tr]
    b = batch_for_shader(sh, 'TRIS', {"pos": pos})
    sh.bind()
    sh.uniform_float("color", col)
    b.draw(sh)


def polyline(pts, col, width=2.0):
    if len(pts) < 2:
        return
    sh = _shader('POLYLINE_UNIFORM_COLOR')
    vp = gpu.state.viewport_get()
    b = batch_for_shader(sh, 'LINE_STRIP', {"pos": _v3(pts)})
    sh.bind()
    sh.uniform_float("viewportSize", (vp[2], vp[3]))
    sh.uniform_float("lineWidth", width)
    sh.uniform_float("color", col)
    b.draw(sh)


def disc(cx, cy, r, col, n=40):
    tris(icons.disc(cx, cy, r, n), col)


def ring(cx, cy, r, col, width=2.0, a0=0.0, a1=math.tau, n=48):
    polyline(icons.arc(cx, cy, r, a0, a1, n), col, width)


def pill(x0, y0, x1, y1, col):
    r = (y1 - y0) * 0.5
    t = icons.quad(x0 + r, y0, x1 - r, y1)
    t += icons.disc(x0 + r, y0 + r, r, 12)
    t += icons.disc(x1 - r, y0 + r, r, 12)
    tris(t, col)


def text_size(txt, size):
    txt = _tr(txt)
    blf.size(0, size)
    return blf.dimensions(0, txt)


def text(x, y, txt, size, col, shadow=True):
    txt = _tr(txt)
    fid = 0
    blf.size(fid, size)
    if shadow:
        blf.enable(fid, blf.SHADOW)
        blf.shadow(fid, 3, 0.0, 0.0, 0.0, 0.8 * col[3])
        blf.shadow_offset(fid, 1, -1)
    blf.position(fid, x, y, 0)
    blf.color(fid, *col)
    blf.draw(fid, txt)
    if shadow:
        blf.disable(fid, blf.SHADOW)


def icon(name, cx, cy, size, t, h, col, width=2.0, ang=0.0):
    lines, fills = icons.get(name, t, h)
    if ang:
        lines = [icons.rot(ln, -ang) for ln in lines]
        fills = [tuple(icons.rot(list(tr), -ang)) for tr in fills]
    if fills:
        tris([tuple((cx + x * size, cy + y * size) for x, y in tr) for tr in fills], col)
    for ln in lines:
        polyline([(cx + x * size, cy + y * size) for x, y in ln], col, width)


def tris3d(pos, col, xray=True):
    """pos: array (N*3, 3) float32 en coordenadas de mundo."""
    if pos is None or len(pos) == 0:
        return None
    sh = _shader('UNIFORM_COLOR')
    return batch_for_shader(sh, 'TRIS', {"pos": pos})


def draw_batch3d(batch, col, xray=True):
    if batch is None:
        return
    sh = _shader('UNIFORM_COLOR')
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_mask_set(False)
    gpu.state.depth_test_set('NONE' if xray else 'LESS_EQUAL')
    sh.bind()
    sh.uniform_float("color", col)
    batch.draw(sh)
    gpu.state.depth_test_set('NONE')
    gpu.state.depth_mask_set(True)
    gpu.state.blend_set('NONE')


def batch3d(prim, pos):
    """prim: 'POINTS' | 'LINES' | 'TRIS'; pos: lista de (x, y, z) de mundo."""
    if not pos:
        return None
    name = {'POINTS': 'POINT_UNIFORM_COLOR', 'LINES': 'POLYLINE_UNIFORM_COLOR'}.get(prim, 'UNIFORM_COLOR')
    return (name, batch_for_shader(_shader(name), prim, {"pos": pos}))


def draw3d(b, col, size=2.0):
    if b is None:
        return
    name, batch = b
    sh = _shader(name)
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_mask_set(False)
    gpu.state.depth_test_set('NONE')
    sh.bind()
    if name == 'POLYLINE_UNIFORM_COLOR':
        vp = gpu.state.viewport_get()
        sh.uniform_float("viewportSize", (vp[2], vp[3]))
        sh.uniform_float("lineWidth", size)
    elif name == 'POINT_UNIFORM_COLOR':
        gpu.state.point_size_set(size)
    sh.uniform_float("color", col)
    batch.draw(sh)
    gpu.state.point_size_set(1.0)
    gpu.state.depth_mask_set(True)
    gpu.state.blend_set('NONE')
