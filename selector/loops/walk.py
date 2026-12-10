# Recorridos ordenados de bucles/anillos sobre BMesh (sin bpy: se puede probar fuera de Blender).
# Solo usa: v.link_edges, e.verts, e.link_faces, f.edges, f.verts.


def _nfaces(e):
    return len(e.link_faces)


def _other(e, v):
    a, b = e.verts
    return b if a is v else a


def _shares_face(a, b):
    fa = a.link_faces
    return any(f in fa for f in b.link_faces)


def _loop_next(e, v):
    """Arista que continúa el bucle de e al atravesar el vértice v (None = se corta)."""
    le = [x for x in v.link_edges if x is not e]
    nf = _nfaces(e)
    if nf == 1:                                   # borde abierto: seguir el borde
        c = [x for x in le if _nfaces(x) == 1]
        return c[0] if len(c) == 1 else None
    if nf == 0:                                   # arista suelta (wire)
        c = [x for x in le if _nfaces(x) == 0]
        return c[0] if len(c) == 1 else None
    if len(v.link_edges) != 4:                    # polo: el bucle termina
        return None
    c = [x for x in le if not _shares_face(e, x)]
    return c[0] if len(c) == 1 else None


class Seq:
    """Secuencia ordenada. items: elementos; closed: bucle cerrado; seed: índice del semilla."""
    __slots__ = ("items", "closed", "seed", "kind", "edges")

    def __init__(self, items, closed, seed, kind, edges=None):
        self.items, self.closed, self.seed, self.kind, self.edges = items, closed, seed, kind, edges


def edge_loop(e):
    """Devuelve (aristas ordenadas, cerrado)."""
    seen = {e}
    fwd, closed = [], False
    cur, v = e, e.verts[1]
    while True:
        nx = _loop_next(cur, v)
        if nx is None:
            break
        if nx is e:
            closed = True
            break
        if nx in seen:
            break
        fwd.append(nx)
        seen.add(nx)
        v = _other(nx, v)
        cur = nx
    if closed:
        return [e] + fwd, True
    bwd = []
    cur, v = e, e.verts[0]
    while True:
        nx = _loop_next(cur, v)
        if nx is None or nx in seen:
            break
        bwd.append(nx)
        seen.add(nx)
        v = _other(nx, v)
        cur = nx
    return bwd[::-1] + [e] + fwd, False


def chain_verts(edges, closed):
    """Vértices en orden a lo largo de una cadena de aristas."""
    if not edges:
        return []
    if len(edges) == 1:
        return list(edges[0].verts)

    def shared(a, b):
        for v in a.verts:
            if v in b.verts:
                return v
        return None
    js = [shared(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]
    if closed:
        last = shared(edges[-1], edges[0])
        return [last] + js
    return [_other(edges[0], js[0])] + js + [_other(edges[-1], js[-1])]


def _ring_step(e, f):
    if f is None or len(f.verts) != 4:
        return None
    ev = e.verts
    for x in f.edges:
        if x is not e and x.verts[0] not in ev and x.verts[1] not in ev:
            return x
    return None


def _other_face(e, f):
    fs = e.link_faces
    if len(fs) != 2:
        return None
    return fs[1] if fs[0] is f else fs[0]


def edge_ring(e, first_face=None):
    """Devuelve (aristas, caras, cerrado). caras[i] queda entre aristas[i] y aristas[i+1]."""
    fs = list(e.link_faces)
    if first_face is not None and first_face in fs:
        fs.remove(first_face)
        fs.insert(0, first_face)
    seen = {e}
    fe, ff, closed = [], [], False
    cur, f = e, (fs[0] if fs else None)
    while f is not None:
        nx = _ring_step(cur, f)
        if nx is None:
            break
        if nx is e:
            ff.append(f)
            closed = True
            break
        if nx in seen:
            break
        ff.append(f)
        fe.append(nx)
        seen.add(nx)
        cur, f = nx, _other_face(nx, f)
    if closed:
        return [e] + fe, ff, True
    be, bf = [], []
    cur, f = e, (fs[1] if len(fs) > 1 else None)
    while f is not None:
        nx = _ring_step(cur, f)
        if nx is None or nx in seen:
            break
        bf.append(f)
        be.append(nx)
        seen.add(nx)
        cur, f = nx, _other_face(nx, f)
    return be[::-1] + [e] + fe, bf[::-1] + ff, False


# ----------------------------------------------------------------- candidatos por modo

def vert_candidates(v):
    """Bucles que pasan por v (uno por par de aristas opuestas; en polos, un rayo por arista)."""
    out, used = [], set()
    for e in v.link_edges:
        if e in used:
            continue
        edges, closed = edge_loop(e)
        used.update(edges)
        verts = chain_verts(edges, closed)
        if v not in verts:
            continue
        out.append(Seq(verts, closed, verts.index(v), "VLOOP", edges))
    return out


def edge_candidates(e):
    out = []
    edges, closed = edge_loop(e)
    out.append(Seq(edges, closed, edges.index(e), "ELOOP"))
    if _nfaces(e) > 0:
        re_, _, rc = edge_ring(e)
        if len(re_) > 1:
            out.append(Seq(re_, rc, re_.index(e), "ERING"))
    return out


def face_candidates(f):
    """Bucles de caras que atraviesan f. Quad: 2 direcciones; otros: una por arista (si sale algo)."""
    out = []
    fe = list(f.edges)
    pick = fe[:2] if len(fe) == 4 else fe
    for x in pick:
        ring_e, ring_f, closed = edge_ring(x, first_face=f)
        if f not in ring_f:
            ring_f = [f] + ring_f            # cara no-quad: arrancar desde ella
        if len(ring_f) <= 1:
            continue
        out.append(Seq(ring_f, closed, ring_f.index(f), "FLOOP", ring_e))
    return out


def candidates(el, mode):
    if mode == 'VERT':
        return vert_candidates(el)
    if mode == 'EDGE':
        return edge_candidates(el)
    return face_candidates(el)


# ----------------------------------------------------------------- patrones

def apply_pattern(seq, pat):
    """Elementos de seq que el patrón ("1"=sí, "0"=no) deja seleccionados, contando desde la semilla."""
    n = len(pat)
    if n == 0 or pat == "1" * n:
        return list(seq.items), False
    L = len(seq.items)
    out = []
    for i, el in enumerate(seq.items):
        d = (i - seq.seed) % L if seq.closed else i - seq.seed
        if pat[d % n] == "1":
            out.append(el)
    seam = seq.closed and (L % n != 0)
    return out, seam


def clean_pattern(s):
    s = "".join(c for c in (s or "") if c in "01")[:24]
    return s if "1" in s else "1"


def describe_pattern(p):
    if p == "1":
        return "Continuous"
    # forma simple 1..10..0
    k = len(p) - len(p.lstrip("1"))
    if p == "1" * k + "0" * (len(p) - k):
        return f"{k} yes · {len(p) - k} no"
    return p.replace("1", "■").replace("0", "□")


def simple_nth(p):
    """(seleccionados, saltados) si el patrón es 1..10..0, si no None."""
    k = len(p) - len(p.lstrip("1"))
    if k and p == "1" * k + "0" * (len(p) - k):
        return k, len(p) - k
    return None
