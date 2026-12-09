# Menú radial en A: toque rápido = A normal, mantener = radial animado.
import math
import time

import bpy
import gpu

from . import draw as D
from . import items as IT
from ..ops import features as FT
from ..loops import core as LC
from ..loops import walk as W
from .. import prefs as P
from ...i18n import tr as _tr

CENTER = -2
FLASH_T = 2.2

NUMKEYS = {'ONE': 0, 'TWO': 1, 'THREE': 2, 'FOUR': 3, 'FIVE': 4, 'SIX': 5, 'SEVEN': 6, 'EIGHT': 7,
           'NUMPAD_8': 0, 'NUMPAD_9': 1, 'NUMPAD_6': 2, 'NUMPAD_3': 3, 'NUMPAD_2': 4,
           'NUMPAD_1': 5, 'NUMPAD_4': 6, 'NUMPAD_7': 7}


def _ease(x):
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return 1.0 - (1.0 - x) ** 3


def _lerp(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


class OGCS_OT_radial(bpy.types.Operator):
    bl_idname = "ogc_select.radial"
    bl_label = "Selector radial KMP"
    bl_description = "Toque: seleccionar todo. Mantener: menú radial de selección"
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        return (P.enabled() and context.area is not None and context.area.type == 'VIEW_3D'
                and context.mode in {'EDIT_MESH', 'OBJECT'})

    # ------------------------------------------------------------- ciclo
    def invoke(self, context, event):
        p = P.get()
        self.tap_time = p.tap_time if p else 0.2
        self.tap_action = p.tap_action if p else 'TOGGLE'
        self.animate = p.animate if p else True
        self.preview = p.preview if p else True
        u = context.preferences.system.ui_scale
        self.u = u
        self.R = (p.radius if p else 110) * u
        self.B = (p.bubble if p else 25) * u

        self.edit = context.mode == 'EDIT_MESH'
        self.items = IT.mesh_items() if self.edit else IT.object_items()
        self.stage = 1
        self.ses = None
        self.flash = None
        self.amt_c = 0.0
        self.el_mode = LC.elem_mode(context) if self.edit else None
        self.pat = LC.current_pattern(context) if self.edit else "1"
        self.state = {}
        self.info = {}
        if self.edit:
            try:
                res = FT.results(context)
            except Exception as ex:
                print("Select KMP:", ex)
                res = []
            self.state["res"] = res
            for it in self.items:
                if it.kind:
                    feats = [r.features[i] for _, r in res for i in r.by_kind[it.kind]]
                    it.count = len(feats)
                    if feats:
                        rs = [2 * f.radius if it.kind in ("HOLE", "BOSS") else f.radius for f in feats]
                        lo, hi = min(rs), max(rs)
                        pre = "Ø" if it.kind in ("HOLE", "BOSS") else "r"
                        rng = (f"{pre} {FT.fmt_len(context, lo)}" if abs(hi - lo) <= 1e-6 * max(hi, 1e-9)
                               else f"{pre} {FT.fmt_len(context, lo)} – {FT.fmt_len(context, hi)}")
                        self.info[it.key] = f"{len(feats)} {it.label.lower()} · {rng}"

        rg = context.region
        self.region_ptr = rg.as_pointer()
        mx, my = event.mouse_region_x, event.mouse_region_y
        m = self.R + self.B + 60 * u
        cx = min(max(mx, m), rg.width - m) if rg.width > 2 * m else mx
        cy = min(max(my, m + 30 * u), rg.height - m) if rg.height > 2 * m + 30 * u else my
        self.center = (cx, cy)
        self.mouse = (mx, my)
        self.t0 = self.tlast = self.t_open = time.perf_counter()
        self.hover = -1
        self.amt = [0.0] * len(self.items)
        self.sticky = False
        self.batches = {}

        self._h2d = bpy.types.SpaceView3D.draw_handler_add(self._draw_px, (context,), 'WINDOW', 'POST_PIXEL')
        self._h3d = None
        if self.edit and self.preview:
            self._h3d = bpy.types.SpaceView3D.draw_handler_add(self._draw_3d, (context,), 'WINDOW', 'POST_VIEW')
        self._timer = context.window_manager.event_timer_add(1 / 60, window=context.window)
        context.window_manager.modal_handler_add(self)
        self.items1 = self.items
        self._update_hover()
        return {'RUNNING_MODAL'}

    # ------------------------------------------------------------- bucles
    def _say(self, msg):
        self.flash = (msg, time.perf_counter())

    def _enter_loops(self, context):
        try:
            ses = LC.Session(context)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            self._say(f"Error: {ex}")
            return
        if ses.ref is None:
            self._say(f"Selecciona primero un {LC.MODE_LABEL[self.el_mode].lower()}")
            return
        self.ses = ses
        self.stage = 2
        self.items = IT.loop_items(ses, context.region, context.region_data)
        self.amt = [0.0] * len(self.items)
        self.batches = {}
        self._recount()
        self.t0 = time.perf_counter()
        if self._h3d is None:
            self._h3d = bpy.types.SpaceView3D.draw_handler_add(self._draw_3d, (context,), 'WINDOW', 'POST_VIEW')
        self._update_hover()

    # ------------------------------------------------------------- crecer / reducir
    def _snapshot(self, context):
        import bmesh
        snap = []
        for o in FT.cache.edit_objects(context):
            bm = bmesh.from_edit_mesh(o.data)
            act = bm.select_history.active
            snap.append((o, [v.index for v in bm.verts if v.select], [e.index for e in bm.edges if e.select],
                         [f.index for f in bm.faces if f.select],
                         (type(act).__name__, act.index) if act is not None else None))
        return snap

    def _restore(self, snap):
        import bmesh
        for o, vs, es, fs, act in snap:
            try:
                bm = bmesh.from_edit_mesh(o.data)
            except ReferenceError:
                continue
            for seq in (bm.verts, bm.edges, bm.faces):
                seq.ensure_lookup_table()
                for x in seq:
                    x.select = False
            for seq, ids in ((bm.verts, vs), (bm.edges, es), (bm.faces, fs)):
                for i in ids:
                    if i < len(seq):
                        seq[i].select = True
            bm.select_history.clear()
            if act:
                seq = {"BMVert": bm.verts, "BMEdge": bm.edges, "BMFace": bm.faces}[act[0]]
                if act[1] < len(seq):
                    bm.select_history.add(seq[act[1]])
            bmesh.update_edit_mesh(o.data, loop_triangles=False, destructive=False)

    def _sel_count(self, context):
        import bmesh
        n = 0
        for o in FT.cache.edit_objects(context):
            bm = bmesh.from_edit_mesh(o.data)
            seq = bm.verts if self.el_mode == 'VERT' else bm.edges if self.el_mode == 'EDGE' else bm.faces
            n += sum(1 for x in seq if x.select)
        return n

    def _enter_grow(self, context):
        self.grow_snap = self._snapshot(context)
        if not any(s[1] for s in self.grow_snap):
            self._say(f"Selecciona primero un {LC.MODE_LABEL[self.el_mode].lower()}")
            return
        p = P.get()
        self.grow_lvl = 0
        self.grow_face = p.grow_face_step if p else True
        self.grow_n = self._sel_count(context)
        self.prev_stage = self.stage
        self.stage = 3
        self.items = []
        self.amt = []
        self.hover = CENTER
        self.t0 = time.perf_counter()

    def _grow(self, context, step):
        try:
            if step > 0:
                bpy.ops.mesh.select_more(use_face_step=self.grow_face)
            else:
                bpy.ops.mesh.select_less(use_face_step=self.grow_face)
        except RuntimeError as ex:
            self._say(str(ex).split("\n")[0])
            return
        n = self._sel_count(context)
        if n == self.grow_n:
            self._say("Ya no crece más" if step > 0 else "Ya no se reduce más")
            return
        self.grow_lvl += step
        self.grow_n = n

    def _grow_modal(self, context, event):
        et, ev = event.type, event.value
        if et in {'WHEELUPMOUSE', 'NUMPAD_PLUS', 'EQUAL', 'UP_ARROW'} and ev in {'PRESS', 'ANY', 'NOTHING'}:
            self._grow(context, 1)
        elif et in {'WHEELDOWNMOUSE', 'NUMPAD_MINUS', 'MINUS', 'DOWN_ARROW'} and ev in {'PRESS', 'ANY', 'NOTHING'}:
            self._grow(context, -1)
        elif et == 'F' and ev == 'PRESS':
            self.grow_face = not self.grow_face
            p = P.get()
            if p:
                p.grow_face_step = self.grow_face
            self._say("Crecer por " + ("caras (más uniforme)" if self.grow_face else "vértices"))
        elif et in {'LEFTMOUSE', 'RET', 'NUMPAD_ENTER', 'SPACE'} and ev == 'PRESS':
            self._cleanup(context)
            if self.grow_lvl:
                try:
                    bpy.ops.ed.undo_push(message="Select KMP: Crecer / Reducir")
                except Exception:
                    pass
            return {'FINISHED'}
        elif et in {'ESC', 'RIGHTMOUSE'} and ev == 'PRESS':
            self._restore(self.grow_snap)
            self._cleanup(context)
            return {'CANCELLED'}
        elif et in {'MIDDLEMOUSE', 'TRACKPADPAN', 'TRACKPADZOOM'}:
            return {'PASS_THROUGH'}
        return {'RUNNING_MODAL'}

    def _leave_loops(self):
        self.stage = 1
        self.ses = None
        self.items = self.items1
        self.amt = [0.0] * len(self.items)
        self.batches = {}
        self.t0 = time.perf_counter()
        self._update_hover()

    def _recount(self):
        for it in self.items:
            if it.data is not None:
                it.count = self.ses.count(it.data, self.pat)

    def _cycle(self, context, step):
        self.pat = LC.cycle_pattern(context, step)
        self.batches = {}
        self._recount()
        self._say("Patrón: " + W.describe_pattern(self.pat))

    def _cleanup(self, context):
        if getattr(self, "_h2d", None):
            bpy.types.SpaceView3D.draw_handler_remove(self._h2d, 'WINDOW')
            self._h2d = None
        if getattr(self, "_h3d", None):
            bpy.types.SpaceView3D.draw_handler_remove(self._h3d, 'WINDOW')
            self._h3d = None
        if getattr(self, "_timer", None):
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        self.batches = {}
        for w in context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == 'VIEW_3D':
                    a.tag_redraw()

    def cancel(self, context):
        self._cleanup(context)

    def _update_hover(self):
        dx = self.mouse[0] - self.center[0]
        dy = self.mouse[1] - self.center[1]
        if math.hypot(dx, dy) < 22 * self.u:
            self.hover = CENTER if self.edit else -1
            return
        n = len(self.items)
        if n == 0:
            self.hover = CENTER if self.edit else -1
            return
        a = math.atan2(dx, dy) % math.tau
        if self.stage == 2:
            def gap(it):
                d = abs(a - it.ang) % math.tau
                return min(d, math.tau - d)
            self.hover = min(range(n), key=lambda k: gap(self.items[k])) if n else -1
            return
        step = math.tau / n
        self.hover = int((a + step / 2) // step) % n

    def _ang(self, i):
        it = self.items[i]
        return it.ang if it.ang is not None else i * math.tau / len(self.items)

    def _run(self, context, event, idx):
        it = self.items[idx]
        if it.key == "GROW":
            self._enter_grow(context)
            return {'RUNNING_MODAL'}
        mode = 'ADD' if event.shift else 'SUB' if event.ctrl else 'SET'
        self._cleanup(context)
        try:
            msg = it.run(context, mode, self.state)
        except Exception as ex:
            msg = f"Error: {ex}"
            import traceback
            traceback.print_exc()
        if msg:
            warn = msg.startswith(("No ", "Necesitas", "Selecciona", "La selección", "Error"))
            self.report({'WARNING'} if warn else {'INFO'}, msg)
        try:
            bpy.ops.ed.undo_push(message=f"Select KMP: {it.label}")
        except Exception:
            pass
        return {'FINISHED'}

    def _tap(self, context):
        self._cleanup(context)
        act = self.tap_action
        try:
            if self.edit:
                bpy.ops.mesh.select_all(action=act)
            else:
                bpy.ops.object.select_all(action=act)
            bpy.ops.ed.undo_push(message="Select KMP: Todo")
        except RuntimeError:
            pass
        return {'FINISHED'}

    def modal(self, context, event):
        if context.area:
            context.area.tag_redraw()
        et, ev = event.type, event.value

        if et == 'TIMER':
            now = time.perf_counter()
            dt = now - self.tlast
            self.tlast = now
            k = min(1.0, dt * 14.0)
            for i in range(len(self.amt)):
                tgt = 1.0 if i == self.hover else 0.0
                self.amt[i] += (tgt - self.amt[i]) * k
            ready = self.stage == 2 or self.sticky or (now - self.t_open) > self.tap_time
            self.amt_c += ((1.0 if self.hover == CENTER and ready else 0.0) - self.amt_c) * k
            return {'RUNNING_MODAL'}

        if et in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            self.mouse = (event.mouse_region_x, event.mouse_region_y)
            self._update_hover()
            return {'RUNNING_MODAL'}

        if self.stage == 3:
            if et == 'A':
                return {'RUNNING_MODAL'}
            return self._grow_modal(context, event)

        if et == 'G' and ev == 'PRESS' and self.edit:
            self._enter_grow(context)
            return {'RUNNING_MODAL'}

        if et == 'A':
            if ev == 'RELEASE':
                if self.hover >= 0:
                    return self._run(context, event, self.hover)
                if self.stage == 1 and (time.perf_counter() - self.t_open) < self.tap_time \
                        and not self.sticky and self.tap_action != 'NONE':
                    return self._tap(context)
                self.sticky = True
            return {'RUNNING_MODAL'}

        if et == 'LEFTMOUSE' and ev == 'PRESS':
            if self.hover >= 0:
                return self._run(context, event, self.hover)
            if self.hover == CENTER:
                if self.stage == 1:
                    self._enter_loops(context)
                else:
                    self._cycle(context, 1)
                return {'RUNNING_MODAL'}
            self._cleanup(context)
            return {'CANCELLED'}

        if self.edit and ev == 'PRESS' and et in {'L', 'NUMPAD_5', 'NINE'}:
            if self.stage == 1:
                self._enter_loops(context)
            else:
                self._cycle(context, 1)
            return {'RUNNING_MODAL'}

        if self.stage == 2:
            if et == 'P' and ev == 'PRESS':
                self._cycle(context, -1 if event.shift else 1)
                return {'RUNNING_MODAL'}
            if et in {'WHEELUPMOUSE', 'WHEELDOWNMOUSE'}:
                self._cycle(context, 1 if et == 'WHEELUPMOUSE' else -1)
                return {'RUNNING_MODAL'}
            if et == 'BACK_SPACE' and ev == 'PRESS':
                self._leave_loops()
                return {'RUNNING_MODAL'}

        if et in {'RIGHTMOUSE', 'ESC'} and ev == 'PRESS':
            self._cleanup(context)
            return {'CANCELLED'}

        if ev == 'PRESS' and et in NUMKEYS and NUMKEYS[et] < len(self.items):
            return self._run(context, event, NUMKEYS[et])

        if et in {'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE', 'TRACKPADPAN', 'TRACKPADZOOM'}:
            return {'PASS_THROUGH'}
        return {'RUNNING_MODAL'}

    # ------------------------------------------------------------- dibujo
    def _draw_px(self, _ctx):
        try:
            rg = bpy.context.region
            if rg is None or rg.as_pointer() != self.region_ptr:
                return
            self._paint(bpy.context)
        except ReferenceError:
            pass
        except Exception:
            import traceback
            traceback.print_exc()

    def _paint(self, context):
        u = self.u
        now = time.perf_counter()
        t = now - self.t0
        anim = self.animate
        o = _ease(t / 0.16) if anim else 1.0
        o1 = _ease((now - self.t_open) / 0.16) if anim else 1.0
        cx, cy = self.center
        gpu.state.blend_set('ALPHA')

        # pista y centro
        if self.stage != 3:
            D.disc(cx, cy, self.R + self.B + 14 * u, (0.03, 0.04, 0.05, 0.18 * o1), 64)
            D.ring(cx, cy, self.R * (0.55 + 0.45 * o), (1, 1, 1, 0.09 * o), 1.5 * u, n=72)
        hc = self.amt_c
        hub = (16 if self.edit else 12) * u * (1.0 + 0.15 * hc)
        if self.edit:
            ccol = (0.40, 0.80, 1.00) if self.stage == 1 else (0.92, 0.93, 0.98)
            for k in range(2):
                if hc > 0.02:
                    D.disc(cx, cy, hub + (k + 1) * 4 * u, (*ccol, 0.08 * hc * o1), 32)
            base = _lerp((0.08, 0.09, 0.12), (ccol[0] * 0.3, ccol[1] * 0.3, ccol[2] * 0.3), hc)
            D.disc(cx, cy, hub, (*base, 0.9 * o1), 32)
            D.ring(cx, cy, hub, (*ccol, (0.45 + 0.55 * hc) * o1), (1.5 + hc) * u, n=36)
            if self.stage == 3:
                hub = 30 * u
                ccol = (0.55, 0.92, 0.32)
                D.disc(cx, cy, hub + 6 * u, (*ccol, 0.10 * o), 40)
                D.disc(cx, cy, hub, (0.07, 0.10, 0.07, 0.92 * o), 40)
                D.ring(cx, cy, hub, (*ccol, 0.9 * o), 2.2 * u, n=48)
                D.icon("grow", cx, cy + 6 * u, hub * 0.42, t, 1.0 if anim else 0.0, (*ccol, o), 1.8 * u)
                s = f"{self.grow_lvl:+d}" if self.grow_lvl else "0"
                fs = 13 * u
                tw, th = D.text_size(s, fs)
                D.text(cx - tw / 2, cy - hub * 0.62, s, fs, (1, 1, 1, o))
                # flechas de rueda
                for sgn in (1, -1):
                    ay = cy + sgn * (hub + 14 * u)
                    D.tris([((cx - 7 * u, ay - sgn * 4 * u), (cx + 7 * u, ay - sgn * 4 * u), (cx, ay + sgn * 5 * u))],
                           (*ccol, (0.9 if sgn > 0 else 0.55) * o))
                lab = f"{self.grow_n} {LC.ELEM_PLURAL[self.el_mode]}"
                fs = 11 * u
                tw, th = D.text_size(lab, fs)
                ly = cy - hub - 30 * u - th
                D.pill(cx - tw / 2 - 4 * u, ly - 4 * u, cx + tw / 2 + 4 * u, ly + th + 4 * u, (0.05, 0.06, 0.08, 0.7 * o))
                D.text(cx - tw / 2, ly, lab, fs, (0.92, 0.93, 0.97, o))
                s = self._footer()
                fs = 11.5 * u
                tw, th = D.text_size(s, fs)
                fy = cy - self.R - self.B - 46 * u
                D.pill(cx - tw / 2 - 9 * u, fy - 6 * u, cx + tw / 2 + 9 * u, fy + th + 6 * u, (0.05, 0.06, 0.08, 0.75 * o))
                D.text(cx - tw / 2, fy, s, fs, (0.9, 0.91, 0.95, o))
                gpu.state.blend_set('NONE')
                return
            ic = IT.MODE_ICON[self.el_mode] if self.stage == 1 else "pattern"
            D.icon(ic, cx, cy, hub * 0.55, t, hc if anim else 0.0,
                   (*_lerp((0.85, 0.87, 0.92), ccol, 0.3 + 0.7 * hc), o1), (1.4 + 0.6 * hc) * u)
            lab = LC.MODE_LABEL[self.el_mode] if self.stage == 1 else W.describe_pattern(self.pat)
            fs = 11 * u
            tw, th = D.text_size(lab, fs)
            ly = cy - hub - 10 * u - th
            if self.stage == 2:          # franja con el patrón
                cells = self.pat * max(1, -(-8 // len(self.pat)))
                cells = cells[:max(8, len(self.pat))]
                cs, cg = 7 * u, 3 * u
                wd = len(cells) * (cs + cg) - cg
                x0, sy = cx - wd / 2, cy - hub - 8 * u - cs
                D.pill(x0 - 5 * u, sy - 4 * u, x0 + wd + 5 * u, sy + cs + 4 * u, (0.05, 0.06, 0.08, 0.7 * o))
                for k, c in enumerate(cells):
                    x = x0 + k * (cs + cg)
                    q = [((x, sy), (x + cs, sy), (x + cs, sy + cs)), ((x, sy), (x + cs, sy + cs), (x, sy + cs))]
                    D.tris(q, (*ccol, (0.95 if c == "1" else 0.18) * o))
                ly = sy - 8 * u - th
            pad = 4 * u
            D.pill(cx - tw / 2 - pad, ly - pad, cx + tw / 2 + pad, ly + th + pad, (0.05, 0.06, 0.08, 0.6 * o1))
            D.text(cx - tw / 2, ly, lab, fs, (0.92, 0.93, 0.97, o1))
        else:
            D.disc(cx, cy, hub * 1.7, (0.05, 0.06, 0.08, 0.7 * o))
            D.ring(cx, cy, hub, (1, 1, 1, 0.3 * o), 1.5 * u)
        if self.hover >= 0:
            col = self.items[self.hover].color
            h = self.amt[self.hover]
            a = math.pi / 2 - self._ang(self.hover)
            rr = hub + 6 * u if self.edit else hub * 1.7
            sp = min(0.38 * math.tau / max(len(self.items), 1), 0.5)
            D.ring(cx, cy, rr, (*col, 0.95 * o), (3.5 + 1.5 * h) * u, a - sp, a + sp, 16)
            if not self.edit:
                D.disc(cx, cy, 4 * u * (1 + 0.3 * h), (*col, 0.9 * o), 16)
        elif not self.edit:
            pulse = 0.5 + 0.5 * math.sin(t * 5.0) if anim else 1.0
            D.disc(cx, cy, 3.5 * u, (1, 1, 1, (0.35 + 0.35 * pulse) * o), 16)

        for i, it in enumerate(self.items):
            ai = _ease((t - i * 0.022) / 0.18) if anim else 1.0
            if ai <= 0.001:
                continue
            ang = self._ang(i)
            rr = self.R * (0.55 + 0.45 * ai)
            sx, cy_ = math.sin(ang), math.cos(ang)
            x, y = cx + rr * sx, cy + rr * cy_
            h = self.amt[i]
            dis = it.count == 0
            col = it.color
            br = self.B * (1.0 + 0.2 * h) * (0.6 + 0.4 * ai)

            if h > 0.02 and not dis:
                for k in range(3):
                    D.disc(x, y, br + (k + 1) * 4 * u, (*col, 0.07 * h * ai), 40)
                if anim:
                    f = (t * 1.1) % 1.0
                    D.ring(x, y, br + f * 16 * u, (*col, (1 - f) * 0.55 * h), 2 * u, n=40)

            base = _lerp((0.11, 0.12, 0.15), (col[0] * 0.32, col[1] * 0.32, col[2] * 0.32), h)
            D.disc(x, y, br, (*base, 0.93 * ai), 40)
            D.ring(x, y, br, (*col, (0.4 + 0.6 * h) * ai * (0.35 if dis else 1.0)), (1.5 + 1.2 * h) * u, n=40)
            icol = _lerp((0.90, 0.91, 0.95), col, 0.3 + 0.7 * h)
            D.icon(it.icon, x, y, br * 0.52, t, h if anim else 0.0,
                   (*icol, ai * (0.35 if dis else 1.0)), (1.5 + 0.7 * h) * u, ang if it.spin else 0.0)

            if it.count is not None:
                s = str(it.count)
                fs = 10 * u
                tw, th = D.text_size(s, fs)
                rad = max(8 * u, tw * 0.5 + 5 * u)
                bx, by = x + br * 0.74, y + br * 0.74
                bcol = (0.35, 0.36, 0.4) if dis else col
                D.disc(bx, by, rad, (*bcol, ai), 20)
                D.text(bx - tw / 2, by - th / 2, s, fs, (0.04, 0.05, 0.06, ai), shadow=False)

            fs = 12.5 * u * (1.0 + 0.08 * h)
            tw, th = D.text_size(it.label, fs)
            gap = 9 * u
            if sx > 0.3:
                lx, ly = x + br + gap, y - th / 2
            elif sx < -0.3:
                lx, ly = x - br - gap - tw, y - th / 2
            else:
                lx = x - tw / 2
                ly = y + br + gap if cy_ > 0 else y - br - gap - th
            pad = 5 * u
            D.pill(lx - pad, ly - pad, lx + tw + pad, ly + th + pad, (0.05, 0.06, 0.08, (0.55 + 0.3 * h) * ai))
            D.text(lx, ly, it.label, fs, (*_lerp((0.82, 0.83, 0.88), (1, 1, 1), h), ai * (0.5 if dis else 1.0)))

        # pie: descripción de la opción
        s = self._footer()
        fs = 11.5 * u
        tw, th = D.text_size(s, fs)
        fy = cy - self.R - self.B - 46 * u
        D.pill(cx - tw / 2 - 9 * u, fy - 6 * u, cx + tw / 2 + 9 * u, fy + th + 6 * u, (0.05, 0.06, 0.08, 0.75 * o1))
        D.text(cx - tw / 2, fy, s, fs, (0.9, 0.91, 0.95, o1))
        gpu.state.blend_set('NONE')

    def _footer(self):
        now = time.perf_counter()
        if self.flash and now - self.flash[1] < FLASH_T:
            return self.flash[0]
        if self.stage == 3:
            how = "caras" if self.grow_face else "vértices"
            return (f"Rueda ↑ crece · ↓ reduce   ·   F: por {how}   ·   clic / Enter acepta"
                    "   ·   Esc deshace")
        if self.stage == 2:
            if self.hover >= 0:
                it = self.items[self.hover]
                head = "Nada que seleccionar" if it.count == 0 else it.hint
                return f"{_tr(head)}   ·   {_tr('Shift añade · Ctrl quita')}"
            return (f"Patrón: {W.describe_pattern(self.pat)}   ·   rueda / P / clic aquí lo cambia"
                    "   ·   Retroceso vuelve")
        if self.hover >= 0:
            it = self.items[self.hover]
            s = self.info.get(it.key) or ("Ninguno detectado" if it.count == 0 else it.hint) or it.label
            return _tr(s) + "   ·   " + _tr("Shift añade · Ctrl quita")
        if self.hover == CENTER and self.amt_c > 0.5:
            return f"{LC.MODE_LABEL[self.el_mode]}: bucles, patrones y crecer   ·   clic, L o 5"
        if self.edit:
            return "Elige con el cursor o 1-8   ·   centro / L: bucles   ·   G: crecer   ·   Esc cancela"
        return "Elige con el cursor o 1-8   ·   Esc / clic derecho cancela"

    def _draw_3d(self, _ctx):
        try:
            if self.stage == 2:
                self._draw_loops()
                return
            if not self.preview or self.hover < 0:
                return
            it = self.items[self.hover]
            if not it.kind:
                return
            h = self.amt[self.hover]
            t = time.perf_counter() - self.t0
            col = IT.KIND_COLOR.get(it.kind, it.color)
            alpha = (0.22 + 0.22 * (0.5 + 0.5 * math.sin(t * 7.0))) * h
            for obj, res in self.state.get("res", []):
                key = (obj.name, it.kind)
                if key not in self.batches:
                    self.batches[key] = D.tris3d(res.tri_pos.get(it.kind), None)
                D.draw_batch3d(self.batches[key], (*col, alpha), xray=True)
        except ReferenceError:
            pass
        except Exception:
            import traceback
            traceback.print_exc()

    def _draw_loops(self):
        u = self.u
        all_i = next((k for k, it in enumerate(self.items) if it.data == 'ALL'), None)
        h_all = self.amt[all_i] if all_i is not None else 0.0
        anyh = self.hover >= 0 and self.items[self.hover].data is not None
        base = 0.16 if anyh else 0.5
        for idx, it in enumerate(self.items):
            if it.data is None or it.data == 'ALL':
                continue
            key = ("L", idx, self.pat)
            b = self.batches.get(key)
            if b is None:
                on, off = self.ses.geometry(it.data, self.pat)
                b = self.batches[key] = (D.batch3d('TRIS', on["tris"]), D.batch3d('LINES', on["lines"]),
                                         D.batch3d('POINTS', on["pts"]), D.batch3d('TRIS', off["tris"]),
                                         D.batch3d('LINES', off["lines"]), D.batch3d('POINTS', off["pts"]))
            hh = max(self.amt[idx], h_all)
            a = base + (1.0 - base) * hh
            col = it.color
            grey = (0.72, 0.74, 0.82)
            D.draw3d(b[3], (*grey, 0.10 * a))
            D.draw3d(b[4], (*grey, 0.35 * a), 1.5 * u)
            D.draw3d(b[5], (*grey, 0.55 * a), 5 * u)
            D.draw3d(b[0], (*col, 0.38 * a))
            D.draw3d(b[1], (*col, 0.95 * a), (2.0 + 2.0 * hh) * u)
            D.draw3d(b[2], (*col, a), (6.0 + 4.0 * hh) * u)
        if self.ses.ref is not None:
            key = ("SEED",)
            if key not in self.batches:
                p = self.ses.refM @ LC.ctr(self.ses.ref)
                self.batches[key] = D.batch3d('POINTS', [tuple(p)])
            D.draw3d(self.batches[key], (1, 1, 1, 0.95), 9 * u)


classes = (OGCS_OT_radial,)
