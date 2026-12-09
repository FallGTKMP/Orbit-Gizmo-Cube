# Select KMP - detector de rasgos CAD (fillets, chaflanes, agujeros, ejes) sobre mallas.
# Núcleo en numpy puro: no depende de bpy, así se puede probar fuera de Blender.

import math
import numpy as np

FILLET, CHAMFER, HOLE, BOSS, PLANAR, CURVED = "FILLET", "CHAMFER", "HOLE", "BOSS", "PLANAR", "CURVED"
KINDS = (FILLET, CHAMFER, HOLE, BOSS, PLANAR, CURVED)
H_RATIO = 2.2  # máx. relación de anchos entre parches vecinos de una misma superficie curva


class Cfg:
    """Umbrales (ángulos en grados, factores relativos a la diagonal del objeto)."""

    def __init__(self, flat=1.0, sharp=50.0, strip=0.06, fillet_max=0.12,
                 cham_min=10.0, cham_max=80.0):
        self.flat = flat
        self.sharp = sharp
        self.strip = strip
        self.fillet_max = fillet_max
        self.cham_min = cham_min
        self.cham_max = cham_max

    def key(self):
        return (round(self.flat, 4), round(self.sharp, 4), round(self.strip, 5),
                round(self.fillet_max, 5), round(self.cham_min, 4), round(self.cham_max, 4))


class Feature:
    __slots__ = ("kind", "faces", "radius", "center", "axis", "sweep", "convex", "area")

    def __init__(self, kind, faces, radius, center, axis=None, sweep=None, convex=True, area=0.0):
        self.kind = kind
        self.faces = faces
        self.radius = radius
        self.center = center
        self.axis = axis
        self.sweep = sweep
        self.convex = convex
        self.area = area


class Analysis:
    def __init__(self, n_faces, diag):
        self.n_faces = n_faces
        self.diag = diag
        self.features = []
        self.by_kind = {k: [] for k in KINDS}
        self.face_feature = np.full(n_faces, -1, dtype=np.int64)
        self.tri_pos = {}

    def add(self, f):
        i = len(self.features)
        self.features.append(f)
        self.by_kind[f.kind].append(i)
        self.face_feature[f.faces] = i

    def count(self, kind):
        return len(self.by_kind.get(kind, ()))


# ----------------------------------------------------------------- utilidades

def components(n, a, b):
    """Componentes conexas (n nodos, aristas a-b) sin scipy: enganche de raíces + saltos."""
    lab = np.arange(n, dtype=np.int64)
    if len(a) == 0:
        return lab
    a = np.asarray(a, dtype=np.int64)
    b = np.asarray(b, dtype=np.int64)
    while True:
        ra, rb = lab[a], lab[b]
        m = np.minimum(ra, rb)
        new = lab.copy()
        np.minimum.at(new, ra, m)
        np.minimum.at(new, rb, m)
        while True:
            nn = new[new]
            if np.array_equal(nn, new):
                break
            new = nn
        if np.array_equal(new, lab):
            return lab
        lab = new


def _bc(idx, w, n):
    return np.bincount(idx, weights=w, minlength=n)


def _seg_reduce(keys_sorted, vals, n, fn):
    """Reducción (max/min) por grupo sobre arrays ya ordenados por clave."""
    out = np.zeros(n)
    if len(keys_sorted) == 0:
        return out
    starts = np.flatnonzero(np.r_[True, keys_sorted[1:] != keys_sorted[:-1]])
    out[keys_sorted[starts]] = fn.reduceat(vals, starts)
    return out


# ----------------------------------------------------------------- análisis

def analyze(V, loop_vert, p_start, p_total, cfg, tris=None, tri_poly=None):
    """V: (nV,3) coords en mundo. loop_vert/p_start/p_total: topología tipo bpy.Mesh."""
    V = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    loop_vert = np.asarray(loop_vert, dtype=np.int64)
    p_start = np.asarray(p_start, dtype=np.int64)
    p_total = np.asarray(p_total, dtype=np.int64)
    P = len(p_start)
    nV = len(V)
    diag = float(np.linalg.norm(V.max(0) - V.min(0))) if nV else 1.0
    diag = diag if diag > 1e-12 else 1.0
    res = Analysis(P, diag)
    if P == 0:
        return res

    flat = math.radians(cfg.flat)
    sharp = math.radians(cfg.sharp)
    cmin = math.radians(cfg.cham_min)
    cmax = math.radians(cfg.cham_max)

    # --- caras: normal (Newell), área, centroide
    pol = np.repeat(np.arange(P), p_total)
    loc = np.arange(len(loop_vert)) - p_start[pol]
    nxt = p_start[pol] + (loc + 1) % p_total[pol]
    va, vb = loop_vert, loop_vert[nxt]
    pa, pb = V[va], V[vb]
    cr = np.cross(pa, pb)
    ns = np.stack([_bc(pol, cr[:, k], P) for k in range(3)], 1)
    nl = np.linalg.norm(ns, axis=1)
    area = nl * 0.5
    nrm = ns / np.maximum(nl, 1e-30)[:, None]
    cent = np.stack([_bc(pol, pa[:, k], P) for k in range(3)], 1) / p_total[:, None]

    # --- aristas
    lo, hi = np.minimum(va, vb), np.maximum(va, vb)
    key = lo * nV + hi
    ukey, inv = np.unique(key, return_inverse=True)
    inv = inv.ravel()
    E = len(ukey)
    e_lo, e_hi = ukey // nV, ukey % nV
    cnt = np.bincount(inv, minlength=E)
    order = np.argsort(inv, kind="stable")
    first = np.searchsorted(inv[order], np.arange(E))
    evec = V[e_hi] - V[e_lo]
    elen_all = np.linalg.norm(evec, axis=1)

    man = np.flatnonzero(cnt == 2)
    f1 = pol[order[first[man]]]
    f2 = pol[order[first[man] + 1]]
    elen = elen_all[man]
    edir = evec[man] / np.maximum(elen, 1e-30)[:, None]
    emid = (V[e_lo[man]] + V[e_hi[man]]) * 0.5
    ang = np.arccos(np.clip(np.einsum("ij,ij->i", nrm[f1], nrm[f2]), -1.0, 1.0))
    ang[(area[f1] < 1e-20) | (area[f2] < 1e-20)] = math.pi / 2
    convex = np.einsum("ij,ij->i", cent[f2] - emid, nrm[f1]) < 0

    opn = np.flatnonzero(cnt == 1)
    of = pol[order[first[opn]]]
    olen = elen_all[opn]

    # --- parches planos
    isflat = ang < flat
    pl = components(P, f1[isflat], f2[isflat])
    _, pl = np.unique(pl, return_inverse=True)
    pl = pl.ravel()
    K = int(pl.max()) + 1
    # un parche "plano" encadenado (anillo casi plano) no es plano: se re-divide
    for tight_deg in (0.05, 0.005, -1.0):
        pn = np.stack([_bc(pl, nrm[:, k] * area, K) for k in range(3)], 1)
        pn /= np.maximum(np.linalg.norm(pn, axis=1), 1e-30)[:, None]
        dev = np.arccos(np.clip(np.einsum("ij,ij->i", nrm, pn[pl]), -1.0, 1.0))
        dev[area < 1e-20] = 0.0
        maxdev = np.zeros(K)
        np.maximum.at(maxdev, pl, dev)
        bad_p = maxdev > max(1.5 * flat, math.radians(1.0))
        if not bad_p.any():
            break
        bad_f = bad_p[pl]
        tight = (ang < math.radians(tight_deg)) & bad_f[f1] & bad_f[f2]
        sub = components(P, f1[tight], f2[tight]) + P
        pl = np.where(bad_f, sub, pl)
        _, pl = np.unique(pl, return_inverse=True)
        pl = pl.ravel()
        K = int(pl.max()) + 1
    isflat = pl[f1] == pl[f2]
    p_area = _bc(pl, area, K)

    # centroide de parche (ponderado por área)
    pc = np.stack([_bc(pl, cent[:, k] * area, K) for k in range(3)], 1) / np.maximum(p_area, 1e-30)[:, None]

    # PCA por parche con vértices únicos (evita sesgo por triangulación)
    lp_all = pl[pol]
    uk = np.unique(lp_all * nV + va)
    lp = uk // nV
    up = V[uk % nV]
    lcount = np.bincount(lp, minlength=K).astype(float)
    mean = np.stack([_bc(lp, up[:, k], K) for k in range(3)], 1) / lcount[:, None]
    d = up - mean[lp]
    cov = np.zeros((K, 3, 3))
    for i in range(3):
        for j in range(i, 3):
            c = _bc(lp, d[:, i] * d[:, j], K) / lcount
            cov[:, i, j] = c
            cov[:, j, i] = c
    _, vecs = np.linalg.eigh(cov)
    major, mid = vecs[:, :, 2], vecs[:, :, 1]
    pm = np.einsum("ij,ij->i", d, major[lp])
    pw = np.einsum("ij,ij->i", d, mid[lp])
    length = _seg_reduce(lp, pm, K, np.maximum) - _seg_reduce(lp, pm, K, np.minimum)
    width = _seg_reduce(lp, pw, K, np.maximum) - _seg_reduce(lp, pw, K, np.minimum)

    strip_w = cfg.strip * diag
    is_strip = (width <= strip_w) | ((length >= 3.0 * width) & (width <= 4.0 * strip_w))
    cham_shape = (width <= strip_w) | (length >= 2.0 * width)

    # --- profundidad de cada parche respecto de la arista (para continuidad de curvatura)
    q1, q2 = pl[f1], pl[f2]

    def _h(c):
        x = c - emid
        return np.linalg.norm(x - np.einsum("ij,ij->i", x, edir)[:, None] * edir, axis=1)

    h1, h2 = _h(pc[q1]), _h(pc[q2])
    hr = np.maximum(h1, h2) / np.maximum(np.minimum(h1, h2), 1e-30)
    smooth = (~isflat) & (ang < sharp) & (q1 != q2) & (hr <= H_RATIO)

    bnd = q1 != q2
    bp = np.r_[q1[bnd], q2[bnd]]
    bq = np.r_[q2[bnd], q1[bnd]]
    ba = np.r_[ang[bnd], ang[bnd]]
    bl = np.r_[elen[bnd], elen[bnd]]
    bcv = np.r_[convex[bnd], convex[bnd]]
    bsm = np.r_[smooth[bnd], smooth[bnd]]
    perim = _bc(bp, bl, K) + _bc(pl[of], olen, K)

    in_c = (ba >= cmin) & (ba <= cmax)
    cham_len = _bc(bp[in_c], bl[in_c], K)
    cham_cvx = _bc(bp[in_c], bl[in_c] * bcv[in_c], K)
    curv = bsm
    curv_len = _bc(bp[curv], bl[curv], K)
    pairs = np.unique(np.stack([bp[in_c], bq[in_c]], 1), axis=0) if in_c.any() else np.zeros((0, 2), np.int64)
    distinct = np.bincount(pairs[:, 0], minlength=K) if len(pairs) else np.zeros(K, np.int64)
    cons = np.maximum(cham_cvx, cham_len - cham_cvx) >= 0.8 * np.maximum(cham_len, 1e-30)
    is_cham = (cham_shape & (cham_len >= 0.5 * perim) & (distinct >= 2)
               & (curv_len < 0.2 * perim) & cons & (cham_len > 0))

    # --- regiones curvas: crecer entre franjas por aristas suaves
    soft = smooth & ~is_cham[q1] & ~is_cham[q2]
    link = isflat | soft
    R = components(P, f1[link], f2[link])
    _, R = np.unique(R, return_inverse=True)
    R = R.ravel()
    nR = int(R.max()) + 1

    # parches por región
    pr = np.unique(np.stack([R, pl], 1), axis=0)
    npatch = np.bincount(pr[:, 0], minlength=nR)
    patch_of_region = np.full(nR, -1, np.int64)
    patch_of_region[pr[:, 0]] = pr[:, 1]

    fo = np.argsort(R, kind="stable")
    rs = R[fo]
    rstart = np.searchsorted(rs, np.arange(nR))
    rend = np.r_[rstart[1:], P]

    # aristas internas curvas por región
    ri = (R[f1] == R[f2]) & soft
    ie_r = R[f1[ri]]
    ia = ang[ri]
    dc = pc[q2[ri]] - pc[q1[ri]]
    t_ = edir[ri]
    dcp = np.linalg.norm(dc - np.einsum("ij,ij->i", dc, t_)[:, None] * t_, axis=1)
    r_e = dcp / np.maximum(2.0 * np.sin(ia * 0.5), 1e-9)
    il = elen[ri]
    icv = convex[ri]
    io = np.argsort(ie_r, kind="stable")
    ie_rs = ie_r[io]
    istart = np.searchsorted(ie_rs, np.arange(nR))
    iend = np.searchsorted(ie_rs, np.arange(nR), side="right")

    # frontera de región: longitud suave vs total
    rb = R[f1] != R[f2]
    rb_soft = rb & (ang < sharp)
    rsoft = _bc(R[f1[rb_soft]], elen[rb_soft], nR) + _bc(R[f2[rb_soft]], elen[rb_soft], nR)
    rtot = _bc(R[f1[rb]], elen[rb], nR) + _bc(R[f2[rb]], elen[rb], nR) + _bc(R[of], olen, nR)

    # vértices (loops) ordenados por región
    lR = R[pol]
    lo_ord = np.argsort(lR, kind="stable")
    lRs = lR[lo_ord]
    lstart = np.searchsorted(lRs, np.arange(nR))
    lend = np.searchsorted(lRs, np.arange(nR), side="right")

    fmax_r = cfg.fillet_max * diag

    feats = []
    for r in range(nR):
        F = fo[rstart[r]:rend[r]]
        A = area[F]
        At = float(A.sum())
        if At <= 0:
            continue
        ctr = (cent[F] * A[:, None]).sum(0) / At

        if npatch[r] == 1:
            p = patch_of_region[r]
            if is_cham[p]:
                ff = np.flatnonzero(pl == p) if len(F) != np.count_nonzero(pl == p) else F
                feats.append(Feature(CHAMFER, np.sort(ff), float(width[p]), ctr,
                                convex=bool(cham_cvx[p] >= 0.5 * cham_len[p]), area=At))
            elif not is_strip[p]:
                feats.append(Feature(PLANAR, np.sort(F), 0.0, ctr, axis=nrm[F[np.argmax(A)]], area=At))
            continue

        ii = io[istart[r]:iend[r]]
        if len(ii) == 0:
            continue
        thetas = ia[ii]
        lens = il[ii]
        radius_e = float(np.percentile(r_e[ii], 15))
        cvx_frac = float((lens * icv[ii]).sum() / max(lens.sum(), 1e-30))
        max_t = float(thetas.max())

        N = nrm[F]
        w = A / At
        nm = (N * w[:, None]).sum(0)
        Nc = N - nm
        C = (Nc * w[:, None]).T @ Nc
        vals, vv = np.linalg.eigh(C)
        tr = float(vals.sum())
        cyl_res = float(vals[0] / tr) if tr > 1e-12 else 1.0
        axis = vv[:, 0]
        dotm = abs(float(nm @ axis))

        u = np.cross(axis, [1.0, 0, 0] if abs(axis[0]) < 0.9 else [0, 1.0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        phi = np.sort(np.arctan2(N @ v, N @ u))
        gaps = np.diff(np.r_[phi, phi[0] + 2 * math.pi])
        max_gap = float(gaps.max()) if len(gaps) else 2 * math.pi
        coverage = 2 * math.pi - max_gap
        closed = max_gap <= 1.6 * max_t + 1e-6

        Lv = pa[lo_ord[lstart[r]:lend[r]]]
        vm = Lv.mean(0)
        dv = Lv - vm
        ax_proj = dv @ axis
        radial = np.linalg.norm(dv - ax_proj[:, None] * axis, axis=1)
        geo_r = float(radial.mean())
        ax_ext = float(ax_proj.max() - ax_proj.min())
        soft_frac = rsoft[r] / max(rtot[r], 1e-30) if rtot[r] > 0 else 1.0

        sweep = math.degrees(coverage) if cyl_res < 0.02 else None
        Fs = np.sort(F)

        if cyl_res < 0.02 and dotm < 0.2 and (closed or coverage >= math.radians(170)):
            rad = geo_r if closed else radius_e
            kind = BOSS if cvx_frac >= 0.5 else HOLE
            feats.append(Feature(kind, Fs, rad, vm if closed else ctr, axis, sweep, cvx_frac >= 0.5, At))
        elif cyl_res < 0.02 and 0.2 <= dotm < 0.97 and closed and ax_ext < 0.6 * geo_r:
            feats.append(Feature(CHAMFER, Fs, ax_ext, vm, axis, sweep, cvx_frac >= 0.5, At))
        elif radius_e <= fmax_r and soft_frac >= 0.3:
            feats.append(Feature(FILLET, Fs, radius_e, ctr, axis if cyl_res < 0.02 else None,
                            sweep, cvx_frac >= 0.5, At))
        else:
            feats.append(Feature(CURVED, Fs, radius_e, ctr, None, sweep, cvx_frac >= 0.5, At))


    # --- unir fillets vecinos tangentes (cadenas / redes de redondeo)
    ffeat = np.full(P, -1, np.int64)
    for i, f in enumerate(feats):
        ffeat[f.faces] = i
    is_fil = np.array([f.kind == FILLET for f in feats] + [False], bool)
    rad = np.array([f.radius for f in feats] + [0.0])
    m = (~isflat) & (ang < sharp)
    a, b = ffeat[f1[m]], ffeat[f2[m]]
    sel = (a != b) & is_fil[a] & is_fil[b]
    a, b = a[sel], b[sel]
    if len(a):
        rr = np.maximum(rad[a], rad[b]) / np.maximum(np.minimum(rad[a], rad[b]), 1e-30)
        a, b = a[rr <= 2.2], b[rr <= 2.2]
    if len(a):
        lab = components(len(feats), a, b)
        groups = {}
        for i, f in enumerate(feats):
            groups.setdefault(int(lab[i]) if f.kind == FILLET else -1 - i, []).append(f)
        merged = []
        for g in groups.values():
            if len(g) == 1:
                merged.append(g[0])
                continue
            Fs = np.sort(np.concatenate([x.faces for x in g]))
            At = sum(x.area for x in g)
            big = max(g, key=lambda x: x.area)
            ctr = sum(x.center * x.area for x in g) / max(At, 1e-30)
            merged.append(Feature(FILLET, Fs, big.radius, ctr, None, None, big.convex, At))
        feats = merged

    feats.sort(key=lambda f: (KINDS.index(f.kind), -f.center[2], f.center[0], f.center[1]))
    for f in feats:
        res.add(f)

    # --- triángulos por tipo (para el overlay)
    if tris is not None and tri_poly is not None and len(tris):
        tris = np.asarray(tris, dtype=np.int64).reshape(-1, 3)
        tri_poly = np.asarray(tri_poly, dtype=np.int64)
        ff = res.face_feature[tri_poly]
        eps = diag * 2e-4
        for kind in KINDS:
            ids = res.by_kind[kind]
            if not ids:
                continue
            m = np.isin(ff, ids)
            if not m.any():
                continue
            tp = tris[m]
            off = nrm[tri_poly[m]] * eps
            pos = V[tp] + off[:, None, :]
            res.tri_pos[kind] = pos.reshape(-1, 3).astype(np.float32)
    return res


def similar(res, face_ids, tol):
    """Rasgos del mismo tipo y radio parecido a los que tocan las caras dadas."""
    fids = np.unique(res.face_feature[np.asarray(face_ids, dtype=np.int64)])
    fids = fids[fids >= 0]
    out = set()
    for i in fids:
        f0 = res.features[i]
        for j in res.by_kind[f0.kind]:
            f = res.features[j]
            r0 = max(abs(f0.radius), 1e-12)
            if f0.kind == PLANAR:
                if f.axis is not None and f0.axis is not None and abs(float(f.axis @ f0.axis)) > 0.999:
                    out.add(j)
            elif abs(f.radius - f0.radius) <= tol * r0:
                out.add(j)
    return sorted(out)
