# Pip v2.4 (tap reactions, 3D thought props, better tongue) - sculpted from smooth maths shapes to match the Gemini / Meshy reference.
# Run inside Blender (Scripting > Python Console):
#   exec(open(r"C:\Users\Tony_\Documents\Pip3D\build_pip_v2_4.py", encoding="utf-8").read())
# Writes pip_v2_4.blend, pip_v2_4.glb, meadow.glb, props.glb and preview_v2_4_*.png. Never touches the earlier versions.
import bpy, math, os, traceback
import numpy as np
from mathutils import Vector, Matrix

OUT = os.environ.get("PIP_OUT") or r"C:\Users\Tony_\Documents\Pip3D"
LOG = os.path.join(OUT, "log_v2_4.txt")
_lines = []
def log(*a):
    _lines.append(" ".join(str(x) for x in a))
    with open(LOG, "w", encoding="utf-8") as f: f.write("\n".join(_lines))

# ------------------------------------------------------------------ shape maths (signed distance, P is an N x 3 array)
A = lambda *v: np.array(v, dtype=float)
def ell(P, c, r):
    q = (P - A(*c)); r = A(*r)
    k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1)
    return np.where(k1 < 1e-9, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
def cap(P, a, b, ra, rb):                       # tapered capsule
    a, b = A(*a), A(*b); ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k): return -smin(-a, -b, k)
def path(P, pts, rad, k=0.0):
    d = None
    for i in range(len(pts) - 1):
        e = cap(P, pts[i], pts[i + 1], rad[i], rad[i + 1])
        d = e if d is None else (smin(d, e, k) if k else np.minimum(d, e))
    return d
def catmull(pts, n):
    p = np.array(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p[i] + (p[i+1] - p[i-1]) * t + (2*p[i-1] - 5*p[i] + 4*p[i+1] - p[i+2]) * t*t + (3*p[i] - p[i-1] - 3*p[i+1] + p[i+2]) * t**3))
    out.append(p[-2]); return np.array(out)
def mirror(P):                                   # work on one side only
    Q = P.copy(); Q[:, 0] = np.abs(Q[:, 0]); return Q

def head_core(P):
    Q = mirror(P)
    d = ell(Q, (0, 0.045, 1.450), (0.640, 0.565, 0.530))                                 # big round skull
    d = smin(d, ell(Q, (0, -0.005, 1.225), (0.655, 0.525, 0.345)), 0.20)                 # chubby cheeks and a full round jaw
    d = smin(d, ell(Q, (0, -0.475, 1.125), (0.155, 0.150, 0.095)), 0.13)                 # short puffy snout
    return d
TUFTS = [((0.40, 0.00, 1.345), (0.748, 0.03, 1.385), 0.165),
         ((0.42, 0.00, 1.235), (0.760, 0.03, 1.255), 0.140),
         ((0.42, 0.00, 1.135), (0.712, 0.03, 1.132), 0.120)]
def head_sdf(P):
    Q = mirror(P); d = head_core(P)
    t = None
    for a, b, r in TUFTS:
        e = cap(Q, a, b, r, 0.020); t = e if t is None else smin(t, e, 0.012)
    return smin(d, t, 0.06)

# ears live in their own space: origin at the base centre, +z to the tip, -y is the front
EARZ = np.linspace(-.05, .50, 12); EARR = .262 * (1 - ((EARZ + .05) / .60) ** 1.75) ** .95
def ear_out(P):
    Q = P * A(1, 1.45, 1)
    return path(Q, [(0, 0, z) for z in EARZ], EARR, 0.02) / 1.45
def ear_cav(P):
    Q = (P - A(0, -0.145, 0.0)) * A(1, 1.15, 1)
    return path(Q, [(0, 0, z) for z in EARZ[1:10]], EARR[1:10] * .80 - .012, 0.02) / 1.15
def ear_sdf(P): return smax(ear_out(P), -ear_cav(P), 0.035)

def body_sdf(P):
    Q = mirror(P)
    d = cap(Q, (0, 0.03, 0.92), (0, 0.0, 0.60), 0.20, 0.27)
    d = smin(d, ell(Q, (0, -0.02, 0.50), (0.335, 0.30, 0.27)), 0.14)
    d = smin(d, cap(Q, (0.150, 0.02, 0.37), (0.155, 0.02, 0.33), 0.155, 0.140), 0.06)      # hips
    return d
def leg_sdf(P):                                  # right-hand side (+x); the left is mirrored
    d = cap(P, (0.165, 0.02, 0.35), (0.170, 0.02, 0.12), 0.148, 0.118)
    d = smin(d, ell(P, (0.175, -0.035, 0.070), (0.128, 0.150, 0.080)), 0.05)
    t = None
    for tx, ty, tr in ((-.074, -.150, .056), (0, -.172, .062), (.074, -.150, .056)):
        e = ell(P, (.175 + tx, ty, .060), (tr * .90, tr * 1.20, tr)); t = e if t is None else smin(t, e, .010)
    return smax(smin(d, t, 0.035), -P[:, 2], 0.02)
ARM = catmull([(0.185, 0.0, 0.840), (0.285, 0.0, 0.755), (0.365, -0.015, 0.635), (0.415, -0.040, 0.500), (0.435, -0.065, 0.385)], 6)
ARMR = np.interp(np.linspace(0, 1, len(ARM)), [0, .25, .5, .75, .9, 1], [.088, .085, .079, .076, .083, .086])
HC = A(.437, -.070, .405); HU = A(.60, .80, 0); HN = A(.80, -.60, 0)      # palm centre, direction across the fingers, back of the hand
def arm_sdf(P):                                  # one continuous curve, so there is no pinch at the elbow
    d = path(P, ARM, ARMR, 0.01)
    d = smin(d, cap(P, tuple(HC - HU * .02), tuple(HC + HU * .02), .074, .074), .04); t = None
    for o_, z_, r_ in ((-.048, .335, .0345), (0, .322, .0365), (.048, .337, .0335)):
        e = cap(P, tuple(HC + HU * o_ * .8), tuple(A(HC[0], HC[1], z_) + HU * o_ + HN * .004), .036, r_); t = e if t is None else smin(t, e, .008)
    d = smin(d, t, .022)
    return smin(d, cap(P, tuple(HC - HU * .050 + HN * .01), tuple(A(HC[0], HC[1], .368) - HU * .098 + HN * .022), .034, .027), .018)
TAILP = [(0, 0.20, 0.36), (-0.05, 0.40, 0.31), (-0.16, 0.60, 0.36), (-0.28, 0.72, 0.54), (-0.37, 0.76, 0.72), (-0.50, 0.80, 0.83), (-0.62, 0.84, 0.86)]
TAIL = catmull(TAILP, 5)
TAILR = np.interp(np.linspace(0, 1, len(TAIL)), [0, .17, .34, .5, .67, .83, 1], [.06, .10, .185, .225, .185, .085, .012])
def tail_sdf(P): return path(P, TAIL, TAILR, 0.02)

# ------------------------------------------------------------------ surface builder
def grad(f, P, e=1e-3):
    g = np.stack([f(P + A(*(e * (i == j) for j in range(3)))) - f(P - A(*(e * (i == j) for j in range(3)))) for i in range(3)], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
def project(f, P, n=4):
    for _ in range(n): P = P - 0.9 * np.clip(f(P), -.012, .012)[:, None] * grad(f, P)
    return P
def surface(f, lo, hi, h):
    """Surface nets: even quads over the zero level of f, snapped to the true surface. Returns verts, tris."""
    lo, hi = A(*lo), A(*hi); n = np.ceil((hi - lo) / h).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing="ij"), -1)
    D = f(G.reshape(-1, 3)).reshape(n); S = D < 0
    acc = np.zeros((*(n - 1), 3)); cnt = np.zeros(n - 1)
    off = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    cut = lambda a, o: a[tuple(slice(o[i], n[i] - 1 + o[i]) for i in range(3))]
    for a in off:
        for ax in range(3):
            if a[ax]: continue
            b = tuple(a[i] + (i == ax) for i in range(3))
            da, db = cut(D, a), cut(D, b); m = (da < 0) != (db < 0)
            t = np.where(m, da / np.where(m, da - db, 1), 0)
            pa = np.stack([cut(G[..., i], a) for i in range(3)], -1); pa[..., ax] += t * h
            acc += pa * m[..., None]; cnt += m
    act = cnt > 0; idx = -np.ones(n - 1, int); idx[act] = np.arange(act.sum())
    V = acc[act] / cnt[act][:, None]; quads = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[ax] = slice(0, -1); s1[ax] = slice(1, None)
        I = np.argwhere(S[tuple(s0)] != S[tuple(s1)])
        I = I[(I[:, u] > 0) & (I[:, w] > 0) & (I[:, u] < n[u] - 1) & (I[:, w] < n[w] - 1)]
        eu, ew = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[w]
        g = lambda J: idx[J[:, 0], J[:, 1], J[:, 2]]
        q = np.stack([g(I - eu - ew), g(I - ew), g(I), g(I - eu)], 1)
        flip = ~S[I[:, 0], I[:, 1], I[:, 2]]; q[flip] = q[flip][:, ::-1]; quads.append(q)
    Q = np.vstack(quads); V = project(f, V)
    d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1); d2 = np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1); s = d1 <= d2
    T = np.vstack([Q[s][:, [0, 1, 2]], Q[s][:, [0, 2, 3]], Q[~s][:, [0, 1, 3]], Q[~s][:, [1, 2, 3]]])
    return V, T
def paint(V, T, M, field, mat, f, only=None):
    """Cut the mesh along field = 0 so the colour edge is a clean line, then give the positive side 'mat'."""
    F = field(V); eps = 2e-3
    near = np.abs(F) < eps; F = np.where(near, 0.0, F)
    V = list(V); F = list(F); cache = {}; nt, nm = [], []
    def mid(i, j):
        k = (min(i, j), max(i, j))
        if k not in cache:
            a, b = V[k[0]], V[k[1]]; fa = F[k[0]]; lo, hi = 0.0, 1.0
            for _ in range(14):
                m = (lo + hi) / 2; fm = field((a + (b - a) * m)[None])[0]
                if (fm < 0) == (fa < 0): lo = m
                else: hi = m
            V.append(project(f, (a + (b - a) * np.clip(lo, .04, .96))[None], 2)[0]); F.append(0.0); cache[k] = len(V) - 1
        return cache[k]
    for t, m in zip(T, M):
        s = [np.sign(F[i]) for i in t]
        if only is not None and m not in only: nt.append(tuple(t)); nm.append(m); continue
        if not (1 in s and -1 in s): nt.append(tuple(t)); nm.append(mat if sum(s) > 0 else m); continue
        poly = {1: [], -1: []}
        for a in range(3):
            i, j = t[a], t[(a + 1) % 3]
            for sg in (1, -1):
                if s[a] in (sg, 0): poly[sg].append(i)
            if s[a] * s[(a + 1) % 3] < 0:
                k = mid(i, j); poly[1].append(k); poly[-1].append(k)
        for sg, p in poly.items():
            for a in range(1, len(p) - 1): nt.append((p[0], p[a], p[a + 1])); nm.append(mat if sg > 0 else m)
    return np.array(V), np.array(nt), nm

def main():
    log("Blender", bpy.app.version_string)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.actions, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for b in list(blk): blk.remove(b)
    mats = {}
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    for name, hexc, rough in (("fur", "F08942", .7), ("fur_light", "FFF1DC", .75), ("fur_dark", "6B4131", .7), ("paw_line", "3A2018", .8), ("tail_tip", "FFF1DC", .75), ("mouth_in", "7A2E2E", .6), ("tongue", "FF8A8A", .5), ("tear", "6FD0F0", .1), ("leaf", "7CCB6B", .7), ("cloud", "FFFFFF", .9), ("cloud_grey", "93A9C4", .9), ("apple", "F0524F", .25), ("apple_flesh", "FFF0CF", .7), ("stem", "7A5230", .8), ("water", "4FC3F0", .12), ("glass", "E3F6FC", .12), ("straw", "FF8F6B", .5), ("zed", "7B86F2", .4), ("heart", "FF6B81", .3), ("mark_spirit", "B8F3E6", .35), ("mark_mystic", "FFC94A", .35), ("ear_inner", "F3BFA8", .75),
                              ("eye", "2A1510", .15), ("eye_iris", "7A4022", .2), ("eye_rim", "FFF8EE", .4), ("shine", "FFFFFF", .15), ("blush", "FF9D92", .8), ("nose", "3A2019", .3),
                              ("grass", "8CC56A", .95), ("earth", "A8744C", .95), ("blade_a", "5FA64E", .9), ("blade_b", "A6D572", .9), ("petal", "FFF6EA", .8), ("petal_pink", "FFB3B8", .8), ("pollen", "FFC94A", .7), ("stone", "C9C6BC", .9),
                              ("gold", "FFC94A", .3), ("gem", "E8546B", .15), ("beanie", "4C8C69", .9), ("beanie_cuff", "3B7355", .9), ("glass_frame", "40291F", .35)):
        c = tuple(lin(int(hexc[i:i+2], 16) / 255) for i in (0, 2, 4))
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; m.diffuse_color = (*c, 1); mats[name] = m

    col = bpy.context.collection; update = bpy.context.view_layer.update
    def link(o, world=(0, 0, 0), parent=None, rot=(0, 0, 0)):
        col.objects.link(o); o.parent = parent; update()
        o.location = (parent.matrix_world.inverted() @ Vector(world)) if parent else Vector(world)
        o.rotation_euler = rot; update(); return o
    def empty(name, world, parent=None, rot=(0, 0, 0)):
        e = bpy.data.objects.new(name, None); e.empty_display_size = 0.1; return link(e, world, parent, rot)
    def mesh(name, V, T, M, origin=(0, 0, 0), parent=None, normals=None, rot=(0, 0, 0)):
        """V is in world space (or local when origin is 0 and a parent is given)."""
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in (np.asarray(V) - A(*origin))], [], [tuple(int(i) for i in t) for t in T])
        names = list(dict.fromkeys(M))
        for n in names: me.materials.append(mats[n])
        me.polygons.foreach_set("material_index", [names.index(n) for n in M]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
        if normals is not None: me.normals_split_custom_set_from_vertices([tuple(n) for n in normals])
        o = bpy.data.objects.new(name, me); link(o, origin, parent, rot); return o
    def sculpt(name, f, lo, hi, h, base, paints=(), origin=(0, 0, 0), parent=None, flip=False, local=False, target=0):
        V, T = surface(f, lo, hi, h)
        if target and len(T) > target:                 # thin out flat areas, keep detail on the points and rims
            me = bpy.data.meshes.new("tmp"); me.from_pydata(V.tolist(), [], T.tolist()); t = bpy.data.objects.new("tmp", me); col.objects.link(t)
            dm = t.modifiers.new("d", "DECIMATE"); dm.ratio = target / len(T); dm.use_collapse_triangulate = True
            ev = t.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles()
            V = np.array([v.co[:] for v in ev.vertices]); T = np.array([x.vertices[:] for x in ev.loop_triangles]); V = project(f, V, 3)
            bpy.data.objects.remove(t, do_unlink=True)
        for _ in range(8):
            a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; bad = (np.cross(b - a, c - a) * grad(f, (a + b + c) / 3)).sum(1) < 0
            if not bad.any(): break
            E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]])
            s_ = np.zeros_like(V); n_ = np.zeros(len(V)); np.add.at(s_, E[:, 0], V[E[:, 1]]); np.add.at(n_, E[:, 0], 1)
            i_ = np.unique(T[bad]); V[i_] = .5 * V[i_] + .5 * s_[i_] / n_[i_][:, None]
        E_ = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1); _, c_ = np.unique(E_, axis=0, return_counts=True)
        if (c_ == 1).any(): log("WARNING", name, "has a hole:", int((c_ == 1).sum()), "open edges")
        M = [base] * len(T)
        for field, m, only in paints: V, T, M = paint(V, T, M, field, m, f, only)
        a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ok = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9
        gn = np.cross(b - a, c - a); bad = (gn * grad(f, (a + b + c) / 3)).sum(1) < 0
        if (bad & ok).any(): log(name, "flipped faces:", int((bad & ok).sum()))
        T = T[ok]; M = [m for m, k in zip(M, ok) if k]; N = grad(f, V)
        if flip: V = V * A(-1, 1, 1); N = N * A(-1, 1, 1); T = T[:, ::-1]
        if local:
            o = mesh(name, V, T, M, (0, 0, 0), None, N); o.parent = parent; o.location = (0, 0, 0)
        else: o = mesh(name, V, T, M, origin, parent, N)
        log(name, len(T), "tris"); return o
    def ball(name, mat, world, scale, parent, normal=None, seg=20, rings=12, roll=0.0):
        """Ellipsoid; with 'normal' its local -y axis points out along that direction."""
        V, T = [], []
        for i in range(rings + 1):
            th = math.pi * i / rings
            for j in range(seg):
                ph = math.tau * j / seg; V.append((math.sin(th) * math.cos(ph) * scale[0], math.sin(th) * math.sin(ph) * scale[1], math.cos(th) * scale[2]))
        for i in range(rings):
            for j in range(seg):
                a, b = i * seg + j, i * seg + (j + 1) % seg; c, d = a + seg, b + seg
                if i > 0: T.append((a, c, b))
                if i < rings - 1: T.append((b, c, d))
        V = np.array(V); N = V / (A(*scale) ** 2); N /= np.linalg.norm(N, axis=1, keepdims=True)
        o = mesh(name, V, T, [mat] * len(T), (0, 0, 0), None, N); o.parent = parent; update()
        o.location = parent.matrix_world.inverted() @ Vector(world)
        if normal is not None:
            n = Vector(normal); z = Vector((0, 0, 1)); y = -n.normalized(); x = y.cross(z).normalized(); z = x.cross(y)
            R = Matrix((x, y, z)).transposed() @ Matrix.Rotation(roll, 3, 'Y')
            o.rotation_euler = (parent.matrix_world.to_3x3().inverted() @ R).to_euler()
        update(); return o
    def on_face(x, z, f=head_sdf, lift=0.0):
        """Point and outward direction where the face is hit at (x, z) looking from the front."""
        ys = np.linspace(-1.0, 0.3, 2600); d = f(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1))
        y = ys[np.argmax(d < 0)]; p = A(x, y, z); n = grad(f, p[None])[0]; return p + n * lift, n
    def tube(name, mat, pts, rad, parent, origin, seg=8):
        pts = np.array(pts); V, T = [], []
        for i, p in enumerate(pts):
            t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; t /= np.linalg.norm(t)
            n = grad(head_sdf, p[None])[0]; n = n - t * (n @ t); n /= np.linalg.norm(n); b = np.cross(t, n)
            k = min(i, len(pts) - 1 - i); r = rad * min(1, 0.45 + 0.3 * k)
            for j in range(seg): a = math.tau * j / seg; V.append(p + r * (math.cos(a) * n + math.sin(a) * b))
        for i in range(len(pts) - 1):
            for j in range(seg):
                a, b = i * seg + j, i * seg + (j + 1) % seg; T += [(a, b, a + seg), (b, b + seg, a + seg)]
        e = (len(pts) - 1) * seg
        for j in range(1, seg - 1): T += [(0, j + 1, j), (e, e + j, e + j + 1)]
        return mesh(name, V, T, [mat] * len(T), origin, parent)

    def crease(name, f, C, d0, d1, parent, origin, flip, rad=.0052, n=13):
        """A fine dark line on surface f, seen from the inside point C, sweeping from direction d0 to d1."""
        pts = []
        for t in np.linspace(0, 1, n):
            d = A(*d0) * math.cos(t * math.pi / 2) + A(*d1) * math.sin(t * math.pi / 2); d /= np.linalg.norm(d)
            m = np.linspace(.004, .30, 900); q = A(*C) + m[:, None] * d; k = np.argmax(f(q) > 0); pts.append(q[k])
        pts = np.array(pts); V, T = [], []
        for i, p in enumerate(pts):
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; t /= np.linalg.norm(t); g_ = grad(f, p[None], 6e-3)[0]; g_ = g_ - t * (g_ @ t); g_ /= np.linalg.norm(g_); b = np.cross(t, g_)
            k = min(i, n - 1 - i); q = rad * min(1, .25 + .30 * k)
            for j in range(6): a = math.tau * j / 6; V.append(p + q * (math.cos(a) * g_ + math.sin(a) * b))
        for i in range(n - 1):
            for j in range(6): a, b = i * 6 + j, i * 6 + (j + 1) % 6; T += [(a, b, a + 6), (b, b + 6, a + 6)]
        V = np.array(V)
        if flip: V = V * A(-1, 1, 1); T = [(a, c, b) for a, b, c in T]
        return mesh(name, V, T, ["paw_line"] * len(T), origin, parent)

    # ---------------------------------------------------------------- rig of empties (face looks toward -Y)
    root = empty("Pip", (0, 0, 0)); hips = empty("Hips", (0, 0, 0.30), root); head = empty("Head", (0, 0.03, 0.93), hips)
    tailP = empty("TailPivot", (0, 0.24, 0.36), hips)

    # ---------------------------------------------------------------- head: cream face with a clean edge, orange bridge running down to the nose
    FL = catmull([(0, 1.150), (.06, 1.175), (.13, 1.222), (.21, 1.232), (.30, 1.212), (.40, 1.215), (.50, 1.255), (.60, 1.310), (.78, 1.335)], 12)
    def face_line(P):
        x = np.abs(P[:, 0]); y = P[:, 1]
        z = np.interp(x, FL[:, 0], FL[:, 1])
        return z - P[:, 2] - 6 * np.maximum(0, y + 0.02) ** 1.5
    sculpt("HeadMesh", head_sdf, (-.8, -.8, .84), (.8, .7, 2.1), 0.024, "fur", [(face_line, "fur_light", None)], (0, 0.03, 0.93), head, target=6500)

    # ---------------------------------------------------------------- ears: thick, hollow, dark tips, cream fluff
    def tip(P): return P[:, 2] - 0.30 - 0.25 * np.abs(P[:, 0])
    for s, sx in (("L", -1), ("R", 1)):
        piv = empty(f"Ear{s}_Pivot", (sx * 0.415, 0.06, 1.745), head, (-0.05, sx * 0.34, sx * 0.20))
        sculpt(f"Ear_{s}", ear_sdf, (-.33, -.3, -.34), (.33, .3, .62), 0.017, "fur",
               [(tip, "fur_dark", None), (lambda P: 0.004 - ear_cav(P), "ear_inner", None)], parent=piv, local=True, target=1900)
        fl = None
        def fluff(P, sx=sx):
            X = P * A(-sx, 1, 1); d = None                # fluff sits on the inner side of each ear
            for a, b, r in (((.07, -.03, .02), (.035, -.10, .245), .060), ((.05, -.05, .02), (-.035, -.12, .175), .055), ((.03, -.05, -.02), (-.09, -.12, .10), .050)):
                e = cap(X, a, b, r, .018); d = e if d is None else smin(d, e, .015)
            return d
        sculpt(f"EarFluff_{s}", fluff, (-.2, -.22, -.1), (.2, .1, .32), 0.016, "fur_light", parent=piv, local=True, target=420)

    # ---------------------------------------------------------------- face
    BROW = {}
    for s, sx in (("L", -1), ("R", 1)):
        p, n = on_face(sx * 0.305, 1.330); n = n * A(1, 1, .45); n /= np.linalg.norm(n)
        rim = ball(f"EyeRim_{s}", "eye_rim", p - n * .010, (.1245, .022, .1425), head, n, 24, 12)
        eye = ball(f"Eye_{s}", "eye_iris", p - n * .004, (.113, .0285, .131), head, n, 24, 14)
        # iris glow and highlights ride on the eye, so they close with it
        for nm, m, cx, cz, rx, rz, lift in ((f"EyePupil_{s}", "eye", 0, .018, .088, .096, 1.03), (f"EyeShine_{s}", "shine", -.034, .056, .033, .037, 1.07), (f"EyeShine2_{s}", "shine", .038, -.050, .016, .017, 1.07)):
            V, T = [(cx, cz)], []                      # a disc laid on the curve of the eye
            for k in range(1, 6): V += [(cx + rx * k / 5 * math.cos(math.tau * q / 24), cz + rz * k / 5 * math.sin(math.tau * q / 24)) for q in range(24)]
            for q in range(24):
                q2 = (q + 1) % 24; T.append((0, 1 + q, 1 + q2))
                for k in range(4): a, b = 1 + k * 24 + q, 1 + k * 24 + q2; T += [(a, a + 24, b), (b, a + 24, b + 24)]
            V = np.array([(x, -.0285 * lift * math.sqrt(max(0, 1 - (x / .113) ** 2 - (z / .131) ** 2)) - .0006, z) for x, z in V])
            N = V / A(.113, .0285, .131) ** 2; N /= np.linalg.norm(N, axis=1, keepdims=True)
            o = mesh(nm, V, T, [m] * len(T), (0, 0, 0), None, N); o.parent = eye; o.location = (0, 0, 0)
        # real eyelids: two curved shells hugging the eye that swing shut; the upper one carries the lash line
        ls = bpy.data.objects.new(f"Lids_{s}", None); ls.empty_display_size = .05; col.objects.link(ls); ls.parent = head; ls.location = eye.location; ls.rotation_euler = eye.rotation_euler; ls.scale = (.1315, .0350, .1495)
        for nm, f0, f1, line in ((f"LidTop_{s}", -38, 112, 12), (f"LidLow_{s}", -192, -28, 0)):
            rows = ([f0, f0 + line / 2, f0 + line] if line else [f0]) + list(np.linspace(f0 + line, f1, 11)[1:]); na = 18; V, T, M = [], [], []
            for f_ in rows:
                for k in range(na + 1):
                    a_ = math.pi * k / na; V.append((math.cos(a_), -math.sin(a_) * math.cos(math.radians(f_)), math.sin(a_) * math.sin(math.radians(f_))))
            for q in range(len(rows) - 1):
                for k in range(na):
                    a, b = q * (na + 1) + k, q * (na + 1) + k + 1; m = "nose" if line and q < 2 else "fur"
                    if k > 0: T.append((a, a + na + 1, b) if k == na - 1 else (a, a + na + 1, b)); M.append(m)
                    if k < na - 1: T.append((b, a + na + 1, b + na + 1)); M.append(m)
            V = np.array(V); T = [t for t in T]
            g0 = np.cross(V[T[40][1]] - V[T[40][0]], V[T[40][2]] - V[T[40][0]]) @ V[T[40][0]]
            if g0 < 0: T = [(a, c, b) for a, b, c in T]
            update(); MW = np.array(ls.matrix_world); WP = V @ MW[:3, :3].T + MW[:3, 3]
            NL = grad(head_core, project(head_core, WP, 6)) @ MW[:3, :3]; NL /= np.linalg.norm(NL, axis=1, keepdims=True)   # borrow the face's own shading, so a shut lid blends in
            if line:
                TL = [t for t, m_ in zip(T, M) if m_ == "nose"]; lash = mesh(f"Lash_{s}", V * 1.004, TL, ["nose"] * len(TL), (0, 0, 0), None, NL)
                o = mesh(nm, V, T, ["fur"] * len(T), (0, 0, 0), None, NL); lash.parent = o
                am = np.linspace(math.radians(8), math.radians(172), 15); uv = np.stack([np.cos(am) * .80, 0 * am, -.10 + .50 * np.sin(am)], 1); uv[:, 1] = -np.sqrt(1 - uv[:, 0] ** 2 - uv[:, 2] ** 2)
                arc = tube(f"HappyArc_{s}", "nose", (uv * 1.10) @ MW[:3, :3].T + MW[:3, 3], .0135, head, tuple(MW[:3, 3]), 7)
            else: o = mesh(nm, V, T, M, (0, 0, 0), None, NL)
            o.parent = ls; o.rotation_euler = (math.radians(-135 if line else 60), 0, 0)
        for key, dz, dx, roll in (("raise", .032, 0, .10), ("worry", .016, -.010, .34), ("sad", .022, -.020, .55), ("rest", 0, 0, .10)):
            p, n = on_face(sx * (.305 + dx), 1.560 + dz)
            b_ = bpy.data.objects.get(f"Brow_{s}")
            if b_: bpy.data.objects.remove(b_, do_unlink=True)
            b_ = ball(f"Brow_{s}", "fur_light", p, (.074, .020, .027), head, n, 16, 8, roll=sx * roll); BROW[(s, key)] = (tuple(b_.location), tuple(b_.rotation_euler))
        p, n = on_face(sx * 0.470, 1.150); ball(f"Blush_{s}", "blush", p - n * .004, (.078, .013, .048), head, n, 18, 8)
    ny = on_face(0, 1.168)[0][1] + .004
    def nose(P):
        Q = mirror(P); d = ell(Q, (.030, ny, 1.186), (.052, .046, .036))              # two soft top corners...
        d = smin(d, ell(Q, (0, ny + .002, 1.160), (.040, .042, .036)), .045)            # ...melting into a rounded tip
        return d
    sculpt("Nose", nose, (-.14, ny - .11, 1.07), (.14, ny + .11, 1.28), 0.0135, "nose", (), (0, ny, 1.17), head, target=420)
    hp, hn = on_face(-.026, 1.203, nose); ball("NoseShine", "shine", hp - hn * .002, (.017, .004, .009), head, hn, 12, 6)
    tube("Philtrum", "nose", [on_face(0, z, lift=.0005)[0] for z in np.linspace(1.135, 1.086, 7)], .0080, head, (0, -.6, 1.1), 6)
    w = [(-.118, 1.100), (-.098, 1.075), (-.064, 1.059), (-.028, 1.066), (0, 1.088), (.028, 1.066), (.064, 1.059), (.098, 1.075), (.118, 1.100)]
    w = catmull([(x, 0, z) for x, z in w], 3)
    tube("Mouth", "nose", [on_face(q[0], q[2], lift=.001)[0] for q in w], .0095, head, (0, -.6, 1.06))

    def decal(name, mat, cx, cz, edge, lift=.003, rings=5, org=(0, -.6, 1.1)):
        """A flat shape laid on the face: 'edge' is a list of (x, z) going round the centre."""
        V = [on_face(cx, cz, head_core, lift)[0]]; T = []; m = len(edge)
        for k in range(1, rings + 1):
            for x, z in edge: V.append(on_face(cx + (x - cx) * k / rings, cz + (z - cz) * k / rings, head_core, lift)[0])
        for q in range(m):
            q2 = (q + 1) % m; T.append((0, 1 + q, 1 + q2))
            for k in range(rings - 1): a, b = 1 + k * m + q, 1 + k * m + q2; T += [(a, a + m, b), (b, a + m, b + m)]
        V = np.array(V); N = grad(head_core, V); a, b, c = V[T[0][0]], V[T[0][1]], V[T[0][2]]
        if np.cross(b - a, c - a) @ N[0] < 0: T = [(a, c, b) for a, b, c in T]
        return mesh(name, V, T, [mat] * len(T), org, head, N)
    def loop(name, edge, rad=.0075): return tube(name, "nose", [on_face(x, z, head_core, .002)[0] for x, z in list(edge) + [edge[0]]], rad, head, (0, -.6, 1.1), 6)
    def joined(name, objs):
        for o in bpy.data.objects: o.select_set(False)
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name; objs[0].data.name = name; return objs[0]
    circ = lambda cx, cz, rx, rz, m=24: [(cx + rx * math.cos(math.tau * q / m), cz + rz * math.sin(math.tau * q / m)) for q in range(m)]
    # big open laugh
    W = .118; top = [(x, 1.090 + .016 * (x / W) ** 2) for x in np.linspace(W, -W, 11)]; bot = [(-W * math.cos(a), 1.106 - .118 * math.sin(a) ** .8) for a in np.linspace(0, math.pi, 17)[1:-1]]
    joined("Mouth_big", [decal("mb", "mouth_in", 0, 1.055, top + bot), decal("mt", "tongue", 0, 1.016, circ(0, 1.016, .058, .0235), .0065, 4), loop("ml", top + bot)])
    # small round "oh"
    oh = circ(0, 1.064, .041, .046); joined("Mouth_oh", [decal("ob", "mouth_in", 0, 1.064, oh, .003, 4), decal("ot", "tongue", 0, 1.043, circ(0, 1.043, .024, .016, 14), .0065, 3), loop("ol", oh, .0070)])
    # panting: a small open mouth with the tongue rolling out over the lip
    W2 = .088; t2 = [(x, 1.088 + .012 * (x / W2) ** 2) for x in np.linspace(W2, -W2, 9)]; b2 = [(-W2 * math.cos(a), 1.100 - .078 * math.sin(a) ** .8) for a in np.linspace(0, math.pi, 15)[1:-1]]
    joined("Mouth_pant", [decal("pb", "mouth_in", 0, 1.062, t2 + b2), loop("pl", t2 + b2)])
    ty = on_face(0, 1.060, head_core)[0][1]
    TP = catmull([(0, ty + .035, 1.062), (0, ty - .006, 1.058), (0, ty - .030, 1.030), (0, ty - .032, .990), (0, ty - .022, .955)], 5); TR = np.interp(np.linspace(0, 1, len(TP)), [0, .5, .8, 1], [.0165, .0185, .0195, .0165])
    def tongue(P):
        Q = P * A(.38, 1, 1); d = path(Q, TP, TR, .006)
        return smax(d, -cap(P, (0, ty - .052, 1.040), (0, ty - .054, .972), .0065, .003), .008)      # soft crease down the middle
    sculpt("Tongue", tongue, (-.09, ty - .09, .90), (.09, ty + .08, 1.11), 0.0085, "tongue", (), (0, ty, 1.060), head, target=620)
    # frown
    joined("Mouth_frown", [tube("fr", "nose", catmull([tuple(on_face(x, z, head_core, .001)[0]) for x, z in ((-.088, 1.042), (-.052, 1.080), (0, 1.095), (.052, 1.080), (.088, 1.042))], 4), .0095, head, (0, -.6, 1.06))])
    # tear
    TEAR = [tuple(head.matrix_world.inverted() @ Vector(on_face(-.335, z, head_core, .010)[0])) for z in (1.190, 1.120, 1.045)]
    tear = ball("Tear", "tear", on_face(-.335, 1.19, head_core, .010)[0], (.026, .017, .038), head, on_face(-.335, 1.15, head_core)[1], 12, 8)
    # forehead marks for the two magic stages
    def star(cz, R1, R0, pts): return [((R1 if q % 2 == 0 else R0) * math.sin(math.pi * q / pts), cz + (R1 if q % 2 == 0 else R0) * math.cos(math.pi * q / pts)) for q in range(2 * pts)]
    decal("Mark_spirit", "mark_spirit", 0, 1.645, star(1.645, .092, .024, 4), .005, 4, (0, -.5, 1.645)); decal("Mark_mystic", "mark_mystic", 0, 1.645, star(1.645, .078, .036, 5), .005, 4, (0, -.5, 1.645))
    # little sprout for the Kit
    def sprout(P):
        d = path(P, [(0, .02, 1.95), (.004, .018, 2.03), (0, .015, 2.085)], [.013, .012, .011], .01); Q = mirror(P)
        c, s_ = math.cos(.75), math.sin(.75); q = Q - A(.070, .015, 2.135); u = q[:, 0] * c + q[:, 2] * s_; v = -q[:, 0] * s_ + q[:, 2] * c
        leaf = ell(np.stack([u, q[:, 1], v], 1), (0, 0, 0), (.090, .018, .048)); return smin(d, leaf, .02)
    sculpt("Sprout", sprout, (-.2, -.06, 1.92), (.2, .1, 2.28), 0.0125, "leaf", (), (0, .02, 1.96), head, target=700)

    # ---------------------------------------------------------------- body, arms, tail
    def belly(P):
        zc = .535; rz = np.where(P[:, 2] > zc, .42, .285)
        return np.where(P[:, 1] < 0.02, 1 - (P[:, 0] / .225) ** 2 - ((P[:, 2] - zc) / rz) ** 2, -1.0) * .1
    sculpt("Body", body_sdf, (-.45, -.42, -.05), (.45, .42, 1.15), 0.030, "fur", [(belly, "fur_light", None)], (0, 0, .30), hips, target=2600)
    for s, sx in (("L", -1), ("R", 1)):
        lp = empty(f"Leg{s}_Pivot", (sx * .165, .02, .33), hips)
        sculpt(f"Leg_{s}", leg_sdf, (0, -.3, -.05), (.36, .24, .55), 0.021, "fur", [(lambda P: .165 - P[:, 2], "fur_dark", None)], (sx * .165, .02, .33), lp, flip=sx < 0, target=1500)
        for k, tx in enumerate((-.038, .038)): crease(f"ToeLine_{s}{k}", leg_sdf, (.175 + tx, -.075, .045), (0, -.45, 1), (0, -1, -.12), lp, (sx * .165, .02, .33), sx < 0)
    hand = lambda P: .490 + .35 * (P[:, 0] - .42) - P[:, 2]
    for s, sx in (("L", -1), ("R", 1)):
        sh = empty(f"Arm{s}_Pivot", (sx * .215, 0, .83), hips)
        sculpt(f"Arm_{s}", arm_sdf, (.08, -.24, .235), (.6, .15, 1.0), 0.0175, "fur", [(hand, "fur_dark", None)], (sx * .215, 0, .83), sh, flip=sx < 0, target=1500)
        for k, o_ in enumerate((-.0245, .0245)): crease(f"FingerLine_{s}{k}", arm_sdf, tuple(A(HC[0], HC[1], .375) + HU * o_), tuple(HN + A(0, 0, .35)), tuple(HN * .55 + A(0, 0, -1)), sh, (sx * .215, 0, .83), sx < 0)
    TF = catmull(TAILP, 60); TS = np.linspace(0, 1, len(TF))
    def tailtip(P):
        d = np.linalg.norm(P[:, None] - TF[None], axis=2); i = np.clip(d.argmin(1), 1, len(TF) - 2); t = TF[i + 1] - TF[i - 1]; t /= np.linalg.norm(t, axis=1, keepdims=True)
        q = P - TF[i]; u = TS[i] + (q * t).sum(1) / np.linalg.norm(TF[i + 1] - TF[i - 1], axis=1) * (TS[i + 1] - TS[i - 1])
        e1 = A(.53, -.85, 0); e1 = e1 - t * (t @ e1)[:, None]; e1 /= np.linalg.norm(e1, axis=1, keepdims=True); e2 = np.cross(t, e1)
        zig = np.abs((np.arctan2((q * e2).sum(1), (q * e1).sum(1)) / math.tau * 5) % 1 - .5) * 2
        return (u - (.60 + .11 * zig)) * .8
    sculpt("Tail", tail_sdf, (-.75, .05, 0), (.25, 1.1, 1.0), 0.026, "fur", [(tailtip, "tail_tip", None)], (0, .24, .36), tailP, target=2000)
    tailP2 = empty("Tail2Pivot", (0, 0.24, 0.36), hips)      # the Mystic Fox's second tail
    sculpt("Tail2", tail_sdf, (-.75, .05, 0), (.25, 1.1, 1.0), 0.026, "fur", [(tailtip, "tail_tip", None)], (0, .24, .36), tailP2, flip=True, target=2000)

    # ---------------------------------------------------------------- accessories (one object each; the page shows/hides them by name)
    O = (0, .03, .93)
    def crown(P):
        q = P - A(0, .03, 1.975); q = q @ np.array(Matrix.Rotation(-.06, 3, 'X')).T; r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 0], -q[:, 1])
        flare = .215 + .18 * np.maximum(q[:, 2], 0); wall = np.abs(r - flare) - .016
        top = .085 + .125 * (np.abs((a / math.tau * 5) % 1 - .5) * 2) ** 1.0
        d = smax(smax(wall, (q[:, 2] - top) * .6, .02), -.09 - q[:, 2], .02)
        for k in range(5):
            t = math.tau * k / 5; d = smin(d, np.linalg.norm(q - A(.258 * math.sin(t), -.258 * math.cos(t), .215), axis=1) - .032, .02)
        return d
    cr = sculpt("hat_crown", crown, (-.36, -.36, 1.84), (.36, .42, 2.28), 0.0135, "gold", (), O, head, target=2600)
    g = ball("gem", "gem", (0, -.215, 1.975), (.038, .022, .044), head, (0, -1, 0), 12, 8)
    def skull(P): return ell(mirror(P), (0, .045, 1.45), (.640, .565, .530))
    cut_z = lambda P: 1.685 - .10 * (P[:, 1] - .05) - P[:, 2]
    def beanie(P):
        s = skull(P); d = smax(s - .035, cut_z(P), .01)
        cuff = np.hypot(s - .030, cut_z(P) + .045); cuff = smax(np.abs(s - .035) - .030, np.abs(cut_z(P) + .045) - .055, .04)
        return smin(smin(d, cuff, .012), np.linalg.norm(P - A(0, .06, 2.10), axis=1) - .095, .02)
    be = sculpt("hat_beanie", beanie, (-.80, -.70, 1.5), (.80, .78, 2.25), 0.021, "beanie",
                [(lambda P: .105 + cut_z(P), "beanie_cuff", None), (lambda P: .10 - np.linalg.norm(P - A(0, .06, 2.10), axis=1), "fur_light", None)], O, head, target=3800)
    EP = {sx: on_face(sx * .305, 1.330) for sx in (-1, 1)}
    def glasses(P):
        Q = mirror(P); c, n = EP[1]; n = n * A(.8, 1, .2); n /= np.linalg.norm(n); c = c + n * .055
        q = Q - c; h = q @ n; r = np.linalg.norm(q - h[:, None] * n, axis=1)
        d = np.hypot(r - .168, h) - .0165
        d = smin(d, path(Q, [(0, c[1] - .035, 1.375), (.07, c[1] - .030, 1.37), (.125, c[1] - .01, 1.36)], [.013] * 3), .012)
        sd = c + np.cross(n, A(0, 0, 1)) * -.168
        return smin(d, path(Q, [tuple(sd), (.60, -.25, 1.385), (.67, -.02, 1.43)], [.013] * 3), .012)
    gl = sculpt("glasses_round_L", glasses, (-.78, -.76, 1.1), (.78, .1, 1.6), 0.0105, "glass_frame", (), O, head, target=2200)
    for o in bpy.data.objects: o.select_set(False)
    bpy.context.view_layer.objects.active = cr; cr.select_set(True); g.select_set(True); bpy.ops.object.join()
    acc = [cr, be, gl]
    for a in acc: a.hide_render = True
    update(); tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o not in acc); log("Pip without accessories:", tris, "tris")

    # ---------------------------------------------------------------- meadow: a small round field, exported on its own so the fox stays reusable
    field = empty("Meadow", (0, 0, 0)); FR = 1.20
    def island(P):
        r_, a = np.hypot(P[:, 0], P[:, 1] - .12), np.arctan2(P[:, 1] - .12, P[:, 0])
        rad = FR + .018 * np.sin(5 * a) + .014 * np.sin(8 * a + 1) - .55 * np.maximum(0, -P[:, 2] - .10)
        q0, q1 = r_ - rad + .07, np.abs(P[:, 2] + .13) - .13 + .07
        return np.minimum(np.maximum(q0, q1), 0) + np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) - .07
    def soil(P):
        a = np.arctan2(P[:, 1] - .12, P[:, 0]); return -.105 - .022 * np.sin(13 * a) - .014 * np.sin(21 * a + 2) - P[:, 2]
    sculpt("Ground", island, (-1.4, -1.28, -.34), (1.4, 1.52, .08), 0.040, "grass", [(soil, "earth", None)], parent=field, target=3600)
    rng = np.random.default_rng(7)
    def clump(i, x, y, n, size):
        V, T, M, N = [], [], [], []
        for k in range(n):
            a = rng.uniform(0, math.tau); h = size * rng.uniform(.6, 1.1); w = size * .13; lean = size * rng.uniform(.18, .55)
            base = A(math.cos(a), math.sin(a), 0) * size * .20 * math.sqrt(rng.uniform(0, 1)); out = A(math.cos(a), math.sin(a), 0); side = A(-out[1], out[0], 0); m = "blade_a" if rng.uniform() < .6 else "blade_b"; o0 = len(V)
            for q in range(5):
                t = q / 4; c = base + out * lean * t * t + A(0, 0, h * t - .015); ww = w * (1 - t ** 1.6) + .002
                for d_, nn in ((side * ww, side), (out * ww * .5, out), (-side * ww, -side), (-out * ww * .5, -out)): V.append(c + d_); N.append(nn * .8 + A(0, 0, .6))
            for q in range(4):
                for e in range(4): a0, b0 = o0 + q * 4 + e, o0 + q * 4 + (e + 1) % 4; T += [(a0, a0 + 4, b0), (b0, a0 + 4, b0 + 4)]; M += [m, m]
        N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True); g_ = mesh(f"Grass_{i}", V, T, M, (0, 0, 0), None, N); g_.parent = field; g_.location = (x, y, 0)
    for i, (x, y, n, z) in enumerate([(-.80, -.42, 9, .20), (.86, -.22, 10, .22), (.62, .66, 11, .27), (-.62, .98, 10, .26), (.10, 1.08, 9, .24), (.42, -.78, 7, .15), (-.34, -.82, 6, .14), (1.02, .30, 7, .17)]): clump(i, x, y, n, z)
    for i, (x, y, h, pm) in enumerate([(.72, -.48, .15, "petal"), (-.94, -.16, .17, "petal_pink"), (.90, .52, .24, "petal"), (-.20, 1.14, .26, "petal_pink"), (-.56, -.66, .11, "petal")]):
        fl_ = empty(f"Flower_{i}", (x, y, 0), field); ball(f"Stem_{i}", "blade_a", (x, y, h / 2), (.009, .009, h / 2), fl_, None, 6, 6)
        for k in range(5):
            a = math.tau * k / 5; ball(f"Petal_{i}{k}", pm, (x + .030 * math.cos(a), y - .012, h + .030 * math.sin(a)), (.023, .010, .023), fl_, None, 8, 6)
        ball(f"Pollen_{i}", "pollen", (x, y - .018, h), (.017, .012, .017), fl_, None, 8, 6)
    for i, (x, y, q) in enumerate([(-.98, .36, .085), (-.88, .46, .055), (.20, -.96, .045)]): ball(f"Stone_{i}", "stone", (x, y, q * .25), (q, q * .85, q * .6), field, None, 12, 8, 0)
    log("meadow:", sum(len(o.data.polygons) for o in field.children_recursive if o.type == 'MESH'), "tris")

    for s in "LR":                                   # slightly bigger eyes
        for n in ("Eye", "EyeRim", "Lids"): o = bpy.data.objects[f"{n}_{s}"]; o.scale = tuple(v * 1.07 for v in o.scale)
    head.scale = (1.05,) * 3; head.location.z -= .010; update()

    # ---------------------------------------------------------------- thought props in Pip's own style, exported on their own (each built around its own centre)
    props = empty("Props", (0, 0, 0))
    def prop(name, f, lo, hi, h, base, paints=(), target=0):
        o = sculpt(name, f, lo, hi, h, base, paints, target=target); o.parent = props; o.location = (0, 0, 0); return o
    def puffs(P, L_):
        d = None
        for x, y, z, r_ in L_: e = np.linalg.norm((P - A(x, y, z)) * A(1, 1.25, 1), axis=1) / 1.25 - r_ / 1.25; d = e if d is None else smin(d, e, .016)
        return d
    prop("Bubble", lambda P: puffs(P, [(0, 0, 0, .235), (-.195, 0, .03, .155), (.195, 0, .04, .160), (-.10, 0, .135, .150), (.10, 0, .145, .155), (-.12, 0, -.125, .145), (.11, 0, -.125, .150)]), (-.42, -.28, -.34), (.42, .28, .36), .030, "cloud", target=1500)
    def apple(P):
        d = smin(ell(mirror(P), (.030, 0, .010), (.105, .105, .108)), ell(P, (0, 0, -.035), (.090, .088, .095)), .04)
        d = smax(d, -cap(P, (0, 0, .135), (0, 0, .20), .018, .06), .045); return smax(d, -np.linalg.norm(P - A(.165, -.035, .045), axis=1) + .070, .006)
    flesh = lambda P: .0735 - np.linalg.norm(P - A(.165, -.035, .045), axis=1)
    def leafy(P):
        c, s__ = math.cos(.6), math.sin(.6); q = P - A(.052, 0, .165); u = q[:, 0] * c + q[:, 2] * s__; v = -q[:, 0] * s__ + q[:, 2] * c; return ell(np.stack([u, q[:, 1], v], 1), (0, 0, 0), (.058, .014, .028))
    a1 = prop("Icon_apple", apple, (-.17, -.16, -.17), (.17, .16, .15), .0125, "apple", [(flesh, "apple_flesh", None)], 1300)
    a2 = prop("stem_", lambda P: path(P, [(0, 0, .075), (.006, 0, .125), (.022, 0, .165)], [.011, .010, .012], .005), (-.05, -.05, .04), (.07, .05, .20), .009, "stem"); a3 = prop("leaf_", leafy, (-.04, -.04, .09), (.14, .04, .24), .009, "leaf")
    joined("Icon_apple", [a1, a2, a3])
    def cup(P, grow=0.0):
        r_ = np.hypot(P[:, 0], P[:, 1]); rad = .088 + .22 * (P[:, 2] + .13) * .5 + grow; d = smax((r_ - rad) * .97, np.abs(P[:, 2] + .005) - .135 - grow, .022); return d
    def glass(P):
        r_ = np.hypot(P[:, 0], P[:, 1]); return smax(cup(P), -smax((r_ - (.058 + .11 * (P[:, 2] + .13))) * .97, .055 - P[:, 2], .01), .008)
    g1 = prop("Icon_glass", glass, (-.16, -.16, -.17), (.16, .16, .17), .0085, "glass", [(lambda P: .062 - P[:, 2], "water", None)], 1500)
    g2 = prop("straw_", lambda P: path(P, [(-.030, 0, .03), (.045, -.01, .215), (.115, -.01, .245)], [.0135, .0135, .0135], .004), (-.07, -.05, .0), (.16, .05, .29), .010, "straw")
    joined("Icon_glass", [g1, g2])
    prop("Zed", lambda P: path(P, [(-.075, 0, .085), (.075, 0, .085), (-.075, 0, -.085), (.075, 0, -.085)], [.027] * 4, .012), (-.13, -.06, -.14), (.13, .06, .14), .014, "zed", target=420)
    prop("RainCloud", lambda P: smax(puffs(P, [(0, 0, .01, .165), (-.20, 0, -.01, .125), (.20, 0, -.01, .130), (-.105, 0, .115, .125), (.085, 0, .135, .145), (-.315, 0, -.045, .082), (.315, 0, -.045, .082)]), -.115 - P[:, 2], .04), (-.46, -.24, -.18), (.46, .24, .33), .026, "cloud_grey", target=1300)
    prop("Drop", lambda P: cap(P, (0, 0, -.012), (0, 0, .045), .022, .003), (-.05, -.05, -.06), (.05, .05, .08), .0105, "water")
    def heart(P):
        Q = mirror(P); return smin(cap(Q * A(1, 1.25, 1), (.048, 0, .035), (.004, 0, -.070), .058, .016) / 1.25, cap(Q * A(1, 1.25, 1), (.030, 0, .010), (.0, 0, -.055), .050, .018) / 1.25, .01)
    prop("Heart", heart, (-.15, -.09, -.13), (.15, .09, .13), .014, "heart", target=420)

    # ---------------------------------------------------------------- animation clips (one NLA track per clip)
    sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 73
    REST = {o.name: dict(location=tuple(o.location), rotation_euler=tuple(o.rotation_euler), scale=tuple(o.scale)) for o in bpy.data.objects}
    def clip(name, spec):
        for n, ch in spec.items():
            o = bpy.data.objects[n]; ad = o.animation_data_create(); act = bpy.data.actions.new(f"{name}_{n}"); ad.action = act
            for prop, keys in ch.items():
                for f, v in keys: setattr(o, prop, v); o.keyframe_insert(prop, frame=f)
            for prop, v in REST[n].items(): setattr(o, prop, v)
            tr = ad.nla_tracks.new(); tr.name = name; st = tr.strips.new(name, 1, act); st.name = name
            if getattr(act, "slots", None) and hasattr(st, "action_slot"): st.action_slot = act.slots[0]
            ad.action = None
    def R(n, x=0, y=0, z=0): r = REST[n]["rotation_euler"]; return (r[0] + x, r[1] + y, r[2] + z)
    def L(n, z): l = REST[n]["location"]; return (l[0], l[1], l[2] + z)
    E0 = (.001, .001, .001); E1 = (1, 1, 1)
    blink = lambda a, b: [(1, a), (48, a), (50, b), (53, b), (55, a), (73, a)]
    idle = {"Body": {"scale": [(1, E1), (37, (1.015, 1.02, 1.018)), (73, E1)]},
            "Head": {"location": [(1, L("Head", 0)), (39, L("Head", .016)), (73, L("Head", 0))], "rotation_euler": [(1, R("Head")), (37, R("Head", .02, .03, .02)), (73, R("Head"))]},
            "TailPivot": {"rotation_euler": [(1, R("TailPivot", 0, 0, -.14)), (19, R("TailPivot", .05, 0, .0)), (37, R("TailPivot", 0, 0, .14)), (55, R("TailPivot", .05, 0, 0)), (73, R("TailPivot", 0, 0, -.14))]},
            "ArmL_Pivot": {"rotation_euler": [(1, R("ArmL_Pivot")), (37, R("ArmL_Pivot", .05, .05)), (73, R("ArmL_Pivot"))]},
            "ArmR_Pivot": {"rotation_euler": [(1, R("ArmR_Pivot")), (37, R("ArmR_Pivot", .05, -.05)), (73, R("ArmR_Pivot"))]},
            "EarL_Pivot": {"rotation_euler": [(1, R("EarL_Pivot")), (20, R("EarL_Pivot")), (23, R("EarL_Pivot", .05, -.16)), (27, R("EarL_Pivot")), (73, R("EarL_Pivot"))]}}
    def RX(n, e):                                    # pose given as an absolute turn on top of the rest pose
        return R(n, *e)
    def three(n, a, b): return {"rotation_euler": [(1, RX(n, a)), (37, RX(n, b)), (73, RX(n, a))]}
    SIT = -.205
    idle["Hips"] = {"location": [(1, L("Hips", 0)), (37, L("Hips", .003)), (73, L("Hips", 0))]}
    idle["LegL_Pivot"] = three("LegL_Pivot", (0, 0, 0), (.006, 0, 0)); idle["LegR_Pivot"] = three("LegR_Pivot", (0, 0, 0), (.006, 0, 0))
    sleep = {"Hips": {"location": [(1, L("Hips", SIT)), (37, L("Hips", SIT + .003)), (73, L("Hips", SIT))]},
             "Body": {"scale": [(1, E1), (37, (1.03, 1.04, 1.03)), (73, E1)]},
             "Head": {"location": [(1, L("Head", -.035)), (37, L("Head", -.005)), (73, L("Head", -.035))], "rotation_euler": [(1, R("Head", .22, .12)), (37, R("Head", .17, .12)), (73, R("Head", .22, .12))]},
             "TailPivot": three("TailPivot", (0, .12, 1.05), (0, .14, 1.10)),
             "LegL_Pivot": three("LegL_Pivot", (-1.42, 0, -.56), (-1.40, 0, -.56)), "LegR_Pivot": three("LegR_Pivot", (-1.42, 0, .56), (-1.40, 0, .56)),
             "ArmL_Pivot": three("ArmL_Pivot", (-.74, -.04, .74), (-.78, -.03, .74)), "ArmR_Pivot": three("ArmR_Pivot", (-.74, .04, -.74), (-.78, .03, -.74)),
             "EarL_Pivot": three("EarL_Pivot", (.05, -.22, 0), (.05, -.17, 0)), "EarR_Pivot": three("EarR_Pivot", (.05, .22, 0), (.05, .17, 0))}
    for s in "LR":                                   # 0 = shut, 1 = open (rest pose)
        for n, op in (("LidTop", math.radians(-135)), ("LidLow", math.radians(60))):
            pose = lambda k, op=op: (op * k, 0, 0)
            idle[f"{n}_{s}"] = {"rotation_euler": [(1, pose(1)), (46, pose(1)), (50, pose(0)), (52, pose(0)), (57, pose(1)), (73, pose(1))]}
            sleep[f"{n}_{s}"] = {"rotation_euler": [(1, pose(0)), (37, pose(.03)), (73, pose(0))]}
    # ---- mood clips. Every held pose drifts a little, because the exporter drops channels that never change.
    def keys(n, prop, seq): return [(f, seq_) for f, seq_ in seq]
    def rot(n, *seq): return {"rotation_euler": [(f, R(n, *e)) for f, e in seq]}
    def hold(n, e, end, d=.012): return rot(n, (1, e), (1 + end // 2, (e[0] + d, e[1], e[2])), (1 + end, e))
    def lids(k_top, k_low, end, blink_at=None, tl=math.radians(-135), lo=math.radians(60)):
        """k = 1 open, 0 shut; a low lid below 0 rises over the eye for a happy squint."""
        out = {}
        for s in "LR":
            for n, op, k in ((f"LidTop_{s}", tl, k_top), (f"LidLow_{s}", lo, k_low)):
                if blink_at: seq = [(1, k), (blink_at, k), (blink_at + 3, 0), (blink_at + 5, 0), (blink_at + 9, k), (1 + end, k)]
                else: seq = [(1, k), (1 + end // 2, k + .02), (1 + end, k)]
                out[n] = {"rotation_euler": [(f, (op * v, 0, 0)) for f, v in seq]}
        return out
    def brows(key, end):
        out = {}
        for s in "LR":
            (l, e), d = BROW[(s, key)], .004; out[f"Brow_{s}"] = {"location": [(1, l), (1 + end // 2, (l[0], l[1], l[2] + d)), (1 + end, l)], "rotation_euler": [(1, e), (1 + end // 2, (e[0], e[1] + .01, e[2])), (1 + end, e)]}
        return out
    def headloc(*seq): return {"location": [(f, L("Head", z)) for f, z in seq]}
    def both(n, e, end, d=.012):                       # same pose on left and right, mirrored
        return {f"{n}L_Pivot": hold(f"{n}L_Pivot", (e[0], -e[1], -e[2]), end, d), f"{n}R_Pivot": hold(f"{n}R_Pivot", e, end, d)}
    happy = {"Body": {"scale": [(1, E1), (13, (.99, .99, 1.022)), (25, E1), (37, (.99, .99, 1.022)), (49, E1)]},
             "Head": {**headloc((1, 0), (13, .020), (25, 0), (37, .020), (49, 0)), **rot("Head", (1, (-.02, .07, 0)), (25, (-.02, -.07, 0)), (49, (-.02, .07, 0)))},
             "TailPivot": rot("TailPivot", (1, (0, 0, -.30)), (13, (0, 0, .30)), (25, (0, 0, -.30)), (37, (0, 0, .30)), (49, (0, 0, -.30))),
             "ArmL_Pivot": rot("ArmL_Pivot", (1, (.16, .10, 0)), (25, (-.16, .16, 0)), (49, (.16, .10, 0))), "ArmR_Pivot": rot("ArmR_Pivot", (1, (-.16, -.16, 0)), (25, (.16, -.10, 0)), (49, (-.16, -.16, 0))),
             **both("Ear", (0, -.06, 0), 48), **brows("raise", 48), **lids(1, 1, 48, 30)}
    ecstatic = {"Hips": {"location": [(1, L("Hips", 0)), (4, L("Hips", -.012)), (11, L("Hips", .150)), (18, L("Hips", 0)), (21, L("Hips", -.012)), (25, L("Hips", 0))]},
                "Body": {"scale": [(1, E1), (4, (1.03, 1.03, .95)), (11, (.98, .98, 1.04)), (18, E1), (21, (1.03, 1.03, .95)), (25, E1)]},
                "Head": {**headloc((1, 0), (4, -.02), (11, .02), (18, 0), (21, -.02), (25, 0)), **rot("Head", (1, (-.06, .05, 0)), (11, (-.14, 0, 0)), (18, (-.06, -.05, 0)), (25, (-.06, .05, 0)))},
                "TailPivot": rot("TailPivot", (1, (0, 0, -.42)), (7, (0, 0, .42)), (13, (0, 0, -.42)), (19, (0, 0, .42)), (25, (0, 0, -.42))),
                "ArmL_Pivot": rot("ArmL_Pivot", (1, (-.25, .85, .25)), (11, (-.25, 1.25, .25)), (25, (-.25, .85, .25))), "ArmR_Pivot": rot("ArmR_Pivot", (1, (-.25, -.85, -.25)), (11, (-.25, -1.25, -.25)), (25, (-.25, -.85, -.25))),
                "LegL_Pivot": rot("LegL_Pivot", (1, (0, 0, 0)), (11, (.22, .10, 0)), (18, (0, 0, 0)), (25, (0, 0, 0))), "LegR_Pivot": rot("LegR_Pivot", (1, (0, 0, 0)), (11, (.22, -.10, 0)), (18, (0, 0, 0)), (25, (0, 0, 0))),
                **both("Ear", (0, -.08, 0), 24), **brows("raise", 24), **lids(0, 0, 24), **{f"{n}_{s}": {"scale": [(1, a), (13, tuple(v * 1.02 if v > .5 else .03 for v in a)), (25, a)]} for s in "LR" for n, a in (("Lash", E0), ("HappyArc", E1))}}
    hungry = {"Hips": {"location": [(1, L("Hips", SIT)), (37, L("Hips", SIT + .003)), (73, L("Hips", SIT))]}, "LegL_Pivot": three("LegL_Pivot", (-1.42, 0, -.56), (-1.40, 0, -.56)), "LegR_Pivot": three("LegR_Pivot", (-1.42, 0, .56), (-1.40, 0, .56)),
              "Body": {"scale": [(1, E1), (19, (1.02, 1.02, .985)), (37, E1), (55, (1.02, 1.02, .985)), (73, E1)]},
              "Head": {**headloc((1, -.01), (37, -.02), (73, -.01)), **rot("Head", (1, (.00, .10, 0)), (37, (.05, .12, 0)), (73, (.00, .10, 0)))},
              "TailPivot": rot("TailPivot", (1, (0, .12, .78)), (37, (0, .12, .96)), (73, (0, .12, .78))),
              "ArmL_Pivot": rot("ArmL_Pivot", (1, (-.62, 0, .66)), (19, (-.70, 0, .80)), (37, (-.62, 0, .66)), (55, (-.70, 0, .80)), (73, (-.62, 0, .66))), "ArmR_Pivot": rot("ArmR_Pivot", (1, (-.70, 0, -.80)), (19, (-.62, 0, -.66)), (37, (-.70, 0, -.80)), (55, (-.62, 0, -.66)), (73, (-.70, 0, -.80))),
              **both("Ear", (.05, .18, 0), 72), **brows("worry", 72), **lids(1, 1, 72, 44)}
    thirsty = {"Body": {"scale": [(1, E1), (10, (1.022, 1.03, 1.012)), (19, E1)]},
               "Head": {**headloc((1, -.012), (10, .004), (19, -.012)), **rot("Head", (1, (.10, -.05, 0)), (10, (.05, -.05, 0)), (19, (.10, -.05, 0)))},
               "TailPivot": rot("TailPivot", (1, (-.10, 0, .04)), (10, (-.10, 0, -.02)), (19, (-.10, 0, .04))),
               "Tongue": {"scale": [(1, E1), (10, (1.03, 1, 1.10)), (19, E1)], "rotation_euler": [(1, R("Tongue", .05)), (10, R("Tongue", -.12)), (19, R("Tongue", .05))]},
               **both("Arm", (-.16, .02, 0), 18, .03), **both("Ear", (.05, .34, 0), 18), **brows("worry", 18), **lids(.70, 1, 18)}
    lonely = {"Hips": {"location": [(1, L("Hips", SIT)), (37, L("Hips", SIT + .003)), (73, L("Hips", SIT))]}, "LegL_Pivot": three("LegL_Pivot", (-1.42, 0, -.56), (-1.40, 0, -.56)), "LegR_Pivot": three("LegR_Pivot", (-1.42, 0, .56), (-1.40, 0, .56)),
              "Body": {"scale": [(1, (1, 1, .985)), (37, (1.01, 1.01, .995)), (73, (1, 1, .985))]},
              "Head": {**headloc((1, -.03), (37, -.018), (73, -.03)), **rot("Head", (1, (.10, .08, 0)), (37, (.06, .08, 0)), (73, (.10, .08, 0)))},
              "TailPivot": three("TailPivot", (0, .10, 1.10), (0, .12, 1.13)),
              "ArmL_Pivot": hold("ArmL_Pivot", (-.34, 0, .62), 72, .03), "ArmR_Pivot": hold("ArmR_Pivot", (-.34, 0, -.62), 72, .03),
              "Tear": {"location": [(1, TEAR[0]), (16, TEAR[0]), (40, TEAR[1]), (60, TEAR[2]), (66, TEAR[2]), (67, TEAR[0]), (73, TEAR[0])], "scale": [(1, E0), (14, E1), (54, E1), (62, E0), (73, E0)]},
              **both("Ear", (.10, .62, 0), 72), **brows("sad", 72), **lids(.80, 1, 72, 40)}
    clips = dict(idle=idle, sleep=sleep, happy=happy, ecstatic=ecstatic, hungry=hungry, thirsty=thirsty, lonely=lonely)
    # ---- tap reactions: played once, starting and ending in the mood's own pose
    def LH(z): return L("Hips", z)
    def seq(n, *k): return {"rotation_euler": [(f, R(n, *e)) for f, e in k]}
    def lid1(s_, ks): return {f"{n}_{s_}": {"rotation_euler": [(f, (op * k, 0, 0)) for f, k in ks]} for n, op in ((f"LidTop", math.radians(-135)), ("LidLow", math.radians(60)))}
    def brow_to(key0, key1, f0, f1, f2, f3):
        return {f"Brow_{s_}": {"location": [(f, BROW[(s_, k)][0]) for f, k in ((1, key0), (f0, key1), (f1, key1), (f3, key0))], "rotation_euler": [(f, BROW[(s_, k)][1]) for f, k in ((1, key0), (f0, key1), (f1, key1), (f3, key0))]} for s_ in "LR"}
    turn = math.tau
    taps = {}
    taps["tap_neutral"] = ("idle", {                     # a friendly wave
        "ArmL_Pivot": seq("ArmL_Pivot", (1, (0, 0, 0)), (8, (-.50, 1.22, .30)), (13, (-.50, .78, .30)), (18, (-.50, 1.22, .30)), (23, (-.50, .78, .30)), (28, (-.50, 1.22, .30)), (38, (0, 0, 0))),
        "Head": {**headloc((1, 0), (10, .015), (28, .015), (38, 0)), **seq("Head", (1, (0, 0, 0)), (9, (-.04, .13, .04)), (28, (-.04, .13, .04)), (38, (0, 0, 0)))},
        "TailPivot": seq("TailPivot", (1, (0, 0, -.14)), (10, (0, 0, .2)), (19, (0, 0, -.2)), (28, (0, 0, .2)), (38, (0, 0, -.14))), **brow_to("rest", "raise", 7, 29, 0, 38)})
    taps["tap_happy"] = ("happy", {                      # a hop with a full twirl
        "Hips": {"location": [(1, LH(0)), (5, LH(-.014)), (14, LH(.17)), (23, LH(0)), (26, LH(-.014)), (31, LH(0))], "rotation_euler": [(1, (0, 0, 0)), (5, (0, 0, -.25)), (23, (0, 0, turn)), (31, (0, 0, turn))]},
        "Body": {"scale": [(1, E1), (5, (1.04, 1.04, .94)), (14, (.98, .98, 1.04)), (23, E1), (26, (1.04, 1.04, .94)), (31, E1)]},
        "ArmL_Pivot": seq("ArmL_Pivot", (1, (.16, .10, 0)), (13, (0, 1.05, 0)), (22, (0, .9, 0)), (31, (.16, .10, 0))), "ArmR_Pivot": seq("ArmR_Pivot", (1, (-.16, -.16, 0)), (13, (0, -1.05, 0)), (22, (0, -.9, 0)), (31, (-.16, -.16, 0)))})
    taps["tap_ecstatic"] = ("ecstatic", {                # crouch, then a big spinning leap
        "Hips": {"location": [(1, LH(0)), (7, LH(-.03)), (18, LH(.42)), (29, LH(0)), (32, LH(-.03)), (38, LH(0))], "rotation_euler": [(1, (0, 0, 0)), (7, (0, 0, .35)), (29, (0, 0, -turn)), (38, (0, 0, -turn))]},
        "Body": {"scale": [(1, E1), (7, (1.07, 1.07, .88)), (15, (.96, .96, 1.07)), (29, E1), (32, (1.07, 1.07, .89)), (38, E1)]},
        "Head": {**headloc((1, 0), (7, -.05), (15, .03), (29, 0), (32, -.05), (38, 0)), **seq("Head", (1, (-.06, .05, 0)), (18, (-.16, 0, 0)), (38, (-.06, .05, 0)))},
        "ArmL_Pivot": seq("ArmL_Pivot", (1, (-.25, .85, .25)), (7, (.3, .3, 0)), (16, (-.25, 1.38, .25)), (29, (-.25, 1.3, .25)), (38, (-.25, .85, .25))), "ArmR_Pivot": seq("ArmR_Pivot", (1, (-.25, -.85, -.25)), (7, (.3, -.3, 0)), (16, (-.25, -1.38, -.25)), (29, (-.25, -1.3, -.25)), (38, (-.25, -.85, -.25))),
        "LegL_Pivot": seq("LegL_Pivot", (1, (0, 0, 0)), (7, (0, 0, 0)), (18, (.55, .16, 0)), (29, (0, 0, 0)), (38, (0, 0, 0))), "LegR_Pivot": seq("LegR_Pivot", (1, (0, 0, 0)), (7, (0, 0, 0)), (18, (.55, -.16, 0)), (29, (0, 0, 0)), (38, (0, 0, 0)))})
    taps["tap_sleepy"] = ("sleep", {                     # peeks with one eye, then nods off again
        **lid1("L", ((1, 0), (9, 0), (15, .58), (26, .58), (31, .30), (35, .50), (46, 0))), "Lash_L": {"scale": [(1, E1), (20, tuple(v * 1.01 for v in E1)), (46, E1)]},
        "Head": {**headloc((1, -.035), (14, -.005), (30, -.010), (46, -.035)), **seq("Head", (1, (.22, .12, 0)), (14, (.06, .04, -.06)), (30, (.08, .04, -.06)), (46, (.22, .12, 0)))},
        "EarL_Pivot": seq("EarL_Pivot", (1, (.05, -.22, 0)), (5, (.05, .10, 0)), (8, (.05, -.22, 0)), (11, (.05, .10, 0)), (15, (.05, -.05, 0)), (46, (.05, -.22, 0))),
        "Brow_L": {"location": [(1, BROW[("L", "rest")][0]), (14, BROW[("L", "raise")][0]), (30, BROW[("L", "raise")][0]), (46, BROW[("L", "rest")][0])]}})
    rumble = [(1, E1)] + [(5 + 3 * k, (1.055, 1.07, .965) if k % 2 == 0 else (.985, .98, 1.02)) for k in range(6)] + [(26, E1), (44, E1)]
    taps["tap_hungry"] = ("hungry", {                    # tummy rumbles, he looks down at it, then up at you
        "Body": {"scale": rumble},
        "Head": {**headloc((1, -.01), (8, -.035), (22, -.035), (30, .005), (38, .005), (44, -.01)), **seq("Head", (1, (0, .10, 0)), (8, (.24, .04, 0)), (22, (.24, .04, 0)), (30, (-.12, .16, 0)), (38, (-.12, .16, 0)), (44, (0, .10, 0)))},
        "ArmL_Pivot": seq("ArmL_Pivot", *[(1 + 4 * k, (-.62, 0, .66) if k % 2 == 0 else (-.80, 0, .80)) for k in range(7)], (44, (-.62, 0, .66))), "ArmR_Pivot": seq("ArmR_Pivot", *[(1 + 4 * k, (-.70, 0, -.80) if k % 2 == 0 else (-.86, 0, -.66)) for k in range(7)], (44, (-.70, 0, -.80))),
        **brow_to("worry", "sad", 28, 38, 0, 44)})
    shake = [(1, (.10, -.05, 0))] + [(5 + 3 * k, (.02, (.12 if k % 2 else -.12), (.34 if k % 2 == 0 else -.34) * (1 - k * .10))) for k in range(7)] + [(34, (.10, -.05, 0))]
    flap = lambda sg: [(1, (.05, sg * .34, 0))] + [(6 + 3 * k, (.05, sg * (.75 if k % 2 == 0 else .05), 0)) for k in range(7)] + [(34, (.05, sg * .34, 0))]
    taps["tap_thirsty"] = ("thirsty", {                  # a big floppy-eared shake
        "Head": {**headloc((1, -.012), (18, .012), (34, -.012)), **seq("Head", *shake)}, "EarL_Pivot": seq("EarL_Pivot", *flap(-1)), "EarR_Pivot": seq("EarR_Pivot", *flap(1)),
        "Tongue": {"scale": [(1, E1), (17, (1.03, 1, 1.12)), (34, E1)], "rotation_euler": [(1, R("Tongue", .05))] + [(7 + 3 * k, R("Tongue", -.10, 0 if 1 else 0, (.35 if k % 2 else -.35) * (1 - k * .1))) for k in range(7)] + [(34, R("Tongue", .05))]},
        "Body": {"scale": [(1, E1)] + [(6 + 4 * k, (1.03, 1.03, .985) if k % 2 == 0 else E1) for k in range(6)] + [(34, E1)]}})
    taps["tap_lonely"] = ("lonely", {                    # he looks up and cheers a little because you came
        "Head": {**headloc((1, -.03), (14, .01), (46, .01), (60, -.03)), **seq("Head", (1, (.10, .08, 0)), (14, (-.10, .02, 0)), (24, (-.10, .10, 0)), (34, (-.10, -.06, 0)), (46, (-.08, .04, 0)), (60, (.10, .08, 0)))},
        "EarL_Pivot": seq("EarL_Pivot", (1, (.10, -.62, 0)), (13, (0, .05, 0)), (46, (0, .0, 0)), (60, (.10, -.62, 0))), "EarR_Pivot": seq("EarR_Pivot", (1, (.10, .62, 0)), (13, (0, -.05, 0)), (46, (0, 0, 0)), (60, (.10, .62, 0))),
        "TailPivot": seq("TailPivot", (1, (0, .10, 1.10)), (14, (0, .12, .75)), (21, (0, .12, 1.15)), (28, (0, .12, .75)), (35, (0, .12, 1.15)), (42, (0, .12, .80)), (60, (0, .10, 1.10))),
        "Tear": {"location": [(1, TEAR[0]), (30, tuple(v + .001 for v in TEAR[0])), (60, TEAR[0])], "scale": [(1, E0), (30, (.002,) * 3), (60, E0)]},
        **lid1("L", ((1, .80), (13, 1.0), (46, 1.0), (60, .80))), **lid1("R", ((1, .80), (13, 1.0), (46, 1.0), (60, .80))), **brow_to("sad", "raise", 13, 46, 0, 60)})
    for s_ in "LR":                                     # low lids rest open when the top ones do
        taps["tap_lonely"][1][f"LidLow_{s_}"] = {"rotation_euler": [(1, (math.radians(60), 0, 0)), (30, (math.radians(59), 0, 0)), (60, (math.radians(60), 0, 0))]}
    BASE = {}
    for n_, (base, c_) in taps.items(): clips[n_] = c_; BASE[n_] = base
    for c_ in clips.values():
        if "TailPivot" in c_: c_["Tail2Pivot"] = {"rotation_euler": [(f, (v[0], -v[1], -v[2])) for f, v in c_["TailPivot"]["rotation_euler"]]}
    used = {(n, p_) for c_ in clips.values() for n, ch in c_.items() for p_ in ch}
    for c_ in clips.values():
        end = max(k[-1][0] for ch in c_.values() for k in ch.values())
        for n, p_ in sorted(used):
            if p_ in c_.get(n, {}): continue
            b_ = clips.get(BASE.get(next(k for k, q in clips.items() if q is c_)), {})
            v = b_[n][p_][0][1] if p_ in b_.get(n, {}) else E0 if p_ == "scale" and n.startswith(("Tear", "HappyArc")) else REST[n][p_]; d = .004 if p_ == "rotation_euler" else .001
            c_.setdefault(n, {})[p_] = [(1, v), ((1 + end) // 2, (v[0], v[1], v[2] + d)), (end, v)]
    for n_, c_ in clips.items():                       # the second tail mirrors the first
        clip(n_, c_)
    log("animations built:", ", ".join(clips))
    EXTRA = ("Mouth_big", "Mouth_oh", "Mouth_frown", "Mouth_pant", "Tongue", "Tear", "Mark_spirit", "Mark_mystic", "Sprout", "Tail2")
    LOOK = dict(ecstatic=("Mouth_big",), hungry=("Mouth_oh",), thirsty=("Mouth_pant", "Tongue"), lonely=("Mouth_frown", "Tear"))
    def look(mood, stage=2):
        on = LOOK.get(mood, ("Mouth",)) + (() if mood in ("ecstatic", "hungry", "lonely", "thirsty") else ("Philtrum",)) + {1: ("Sprout",), 3: ("Mark_spirit",), 4: ("Mark_mystic", "Tail2")}.get(stage, ())
        for n in EXTRA + ("Mouth", "Philtrum"): bpy.data.objects[n].hide_render = n not in on
        bpy.data.materials["tail_tip"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*[lin(int(("B8F3E6" if stage == 3 else "FFF1DC")[i:i+2], 16) / 255) for i in (0, 2, 4)], 1)
        k = {1: .74, 2: 1, 3: 1.02, 4: 1.06}[stage]; root.scale = (k,) * 3; head.scale = (1.05 * (1.27 if stage == 1 else 1),) * 3; tailP.scale = ({1: .82, 4: 1.28}.get(stage, 1),) * 3; tailP2.scale = (1.28,) * 3; update()
    def solo(name):
        for o in bpy.data.objects:
            if o.animation_data:
                for t in o.animation_data.nla_tracks: t.mute = name is not None and t.name != name

    # ---------------------------------------------------------------- previews (Cycles on the processor, so no graphics-card trouble)
    if os.environ.get("PIP_PREVIEW", "1") == "1":
        try:
            cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); col.objects.link(cam); cam.data.lens = 85; sc.camera = cam
            for nm, loc, en, size in (("Key", (-2.5, -4, 4.5), 170, 3), ("Fill", (4, -3, 2), 50, 4), ("Rim", (2, 4, 4), 130, 2)):
                ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = size; lo = bpy.data.objects.new(nm, ld); col.objects.link(lo); lo.location = loc
                lo.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            fm = bpy.data.materials.new("floor"); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.62, .78, .70, 1)
            fl = bpy.data.meshes.new("Floor"); fl.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(fm); fl.transform(Matrix.Translation((0, 0, -.27))); fo = bpy.data.objects.new("Floor", fl); col.objects.link(fo); fo.is_shadow_catcher = True
            w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
            bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
            if bg: bg.inputs[0].default_value = (.78, .90, .85, 1); bg.inputs[1].default_value = .80
            sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get("PIP_SAMPLES", "48")); sc.cycles.use_denoising = os.environ.get("PIP_DENOISE", "1") == "1"
            sc.render.resolution_x, sc.render.resolution_y = 700, 800; sc.view_settings.view_transform = 'Standard'
            def shot(label, az, el=8, clipname="idle", frame=1, show=(), stage=2):
                solo(clipname); sc.frame_set(frame); look({"tap_neutral": "idle", "tap_lonely": "idle"}.get(clipname, clipname.replace("tap_", "")), stage)
                for a in acc: a.hide_render = a not in show
                t = Vector((0, .05, .98)); a, e = math.radians(az), math.radians(el); d = 7.6
                cam.location = t + d * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); update()
                for k_, o in enumerate(props.children):
                    on = label == "props"; o.hide_render = not on; o.location = (-.6 + .42 * (k_ % 4), -1.5, 1.45 - .75 * (k_ // 4)) if on else (0, 0, 0)
                hidden = [o for o in list(root.children_recursive) + list(field.children_recursive) if label == "props" and not o.hide_render]
                for o in hidden: o.hide_render = True
                sc.render.filepath = os.path.join(OUT, f"preview_v2_4_{label}.png"); bpy.ops.render.render(write_still=True)
                for o in hidden: o.hide_render = False
                for o in props.children: o.hide_render = True; o.location = (0, 0, 0)
            todo = os.environ.get("PIP_SHOTS", "front,three_quarter,side,back,sleep,crown,beanie_glasses").split(",")
            S = dict(front=(0,), three_quarter=(-35,), side=(90,), back=(180,), hands=(-35, 4), happy=(-15, 8, "happy", 13), ecstatic=(-15, 8, "ecstatic", 11), hungry=(-15, 8, "hungry", 19), thirsty=(-15, 8, "thirsty", 10), lonely=(-15, 8, "lonely", 38), kit=(-15, 8, "idle", 1, (), 1), t_neutral=(-15, 8, "tap_neutral", 13), t_happy=(-15, 8, "tap_happy", 13), t_ecstatic=(-15, 8, "tap_ecstatic", 17), t_sleepy=(-15, 8, "tap_sleepy", 20), t_hungry=(-15, 8, "tap_hungry", 33), t_thirsty=(-15, 8, "tap_thirsty", 11), t_lonely=(-15, 8, "tap_lonely", 24), thirsty_side=(-75, 4, "thirsty", 10), props=(0, 0, "idle"), spirit=(-15, 8, "idle", 1, (), 3), mystic=(0, 8, "idle", 1, (), 4), mystic_back=(150, 8, "idle", 1, (), 4), kit_sleep=(-15, 8, "sleep", 1, (), 1), sleep=(-15, 10, "sleep"), sleep_side=(-75, 10, "sleep"), sleep_front=(20, 10, "sleep"), blink1=(-15, 8, "idle", 47), blink2=(-15, 8, "idle", 48), blink3=(-15, 8, "idle", 51), crown=(-15, 8, "idle", 1, (cr,)), beanie_glasses=(-15, 8, "idle", 1, (be, gl)))
            for k in todo: shot(k, *S[k])
            log("previews rendered:", ", ".join(todo))
        except Exception: log("preview failed:\n" + traceback.format_exc())
    for a in acc: a.hide_render = True
    solo("idle"); sc.frame_set(1); look("idle")

    # ---------------------------------------------------------------- export, then save
    solo(None)
    for o in bpy.data.objects: o.select_set(False)
    def sel(o):
        o.select_set(True)
        for c in o.children: sel(c)
    sel(props); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "props.glb"), export_format='GLB', use_selection=True, export_animations=False, export_apply=False, export_texcoords=False, export_cameras=False, export_lights=False)
    log("props glb", os.path.getsize(os.path.join(OUT, "props.glb")), "bytes")
    for o in bpy.data.objects: o.select_set(False)
    sel(field); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "meadow.glb"), export_format='GLB', use_selection=True, export_animations=False, export_apply=False, export_texcoords=False, export_cameras=False, export_lights=False)
    log("meadow glb", os.path.getsize(os.path.join(OUT, "meadow.glb")), "bytes")
    for o in bpy.data.objects: o.select_set(False)
    sel(root); glb = os.path.join(OUT, "pip_v2_4.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_apply=False, export_texcoords=False, export_cameras=False, export_lights=False)
    log("glb", os.path.getsize(glb), "bytes")
    solo("idle"); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pip_v2_4.blend")); log("saved pip_v2_4.blend")

try: main(); log("DONE")
except Exception: log("FAILED:\n" + traceback.format_exc())
