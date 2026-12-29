"""Langkah 2: bina model X-ray (isi padu tertutup, tisu lembut, paru, tulang) dan semua kes abnormal.
Guna: python tools/02_bina.py <atlas.json> <raw> <keluar_mentah>
Unit: meter. +x = kiri pesakit, +y = atas, +z = depan. Pekali atenuasi mu dalam 1/cm (dipilih untuk paparan pengajaran)."""
import json, sys, os, re, numpy as np, trimesh, manifold3d as M
from scipy import ndimage as ND
from scipy.spatial import cKDTree
from skimage import measure
import fast_simplification as FS
AT, RAW, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
A = json.load(open(AT)); lo = np.array(A['lo']); span = A['span']; rng = np.random.default_rng(7)
G = {f: (lo + np.fromfile(f'{RAW}/{f}.p', '<u2').reshape(-1, 4)[:, :3] / 65535 * span, np.fromfile(f'{RAW}/{f}.i', '<u4').reshape(-1, 3)) for f in A['files']}

def T(v, f): return trimesh.Trimesh(np.asarray(v, float), np.asarray(f, int), process=False)
def ambil(p):
    V, I = G[p['f']]; s, n = p['i']; m = T(V, I[s // 3:(s + n) // 3]); m.remove_unreferenced_vertices(); m.merge_vertices(digits_vertex=5); m.update_faces(m.nondegenerate_faces()); lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(m.faces)); c = np.bincount(lab); m.update_faces(c[lab] > min(8, c.max() - 1)); m.remove_unreferenced_vertices(); return tutup(m)
def tutup(m):
    """tutup setiap gelung terbuka dengan kipas supaya tebal tisu betul"""
    for _ in range(2):
        E_ = m.edges; k = np.sort(E_, 1) @ np.array([1 << 32, 1]); u, inv, c = np.unique(k, return_inverse=True, return_counts=True); B = E_[c[inv] == 1]
        if not len(B): break
        nx = {}; [nx.setdefault(int(b), []).append(int(a)) for a, b in B]; V, F = list(m.vertices), list(m.faces)
        while nx:
            a0 = next(iter(nx)); L_ = [a0]; cur = a0
            while cur in nx:
                n_ = nx[cur].pop(); 
                if not nx[cur]: del nx[cur]
                if n_ == a0: break
                L_.append(n_); cur = n_
            if len(L_) < 3: continue
            if len(L_) == 3: F.append(L_); continue
            j = len(V); V.append(np.mean([V[i] for i in L_], 0)); F += [[L_[i], L_[(i + 1) % len(L_)], j] for i in range(len(L_))]
        m = T(np.array(V), np.array(F))
    return m
def ringkas(m, r, mn=60):
    if len(m.faces) * r < mn: return m
    v, f = FS.simplify(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.int32), target_reduction=1 - r); return T(v, f)
def jadi(m):  # -> Manifold tertutup
    def c(q):
        q = q.copy(); q.merge_vertices(digits_vertex=6); q.update_faces(q.nondegenerate_faces())
        try: x = M.Manifold(M.Mesh(np.asarray(q.vertices, np.float32), np.asarray(q.faces, np.uint32)))
        except Exception: return None
        return None if x.is_empty() or x.volume() <= 0 else x
    x = c(m)
    if x: return x
    q = m.copy(); trimesh.repair.fill_holes(q); x = c(q)
    if x: return x
    q = vox([m], max(.0011, float(max(m.extents)) / 160), 2, 1); x = M.Manifold(M.Mesh(np.asarray(q.vertices, np.float32), np.asarray(q.faces, np.uint32))); assert not x.is_empty() and x.volume() > 0; return x
def dari(x): q = x.to_mesh(); return T(q.vert_properties[:, :3], q.tri_verts)
def vox(ms, h, tutup=1, r=.3, susut=0, asing=None):
    """gabung + tutup lubang melalui voksel -> satu permukaan tertutup"""
    a = np.min([m.bounds[0] for m in ms], 0) - h * (tutup + 3); b = np.max([m.bounds[1] for m in ms], 0) + h * (tutup + 3); n = np.ceil((b - a) / h).astype(int) + 1; g = np.zeros(n, bool)
    for m in ms:
        k = max(8, int(m.area / h / h * 7)); s = trimesh.sample.sample_surface(m, k, seed=1)[0]; g[tuple(np.floor((s - a) / h).astype(int).T)] = 1
    st = ND.generate_binary_structure(3, 1); g = ND.binary_closing(g, st, tutup) if tutup else g
    for ax in (1, 0, 2):
        for j in range(g.shape[ax]): sl = [slice(None)] * 3; sl[ax] = j; sl = tuple(sl); g[sl] = ND.binary_fill_holes(g[sl]) if ax == 1 or not asing else g[sl]
    g = ND.binary_fill_holes(g)
    if susut: g = ND.binary_erosion(g, st, susut)
    if asing: return g, a
    return kontur(g, a, h, r)
def kontur(g, a, h, r=.3, s=.9):
    f = ND.gaussian_filter(np.pad(g, 2).astype(np.float32), s); v, t, _, _ = measure.marching_cubes(f, .5); m = T((v - 2 + .5) * h + a, t[:, ::-1])
    if m.volume < 0: m.invert()
    if r < 1: m = ringkas(m, r); m.merge_vertices()
    return m

parts, V0 = [], {}
def tambah(n, m, k, mu, sh=0., t=0, limb=0, w=None, ms=None, la=None, fail='asas', s=None, kes=None, warna=None):
    """mu = beza atenuasi isi (1/cm); sh = tebal setara korteks (cm x mu) pada permukaan"""
    m.merge_vertices(); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    if m.volume < 0: m.invert()
    i = len(parts); parts.append(dict(n=n, ms=ms, la=la, k=k, mu=round(mu, 4), sh=round(sh, 4), t=t, limb=limb, f=fail, s=s, kes=kes)); V0[i] = (m, np.ones(len(m.vertices)) if w is None else w); return i

# ---------- 1. sampul badan (lemak/kulit) ----------
SK = [(p, ambil(p)) for p in A['parts'] if p['k'] == 'kulit' and not re.search('Hair|Eyelash|Nail|Perionyx|Kain|auricle|helix|tragus|concha|conchae|scaphae|Lobule|triangularis', p['n'], re.I)]
H = .003; g, a = vox([m for _, m in SK] + [ambil(p) for p in A['parts'] if p['k'] in ('otot', 'rangka')], H, 3, asing=1)
pt, lb = [], []
BA = 'Humerus|Radius|Ulna|carpal|finger of hand|Scaphoid|Lunate|Triquet|Pisif|Trapez|Capitate|Hamate'; BL = 'Femur|Tibia|Fibula|Patella|tarsal|finger of foot|Calcaneus|Talus|Cuboid|Navicular|cuneiform|Sesamoid'
for p in A['parts']:
    if p['k'] != 'rangka' or re.search('cartilage', p['n']): continue
    q = trimesh.sample.sample_surface(ambil(p), 500, seed=2)[0]; pt.append(q); lb += [(1 if p.get('s') == 'l' else 2) if re.search(BA, p['n']) else (3 if p.get('s') == 'l' else 4) if re.search(BL, p['n']) else 0] * len(q)
ix = np.argwhere(g); L = np.zeros(g.shape, np.int8); wp = (ix + .5) * H + a; near = np.array(lb)[cKDTree(np.vstack(pt)).query(wp, k=5)[1]]; near = np.array([np.bincount(r, minlength=5).argmax() for r in near])
near = np.where((np.abs(wp[:, 0]) < .135) & (wp[:, 1] > .9) & np.isin(near, [1, 2]), 0, near); L[tuple(ix.T)] = near
RIG = A['rig']; J = ['ull', 'ulr', 'lll', 'llr']
def berat(v, l):
    r = RIG[J[l]]; z = (v - np.array(r['p'])) @ np.array(r['a']); x = np.clip((z + .045) / .095, 0, 1); return x * x * (3 - 2 * x)
NM = [('Body outline (skin and fat)', 'Garis badan (kulit dan lemak)'), ('Left arm soft tissue', 'Tisu lembut tangan kiri'), ('Right arm soft tissue', 'Tisu lembut tangan kanan'), ('Left leg soft tissue', 'Tisu lembut kaki kiri'), ('Right leg soft tissue', 'Tisu lembut kaki kanan')]
for l in range(5):
    q = L == l; q &= g; lab, nn = ND.label(q); sz = ND.sum(q, lab, range(1, nn + 1)); q = lab == 1 + int(np.argmax(sz)); m = kontur(q, a, H, .16, 1.0)
    tambah(NM[l][0], m, 'badan', .165, 0, 0, l, berat(m.vertices, l - 1) if l else None, NM[l][1])
    print('badan', l, round(m.volume * 1000, 1), 'L', len(m.faces), m.is_watertight)

# ---------- 2. otot, organ, tulang ----------
def lim(p, m):
    g_ = p.get('g'); 
    if not g_: return 0, None
    return g_[0] + 1, (berat(m.vertices, g_[0]) if g_[1] < -.5 else np.full(len(m.vertices), float(g_[1])))
VERT = lambda n: re.match(r'Vertebra|Atlas|Axis', n)
ID = {}
def daftar(p, k, mu, sh=0, t=0, r=1, fail='asas', m=None):
    m = m or ambil(p); m = ringkas(m, r) if r < 1 else m; l, w = lim(p, m); i = tambah(p['n'], m, k, mu, sh, t, l, w, p.get('m'), p.get('la'), fail, p.get('s')); ID[(p['n'], p.get('s', ''))] = i; return i
NG = []  # rongga udara
for p in A['parts']:
    n, k, y = p['n'], p['k'], p['c'][1]
    if k == 'otot':
        if ' of ' in n and re.search('origin|insertion', n): continue
        daftar(p, 'otot', .022, 0, 5 if n == 'Diaphragm' else 0, .55, 'otot')
    elif k == 'rangka':
        if re.search('Sinus of|cells of ethmoid', n): daftar(p, 'udara', -.26); continue
        if re.search('cartilage|alar|Epiglottis', n, re.I): daftar(p, 'rawan', .03, .002, 9 if 'Costal' in n else 0); continue
        gigi = re.search('molar|incisor|canine|premolar', n)
        kecil = re.search('phalanx|carpal|tarsal|Scaphoid|Lunate|Triquet|Pisif|Trapez|Capit|Hamate', n)
        # tulang pipih muka/tengkorak: kulit luar sahaja memberi kecerahan
        teng = re.search('Frontal|Parietal|Occipital|Temporal|Sphenoid|Ethmoid|Maxilla|Zygom|Palatine|Lacrimal|Vomer|Nasal|concha|Incus|Malleus|Stapes', n)
        rib = ' rib' in n
        mu, sh = (.75, .02) if gigi else (.22, .016) if teng else (.15, .028) if rib else (.21, .03) if VERT(n) or n in ('Sacrum',) else (.26, .035) if kecil else (.24, .05) if re.search('Femur|Tibia|Humerus|Radius|Ulna|Fibula', n) else (.2, .032)
        daftar(p, 'tulang', mu, sh, 9 if rib or 'sternum' in n else 0)
    elif k == 'respiratori':
        if 'lobe of' in n: daftar(p, 'paru', -.138, .0006, 3, m=dari(jadi(ambil(p))))
        elif 'bronch' in n.lower() or n == 'Trachea': daftar(p, 'saluran', -.15 if n == 'Trachea' or 'main' in n else -.02, .001, 3 if 'segmental' in n else 0)
    elif k == 'hadam':
        if re.search('Liver$|^Stomach$', n): daftar(p, 'hadam', .03 if n == 'Liver' else .012, 0, 4, m=dari(jadi(ambil(p))))
        elif re.search('Stomach|Gallbladder|Pancreas|Duodenum|Oesophagus|Jejunum|Caecum|colon|Rectum|Vermiform|Tongue', n): daftar(p, 'hadam', .012, 0, 4 if re.search('Stomach|Gall|Pancreas', n) else 0)
        elif re.search('pharynx', n): daftar(p, 'udara', -.15)
    elif k == 'urinari': daftar(p, 'urinari', .025 if re.search('Kidney|bladder', n) else .005, 0, 4 if 'Kidney' in n else 0)
    elif k == 'limfa' and re.match('Spleen', n): daftar(p, 'hadam', .03, 0, 4)
    elif k == 'pembiakan' and n == 'Prostate': daftar(p, 'urinari', .01)
    elif k in ('arteri', 'vena'):
        if re.search('lung|ulmonary', n): daftar(p, 'vasparu', .03 if re.search('ulmonary', n) else .2, 0, 3)
        elif max(p['b']) > .02 or re.search('aort|cava|renal|iliac|coronary', n, re.I): daftar(p, 'salur', .012, 0, 0, .6, 'salur')
    elif k == 'jantung' and re.match(r'(Left|Right) (atrium|ventricle)$', n): daftar(p, 'jantung', 0, 0, 2 if 'atrium' in n else 1)
get = lambda n, s='': ID[(n, s)]; mesh = lambda i: V0[i][0]
Hm = vox([ambil(p) for p in A['parts'] if p['k'] == 'jantung'], .0016, 3, .3); HI = tambah('Heart', Hm, 'jantung', .035, 0, 1, ms='Jantung', la='Cor')
br = [ambil(p) for p in A['parts'] if p['k'] == 'otak' and re.search('gyrus|Cerebell|Pons|Medulla|lobule|Midbrain', p['n']) and p['r'] < .1]
tambah('Brain', vox(br, .0025, 4, .25), 'otak', .02, 0, 0, ms='Otak', la='Encephalon'); print('jantung', Hm.volume * 1e6, 'otak', mesh(len(parts) - 1).volume * 1e6)
# sinus maksila (sumber tiada rongga)
def elip(c, r, sub=3): m = trimesh.creation.icosphere(sub); m.apply_scale(np.array(r)); m.apply_translation(c); return m
SM = {}
for s, x in (('r', -1), ('l', 1)):
    e = elip((x * .0275, 1.570, .058), (.0145, .0165, .0165)); SM[s] = tambah('Maxillary sinus', e, 'udara', -.42, .003, ms='Sinus maksila', la='Sinus maxillaris', s=s)
# gas usus normal
STM = mesh(get('Stomach')); 
def potong(m, org, nrm): return dari(jadi(m).trim_by_plane(nrm, float(np.dot(org, nrm))))
tambah('Gastric air bubble', ringkas(dari(jadi(STM).trim_by_plane([0, 1, 0], 1.197)), .8), 'gas', -.15, 0, 4, ms='Gelembung udara perut')
def bintik(m, n, r, seed, k=.82):
    r_ = np.random.default_rng(seed); q = m.copy(); P = []; b = m.bounds
    s, fi = trimesh.sample.sample_surface(m, n, seed=seed); ctr = s - m.face_normals[fi] * r * 1.1
    X = M.Manifold.batch_boolean([M.Manifold.sphere(r * r_.uniform(.7, 1.25), 14).scale([1, r_.uniform(.7, 1.2), 1]).translate([float(z) for z in c]) for c in ctr], M.OpType.Add); return dari(X ^ jadi(m))
for nm, ms, n, sd in (('Caecum and ascending colon', 'Gas dalam kolon menaik', 9, 1), ('Transverse colon', 'Gas dalam kolon melintang', 11, 2), ('Descending and sigmoid colon', 'Gas dalam kolon menurun', 10, 3), ('Rectum', 'Gas dalam rektum', 3, 4)):
    key = [k for k in ID if k[0] == nm][0]; tambah('Bowel gas (' + nm.lower() + ')', bintik(mesh(ID[key]), n, .017, sd), 'gas', -.165, .0006, ms=ms)

# ---------- 3. corak salur paru (bercabang secara prosedur di dalam lobus) ----------
LB = {(n, s): i for (n, s), i in ID.items() if 'lobe of' in n}
def tiub(a_, b_, r0, r1, k=5):
    d = b_ - a_; l = np.linalg.norm(d); d = d / l; u = np.cross(d, [.3, .9, .2]); u /= np.linalg.norm(u); w = np.cross(d, u); t = np.arange(k) / k * 2 * np.pi; c = np.outer(np.cos(t), u) + np.outer(np.sin(t), w)
    v = np.vstack([a_ + c * r0, b_ + c * r1, [a_], [b_]]); f = []
    for i in range(k): j = (i + 1) % k; f += [[i, j, k + i], [j, k + j, k + i], [2 * k, j, i], [2 * k + 1, k + i, k + j]]
    return v, np.array(f)
def pokok(m, hil, n, r0, seed):
    r = np.random.default_rng(seed); T_ = m.sample(n * 3) if 0 else trimesh.sample.volume_mesh(m, n * 6)[:n]; T_ = T_[np.argsort(np.linalg.norm(T_ - hil, axis=1))]
    P = [hil]; par = [-1]
    for q in T_:  # sambung kepada nod yang memberi laluan pendek dari hilum
        X = np.array(P); D = np.linalg.norm(X - q, axis=1); dep = np.linalg.norm(X - hil, axis=1); j = int(np.argmin(D + .35 * np.array(L_)[:len(P)])) if len(P) > 1 else 0
        if len(P) == 1: L_ = [0.]
        L_.append(L_[j] + D[j]); P.append(q); par.append(j)
    fl = np.ones(len(P)); 
    for i in range(len(P) - 1, 0, -1): fl[par[i]] += fl[i]
    R = r0 * (fl / fl[0]) ** .40; V, F, o = [], [], 0
    for i in range(1, len(P)):
        a_, b_ = P[par[i]], P[i]; 
        if np.linalg.norm(b_ - a_) < 1e-4: continue
        v, f = tiub(a_, b_, max(R[i], .00034) * 1.05, max(R[i], .00034) * .8); V.append(v); F.append(f + o); o += len(v)
    return T(np.vstack(V), np.vstack(F))
HL = {'r': np.array([-.030, 1.325, -.012]), 'l': np.array([.034, 1.330, -.008])}; TANDA = {}
np.random.seed(3)
for (n, s), i in LB.items():
    m = mesh(i); c = m.center_mass; h = HL[s] + (c - HL[s]) * .12; k = tambah('Lung markings (' + n.replace(' lobe of', '').lower() + ')', pokok(m, h, 210, .0036, 5), 'vasparu', .42, 0, 3, ms='Corak salur paru', s=s); TANDA[(n, s)] = k

NORMAL = len(parts); print('normal', NORMAL)

# ================= 4. KES ABNORMAL =================
KES = {}
def kes(id, **o): KES[id] = dict(show=[], hide=[], move=[], mu={}, **o); return KES[id]
def tunjuk(id, n, m, mu, sh=0., t=0, limb=0, ms=None, k='penyakit', w=None, la=None):
    i = tambah(n, m, k, mu, sh, t, limb, w, ms, la, 'kes', None, id); KES[id]['show'].append(i); return i
def pilih(f): return [i for i in range(NORMAL) if f(parts[i], mesh(i))]
def putar(ax, deg): ax = np.array(ax, float); ax /= np.linalg.norm(ax); q = np.sin(np.radians(deg) / 2) * ax; return [*map(float, q), float(np.cos(np.radians(deg) / 2))]
def gerak(id, sel, t=(0, 0, 0), q=(0, 0, 0, 1), piv=(0, 0, 0)): KES[id]['move'].append(dict(p=[int(i) for i in sel], t=[float(x) for x in t], q=list(q), c=[float(x) for x in piv]))
def gumpal(c, r, n, seed, br=.45, rm=.6):  # jisim berketul
    r_ = np.random.default_rng(seed); c = np.array(c, float); S = [M.Manifold.sphere(r * rm, 18).translate(list(c))]
    for _ in range(n): d = r_.normal(size=3); d /= np.linalg.norm(d); S.append(M.Manifold.sphere(r * r_.uniform(br * .6, br), 12).translate([float(z) for z in c + d * r * r_.uniform(.4, .85)]))
    return M.Manifold.batch_boolean(S, M.OpType.Add)
def bising(m, amp, f, seed):
    q = m.copy(); r_ = np.random.default_rng(seed); K = r_.normal(size=(6, 3)) * f; ph = r_.uniform(0, 6.3, 6); q.vertices = q.vertices + q.vertex_normals * (np.sin(q.vertices @ K.T + ph).sum(1) / 6 * amp)[:, None]; return q
def patah(m, org, nrm, jag=.002, seed=1):
    """belah tulang dengan satah bergerigi -> (atas, bawah) mengikut nrm"""
    nrm = np.array(nrm, float); nrm /= np.linalg.norm(nrm); N = 60; W_ = .30; r_ = np.random.default_rng(seed); x = np.linspace(-W_ / 2, W_ / 2, N); h = ND.gaussian_filter(r_.normal(size=(N, N)), .7); h = h / h.std() * jag * .6
    X, Y = np.meshgrid(x, x, indexing='ij'); v = np.vstack([np.c_[X.ravel(), Y.ravel(), h.ravel()], np.c_[X.ravel(), Y.ravel(), np.full(N * N, .6)]]); f = []; I_ = lambda i, j, k: k * N * N + i * N + j
    for i in range(N - 1):
        for j in range(N - 1):
            a_, b_, c_, d_ = I_(i, j, 0), I_(i + 1, j, 0), I_(i + 1, j + 1, 0), I_(i, j + 1, 0); f += [[a_, c_, b_], [a_, d_, c_]]; a_, b_, c_, d_ = I_(i, j, 1), I_(i + 1, j, 1), I_(i + 1, j + 1, 1), I_(i, j + 1, 1); f += [[a_, b_, c_], [a_, c_, d_]]
    for i in range(N - 1):
        for e, fl in ((0, 0), (N - 1, 1)):
            a_, b_ = I_(i, e, 0), I_(i + 1, e, 0); c_, d_ = I_(i, e, 1), I_(i + 1, e, 1); f += [[a_, b_, d_], [a_, d_, c_]] if not fl else [[a_, d_, b_], [a_, c_, d_]]
            a_, b_ = I_(e, i, 0), I_(e, i + 1, 0); c_, d_ = I_(e, i, 1), I_(e, i + 1, 1); f += [[a_, d_, b_], [a_, c_, d_]] if not fl else [[a_, b_, d_], [a_, d_, c_]]
    K = T(v, f); K.invert() if K.volume < 0 else None; z = nrm; u = np.cross(z, [.31, .22, .9]); u /= np.linalg.norm(u); w = np.cross(z, u); R = np.eye(4); R[:3, 0] = u; R[:3, 1] = w; R[:3, 2] = z; R[:3, 3] = org; K.apply_transform(R); k = jadi(K); s = jadi(m); a_, b_ = s ^ k, s - k
    ps = [(c, 1) for c in a_.decompose()] + [(c, 0) for c in b_.decompose()]; q = [[], []]
    for c, w0 in ps: v_ = c.to_mesh().vert_properties[:, :3].mean(0); d_ = float((v_ - org) @ nrm); q[0 if (d_ > .012 or (w0 and d_ > -.012)) else 1].append(c)
    a_, b_ = (M.Manifold.batch_boolean(x, M.OpType.Add) for x in q); assert not a_.is_empty() and not b_.is_empty(); return dari(a_), dari(b_)
BN = lambda i: (parts[i]['mu'], parts[i]['sh'])
def pecah(id, i, org, nrm, jag=.002, seed=1, gmove=None, nama=None):
    """ganti tulang i dengan dua serpihan; kembalikan id (atas, bawah)"""
    a_, b_ = patah(mesh(i), org, nrm, jag, seed); p = parts[i]; KES[id]['hide'].append(i); o = []
    for m, sx, sm in ((a_, 'proximal fragment', 'serpihan proksimal'), (b_, 'distal fragment', 'serpihan distal')):
        o.append(tunjuk(id, f"{p['n']}, {sx}", m, *BN(i), limb=p['limb'], ms=(p['ms'] or p['n']) + ', ' + sm, k='tulang', w=np.full(len(m.vertices), float(V0[i][1].mean())), t=p['t']))
    return o
RL = [LB[k] for k in LB if k[1] == 'r']; LL = [LB[k] for k in LB if k[1] == 'l']; tn = lambda s: [TANDA[k] for k in TANDA if k[1] == s] + [i for i in range(NORMAL) if parts[i]['k'] == 'vasparu' and parts[i]['s'] == s and i not in TANDA.values()]
U = lambda ids: M.Manifold.batch_boolean([jadi(mesh(i)) for i in ids], M.OpType.Add)
RU, LU = U(RL), U(LL)
rul = LB[('Superior lobe of right lung', 'r')]; rll = LB[('Inferior lobe of right lung', 'r')]; lul = LB[('Superior lobe of left lung', 'l')]; lll = LB[('Inferior lobe of left lung', 'l')]; rml = LB[('Middle lobe of right lung', 'r')]
JR = [i for i in range(NORMAL) if parts[i]['k'] == 'jantung']

# --- dada ---
kes('pneumonia'); s = jadi(mesh(rul)); tunjuk('pneumonia', 'Consolidated right upper lobe', dari(s), .085, 0, 3, ms='Lobus atas kanan yang padat')
tunjuk('pneumonia', 'Dense consolidation', dari(gumpal((-.062, 1.345, .015), .042, 26, 3) ^ s), .045, 0, 3, ms='Pemadatan tumpat')
KES['pneumonia']['mu'] = {str(i): -.11 for i in range(NORMAL) if parts[i]['k'] == 'saluran' and re.search('segmental bronchus of right lung \\(B(I|II|III)\\)|Right superior', parts[i]['n'])}
kes('tb'); r_ = np.random.default_rng(11)
B = [gumpal((-.052 + r_.normal() * .016, 1.388 + r_.normal() * .016, -.005 + r_.normal() * .02), r_.uniform(.005, .012), 7, k) for k in range(20)]; tunjuk('tb', 'Upper zone infiltrates', dari(M.Manifold.batch_boolean(B, M.OpType.Add) ^ s), .075, 0, 3, ms='Infiltrat zon atas')
cv = np.array([-.060, 1.378, .0]); luar = bising(elip(cv, (.021, .023, .021)), .003, 140, 2); dlm = bising(elip(cv, (.0145, .0165, .015)), .0022, 170, 5); tunjuk('tb', 'Cavity wall', luar, .15, .001, 3, ms='Dinding kaviti'); tunjuk('tb', 'Air inside the cavity', dlm, -.175, .001, 3, ms='Udara dalam kaviti')
B = [gumpal((.055 + r_.normal() * .014, 1.392 + r_.normal() * .012, r_.normal() * .018), r_.uniform(.004, .008), 6, 40 + k) for k in range(9)]; tunjuk('tb', 'Left apical infiltrates', dari(M.Manifold.batch_boolean(B, M.OpType.Add) ^ jadi(mesh(lul))), .07, 0, 3, ms='Infiltrat apeks kiri')
# efusi: permukaan meniskus, tinggi di lateral
kes('effusion'); xs = np.linspace(-.01, .16, 40); zs = np.linspace(-.12, .13, 40); X, Z = np.meshgrid(xs, zs, indexing='ij'); 
def bawah(hf):
    n1, n2 = X.shape; v = np.vstack([np.c_[X.ravel(), hf.ravel(), Z.ravel()], np.c_[X.ravel(), np.full(n1 * n2, 1.0), Z.ravel()]]); f = []; I_ = lambda i, j, k: k * n1 * n2 + i * n2 + j
    for i in range(n1 - 1):
        for j in range(n2 - 1): a_, b_, c_, d_ = I_(i, j, 0), I_(i + 1, j, 0), I_(i + 1, j + 1, 0), I_(i, j + 1, 0); f += [[a_, c_, b_], [a_, d_, c_]]; a_, b_, c_, d_ = I_(i, j, 1), I_(i + 1, j, 1), I_(i + 1, j + 1, 1), I_(i, j + 1, 1); f += [[a_, b_, c_], [a_, c_, d_]]
    for i in range(n1 - 1): a_, b_, c_, d_ = I_(i, 0, 0), I_(i + 1, 0, 0), I_(i, 0, 1), I_(i + 1, 0, 1); f += [[a_, b_, d_], [a_, d_, c_]]; a_, b_, c_, d_ = I_(i, n2 - 1, 0), I_(i + 1, n2 - 1, 0), I_(i, n2 - 1, 1), I_(i + 1, n2 - 1, 1); f += [[a_, d_, b_], [a_, c_, d_]]
    for j in range(n2 - 1): a_, b_, c_, d_ = I_(0, j, 0), I_(0, j + 1, 0), I_(0, j, 1), I_(0, j + 1, 1); f += [[a_, d_, b_], [a_, c_, d_]]; a_, b_, c_, d_ = I_(n1 - 1, j, 0), I_(n1 - 1, j + 1, 0), I_(n1 - 1, j, 1), I_(n1 - 1, j + 1, 1); f += [[a_, b_, d_], [a_, d_, c_]]
    q = T(v, f); q.invert() if q.volume < 0 else None; return jadi(q)
lc = np.array([.062, -.005]); rad = np.sqrt(((X - lc[0]) / .066) ** 2 + ((Z - lc[1]) / .088) ** 2); hf = 1.262 + .055 * np.clip(rad, 0, 1.15) ** 5; q = dari(LU ^ bawah(hf)); tunjuk('effusion', 'Pleural fluid', q, .137, 0, 0, ms='Cecair pleura'); print('efusi', q.volume * 1e6)
# pneumotoraks tekanan
kes('pneumothorax'); tunjuk('pneumothorax', 'Air in the pleural space', dari(RU), -.022, .0004, 0, ms='Udara dalam rongga pleura')
c = HL['r'] + [-.006, -.012, 0]; m = bising(dari(RU), 0, 1, 1); m.vertices = c + (m.vertices - c) * [.40, .52, .46]; tunjuk('pneumothorax', 'Collapsed right lung', bising(m, .003, 70, 4), .105, .0012, 0, ms='Paru kanan yang kempis'); KES['pneumothorax']['hide'] += tn('r')
tr = pilih(lambda p, m: p['n'] in ('Trachea', 'Oesophagus') or p['k'] == 'jantung' or 'main bronchus' in p['n']); gerak('pneumothorax', tr, (.022, 0, 0))
# kegagalan jantung
kes('chf'); gerak('chf', JR, (.010, -.004, .002)); KES['chf']['hide'] += [HI]; m = Hm.copy(); cc = np.array([.004, 1.300, .03]); m.vertices = cc + (m.vertices - cc) * [1.62, 1.22, 1.3]; tunjuk('chf', 'Enlarged heart', m, .035, 0, 1, ms='Jantung membesar', k='jantung')
r_ = np.random.default_rng(5)
for s_, u in (('r', RU), ('l', LU)):
    sg = -1 if s_ == 'r' else 1; B = [gumpal((sg * (.045 + abs(r_.normal()) * .026), 1.315 + r_.normal() * .03, r_.normal() * .028), r_.uniform(.007, .015), 7, 60 + k) for k in range(26)]; tunjuk('chf', 'Perihilar oedema', dari(M.Manifold.batch_boolean(B, M.OpType.Add) ^ u), .042, 0, 3, ms='Edema sekitar hilum')
    V, F, o = [], [], 0  # garis Kerley B
    for y in np.arange(1.212, 1.275, .0085):
        w_ = [x for x in np.linspace(.09, .14, 60) if mesh(rll if s_ == 'r' else lll).ray.contains_points([[sg * x, y, -.01]])[0]]
        if not w_: continue
        x1 = max(w_); v, f = tiub(np.array([sg * (x1 - .017), y + .001, -.01]), np.array([sg * x1, y, -.01]), .0008, .0008); v[:, 2] = (v[:, 2] + .01) * 9 - .01; V.append(v); F.append(f + o); o += len(v)
    if V: tunjuk('chf', 'Kerley B lines', T(np.vstack(V), np.vstack(F)), .11, 0, 0, ms='Garis Kerley B')
hf2 = 1.215 + .05 * np.clip(rad, 0, 1.15) ** 5; q = LU ^ bawah(hf2); tunjuk('chf', 'Small left effusion', dari(q), .13, 0, 0, ms='Efusi kecil kiri')
# jisim paru
kes('mass'); c = (.068, 1.365, .018); m = dari(gumpal(c, .0165, 30, 8, .4, .85)); tunjuk('mass', 'Lung mass', m, .17, .0008, 3, ms='Jisim paru'); V, F, o = [], [], 0; r_ = np.random.default_rng(2)
for _ in range(34): d = r_.normal(size=3); d /= np.linalg.norm(d); v, f = tiub(np.array(c) + d * .012, np.array(c) + d * r_.uniform(.020, .030), .0011, .0002); V.append(v); F.append(f + o); o += len(v)
tunjuk('mass', 'Spiculated margin', T(np.vstack(V), np.vstack(F)), .16, 0, 3, ms='Tepi berduri')
# COPD
kes('copd'); DIA = [i for i in range(NORMAL) if parts[i]['n'] == 'Diaphragm']
for ids, ns in ((RL, 'r'), (LL, 'l')):
    m = dari(RU if ns == 'r' else LU); v = m.vertices.copy(); cx = -.066 if ns == 'r' else .066; rr = np.hypot((v[:, 0] - cx) / .062, v[:, 2] / .09); tg = 1.168 + .012 * np.clip(1 - rr ** 2, 0, 1); q = (v[:, 1] < 1.285) & (m.vertex_normals[:, 1] < -.12); v[:, 1] = np.where(q, np.minimum(v[:, 1], tg), v[:, 1]); m.vertices = v
    KES['copd']['hide'] += ids; tunjuk('copd', 'Over-inflated ' + ('right' if ns == 'r' else 'left') + ' lung', m, -.15, .0005, 3, ms='Paru terlebih kembang', k='paru')
for k in LB: KES['copd']['mu'][str(TANDA[k])] = .07
KES['copd']['hide'] += [HI] + DIA; gerak('copd', pilih(lambda p, m: p['n'] in ('Liver', 'Stomach', 'Spleen', 'Gastric air bubble', 'Gallbladder') or p['n'] == 'Transverse colon'), (0, -.034, 0)); m = Hm.copy(); cc = np.array([.018, 1.33, .03]); m.vertices = cc + (m.vertices - cc) * [.74, 1.14, .9]; tunjuk('copd', 'Narrow vertical heart', m, .035, 0, 1, ms='Jantung tirus menegak', k='jantung')
r_ = np.random.default_rng(9); B = []
for sg, u in ((-1, RU), (1, LU)):
    X_ = [M.Manifold.sphere(r_.uniform(.008, .016), 16).translate([sg * r_.uniform(.03, .075), r_.uniform(1.365, 1.41), r_.uniform(-.03, .03)]) for _ in range(6)]; B.append(M.Manifold.batch_boolean(X_, M.OpType.Add) ^ u)
tunjuk('copd', 'Bullae', dari(B[0] + B[1]), -.012, .0022, 3, ms='Bula')
# udara bebas bawah diafragma
kes('freeair'); lv = jadi(mesh(get('Liver'))); q = lv - lv.translate([.001, -.0125, 0]); q = q ^ M.Manifold.cube([.13, .1, .2]).translate([-.135, 1.231, -.08]); tunjuk('freeair', 'Free air under the right diaphragm', dari(q), -.21, .0003, 4, ms='Udara bebas bawah diafragma kanan')
q = jadi(STM); q = q - q.translate([0, -.0075, 0]); q = q ^ M.Manifold.cube([.1, .05, .15]).translate([.02, 1.2145, -.03]); tunjuk('freeair', 'Free air under the left diaphragm', dari(q.translate([0, .007, 0])), -.17, .0003, 4, ms='Udara bebas bawah diafragma kiri')
# patah rusuk
kes('ribfx')
for n, y, dz, sd in (('Sixth rib', 1.262, .0035, 1), ('Seventh rib', 1.226, .005, 2), ('Eighth rib', 1.190, .0035, 3)):
    i = get(n, 'l'); m = mesh(i); v = m.vertices; k = v[np.argmax(v[:, 0] - .15 * np.abs(v[:, 2] + .012))]; o = pecah('ribfx', i, k, (.25, -.25, -1), .0016, sd); piv = k; gerak('ribfx', [o[1]], (-dz, -dz * 1.1, 0), putar((0, 1, 0), 2.0), piv)

# --- abdomen ---
kes('sbo'); arc = []
def usus(c, R1, R2, a0, a1, r, z, tilt=0):
    t = np.radians(np.linspace(a0, a1, 40)); return np.c_[c[0] + R1 * np.cos(t), c[1] + R2 * np.sin(t) + tilt * np.cos(t), np.full(40, z)], r
LP = [usus((.002, 1.052), .062, .038, 200, -20, .0165, .055), usus((-.004, 1.012), .056, .036, 195, -15, .0165, .062), usus((.012, .972), .050, .034, 200, -10, .0155, .058), usus((.055, 1.085), .032, .024, 210, -30, .0145, .05), usus((-.04, .955), .026, .022, 200, -20, .014, .045)]
gs, fl, vv, ff, o = [], [], [], [], 0
for P_, r in LP:
    X_ = [M.Manifold.sphere(r, 20).translate([float(z) for z in q]) for q in P_]; q = M.Manifold.batch_boolean([M.Manifold.hull(a_ + b_) for a_, b_ in zip(X_[:-1], X_[1:])], M.OpType.Add); cut = float(P_[:, 1].min() + .012); gs.append(q.trim_by_plane([0, 1, 0], cut)); fl.append(q.trim_by_plane([0, -1, 0], -cut))
    for j in range(2, 39, 2):  # valvulae conniventes
        d = P_[min(j + 1, 39)] - P_[j - 1]; d /= np.linalg.norm(d); 
        if P_[j, 1] - r * .5 < cut: continue
        u = np.cross(d, [0, 0, 1.]); w_ = np.array([0, 0, 1.]); 
        ring = [P_[j] + r * .97 * (np.cos(t) * u + np.sin(t) * w_) for t in np.linspace(0, 2 * np.pi, 13)]
        for a_, b_ in zip(ring[:-1], ring[1:]): v, f = tiub(a_, b_, .00075, .00075, 4); vv.append(v); ff.append(f + o); o += len(v)
tunjuk('sbo', 'Dilated gas-filled small bowel', dari(M.Manifold.batch_boolean(gs, M.OpType.Add)), -.15, .0014, 0, ms='Usus kecil kembung berisi gas'); tunjuk('sbo', 'Fluid levels', dari(M.Manifold.batch_boolean(fl, M.OpType.Add)), .03, 0, 0, ms='Paras cecair'); tunjuk('sbo', 'Valvulae conniventes', T(np.vstack(vv), np.vstack(ff)), .2, 0, 0, ms='Valvulae conniventes')
KES['sbo']['hide'] += [i for i in range(NORMAL) if parts[i]['n'].startswith('Bowel gas')]
kes('stone'); m = mesh(get('Renal pelvis', 'l')); q = vox([m], .0012, 1, .5); tunjuk('stone', 'Staghorn calculus', bising(q, .0012, 400, 1), .62, .02, 4, ms='Batu karang tanduk rusa (staghorn)')
v = mesh(get('Ureter', 'r')).vertices; k = v[np.argmin(np.abs(v[:, 1] - 1.012))]; tunjuk('stone', 'Ureteric stone', bising(elip(k, (.0031, .0046, .0031), 2), .0006, 900, 3), .95, .03, 0, ms='Batu ureter')
kes('gallstones'); gb = mesh(get('Gallbladder')); c = gb.center_mass; r_ = np.random.default_rng(4); GP = [c + np.array(d) for d in ([-.004, -.010, .006], [.004, -.011, .014], [-.002, -.004, -.002], [.005, -.003, .006], [-.006, -.013, .015], [.001, .004, -.010])]
sh_, co = [], []
for q in GP: r = r_.uniform(.0040, .0056); sh_.append(bising(elip(q, (r, r, r), 2), .0004, 700, 4)); co.append(elip(q, (r * .72,) * 3, 2))
tunjuk('gallstones', 'Gallstones (calcified rim)', trimesh.util.concatenate(sh_), .55, .012, 4, ms='Batu hempedu (tepi berkalsium)'); tunjuk('gallstones', 'Stone centres', trimesh.util.concatenate(co), -.42, 0, 4, ms='Bahagian tengah batu')

# --- kepala ---
kes('skullfx'); pb = [mesh(ID[k]) for k in ID if k[0] == 'Parietal bone' and k[1] == 'r'][0]; ty = np.linspace(0, 1, 26); r_ = np.random.default_rng(6); V, F, o = [], [], 0; path = []
W_ = np.c_[np.full(26, -.09), 1.606 + ty * .070, .022 - ty * .078] + np.c_[np.zeros(26), ND.gaussian_filter1d(r_.normal(size=26), 1) * .004, ND.gaussian_filter1d(r_.normal(size=26), 1) * .004]
loc, _, _ = trimesh.proximity.closest_point(trimesh.util.concatenate([pb, mesh(get('Temporal bone', 'r'))]), W_)
for a_, b_ in zip(loc[:-1], loc[1:]): 
    if np.linalg.norm(b_ - a_) < 1e-4: continue
    v, f = tiub(a_, b_, .00085, .00085, 6); ctr = (a_ + b_) / 2; v[:, 0] = ctr[0] + (v[:, 0] - ctr[0]) * 5; V.append(v); F.append(f + o); o += len(v)
tunjuk('skullfx', 'Fracture line', T(np.vstack(V), np.vstack(F)), -.55, 0, 0, ms='Garis patah')
kes('sinusitis'); KES['sinusitis']['hide'].append(SM['r']); e = jadi(mesh(SM['r'])); tunjuk('sinusitis', 'Fluid in the right maxillary sinus', dari(e.trim_by_plane([0, -1, 0], -1.5725)), .03, .001, 0, ms='Cecair dalam sinus maksila kanan'); tunjuk('sinusitis', 'Remaining air', dari(e.trim_by_plane([0, 1, 0], 1.5725)), -.42, .003, 0, ms='Baki udara', k='udara')

# --- tulang belakang ---
vt = lambda n: get([k[0] for k in ID if k[0] == 'Vertebra ' + n or k[0].endswith('(' + n + ')')][0])
kes('cspine'); atas = pilih(lambda p, m: p['k'] in ('tulang', 'udara', 'otak') and p['limb'] == 0 and m.centroid[1] > 1.473 and not re.search('Vertebra C(6|7)', p['n']) or p['n'] in ('Vertebra C5', 'Hyoid bone')); piv = np.array([0, 1.468, -.018]); gerak('cspine', atas, (0, 0, .0072), putar((1, 0, 0), 5), piv)
def ubah(id, i, fn, sx, sm, tag=True):
    m = mesh(i).copy(); m.vertices = fn(np.asarray(m.vertices)); KES[id]['hide'].append(i); p = parts[i]; return tunjuk(id, p['n'] + sx, m, *BN(i), limb=p['limb'], ms=(p['ms'] or p['n']) + sm, k='penyakit' if tag else p['k'], t=p['t'], la=p['la'])
kes('compression')
def baji(v): 
    v = v.copy(); y0 = 1.0915; w_ = np.clip((v[:, 2] + .030) / .042, 0, 1); d = np.clip(v[:, 1] - y0, 0, None); v[:, 1] -= d * .52 * w_; v[:, 2] += w_ * .0025; return v
ubah('compression', vt('L1'), baji, ', wedge fracture', ', patah baji'); up = pilih(lambda p, m: p['k'] in ('tulang', 'rawan') and p['limb'] == 0 and m.centroid[1] > 1.12 and p['n'] != 'Vertebra L1' and not re.search('Hip|Sacr', p['n']) and not re.search('Clav|Scap', p['n'])); gerak('compression', up, (0, -.003, 0), putar((1, 0, 0), 7), (0, 1.115, -.045))
kes('scoliosis')
def bengkok(v):
    v = v.copy(); y = v[:, 1]; t = np.clip((y - .985) / (1.44 - .985), 0, 1); amp = .034 * np.sin(np.pi * np.clip((t - .30) / .70, 0, 1)) - .017 * np.sin(np.pi * np.clip(t / .38, 0, 1)); sl = np.gradient; rot = np.radians(-20) * np.sin(np.pi * np.clip((t - .30) / .70, 0, 1)) + np.radians(12) * np.sin(np.pi * np.clip(t / .38, 0, 1)); zc = -.045; x, z = v[:, 0], v[:, 2] - zc; v[:, 0] = x * np.cos(rot) + z * np.sin(rot) - amp; v[:, 2] = -x * np.sin(rot) + z * np.cos(rot) + zc; return v
for i in pilih(lambda p, m: re.match(r'Vertebra (T|L)', p['n']) is not None or ' rib' in p['n']):
    m = mesh(i); vv_ = re.match('Vertebra', parts[i]['n']); yy = m.vertices[np.abs(m.vertices[:, 0]) < .05, 1]
    if vv_:
        c = m.centroid; ymid = np.array([[0, c[1], -.045]]); 
        def fn(v, c=c):
            q = v.copy(); hold = q[:, 1].copy(); q[:, 1] = c[1]; w = bengkok(q); w[:, 1] = hold; e1, e2 = bengkok(np.array([[0, c[1] - .012, -.045], [0, c[1] + .012, -.045]])); th = np.arctan2(e2[0] - e1[0], .024); cx = (e1[0] + e2[0]) / 2; x, y = w[:, 0] - cx, w[:, 1] - c[1]; w[:, 0] = cx + x * np.cos(th) + y * np.sin(th); w[:, 1] = c[1] - x * np.sin(th) + y * np.cos(th); return w
        ubah('scoliosis', i, fn, ' (curved)', ' (melengkung)')
    else:
        hd = m.vertices[np.argmin(np.abs(m.vertices[:, 0]))][1]
        def fr(v, hd=hd): q = v.copy(); hold = q[:, 1].copy(); q[:, 1] = hd; w = bengkok(q); w[:, 1] = hold; k_ = np.clip(1 - (np.abs(v[:, 0]) / .16) ** 2, 0, 1); return v + (w - v) * (.55 + .45 * k_)[:, None]
        ubah('scoliosis', i, fr, ' (rotated)', ' (berputar)', False)
kes('listhesis'); gerak('listhesis', [vt('L4')], (0, -.001, .0085))
for n, d in (('L3', .0078), ('L2', .0062), ('L1', .004), ('T12', .002)): gerak('listhesis', [vt(n)], (0, -.001, d))

# --- anggota atas (kanan) ---
LENG = lambda y=9: pilih(lambda p, m: p['limb'] == 2 and p['k'] in ('tulang', 'rawan') and m.centroid[1] < y)
kes('shoulder'); gerak('shoulder', LENG(), (.030, -.034, .022), putar((0, 0, 1), -9), (-.165, 1.385, -.03)); KES['shoulder']['move'][-1]['soft'] = 1
hum = get('Humerus', 'r'); 
kes('clavicle'); i = get('Clavicle', 'r'); v = mesh(i).vertices; k = v[np.abs(v[:, 0] + .078) < .003].mean(0); o = pecah('clavicle', i, k, (1, .25, 0), .002, 3); gerak('clavicle', [o[0]], (0, .0085, 0), putar((0, 0, 1), -5), k); gerak('clavicle', [o[1]], (.006, -.004, 0), putar((0, 0, 1), 4), k)
def pusat(i, y, tol=.004): v = mesh(i).vertices; q = v[np.abs(v[:, 1] - y) < tol]; q = q if len(q) > 5 else v[np.argsort(np.abs(v[:, 1] - y))[:12]]; return (q.min(0) + q.max(0)) / 2
rad_, uln = get('Radius', 'r'), get('Ulna', 'r')
kes('forearm'); kr, ku = pusat(rad_, .985), pusat(uln, .970); a1 = pecah('forearm', rad_, kr, (.05, 1, .15), .003, 5); a2 = pecah('forearm', uln, ku, (-.1, 1, .1), .003, 6); ds = LENG(.865) + [a1[1], a2[1]]; gerak('forearm', ds, (.007, .006, .003), putar((0, 0, 1), -11), kr)
kes('colles'); k = pusat(rad_, .879); o = pecah('colles', rad_, k, (.06, 1, .12), .0022, 7); hand = LENG(.862)
# dorsal = arah belakang tangan; ditentukan daripada kedudukan tapak (pisiform di sisi palmar)
pis = mesh(get('Pisiform bone', 'r')).centroid; tri = mesh(get('Triquetrum bone', 'r')).centroid; dor = tri - pis; dor[1] = 0; dor /= np.linalg.norm(dor); ax = np.cross([0, 1, 0], dor); gerak('colles', hand + [o[1]], dor * .0065 + [0, .0045, 0], putar(ax, -19), k)
v = mesh(uln).vertices; tip = v[np.argmin(v[:, 1])]; KESU = pecah('colles', uln, tip + [0, .0045, 0], (.1, 1, 0), .0006, 2); gerak('colles', [KESU[1]], (-.003, -.0025, 0))
kes('boxer'); i = get('Fifth metacarpal bone', 'r'); k = pusat(i, .7925); o = pecah('boxer', i, k, (.1, 1, 0), .0012, 8); fing = pilih(lambda p, m: p['limb'] == 2 and 'fifth finger' in p['n']); gerak('boxer', [o[1]], -dor * .0022 + [0, .0022, 0], putar(ax, 34), k)
jt = mesh(i).vertices; jt = jt[np.argmin(jt[:, 1])]; R_ = trimesh.transformations.rotation_matrix(np.radians(34), ax, k); jn = (R_ @ np.r_[jt, 1])[:3] - dor * .0022 + [0, .0022, 0]; gerak('boxer', fing, jn - jt, putar(ax, 13), jt)

# --- pelvis, pinggul, kaki (kanan) ---
fem, tib, fib, pat = get('Femur', 'r'), get('Tibia', 'r'), get('Fibula', 'r'), get('Patella', 'r'); KAKI = pilih(lambda p, m: p['limb'] == 4 and p['k'] in ('tulang', 'rawan') and p['n'] != 'Femur')
v = mesh(fem).vertices; hd = v[(v[:, 1] > .84) & (v[:, 0] > -.085)]; HC = np.array([hd[:, 0].max() - .0243, hd[:, 1].max() - .0243, (hd[:, 2].min() + hd[:, 2].max()) / 2]); print('pusat kepala femur', HC, hd.max(0))
kes('hipfx'); nk = np.array([-.0925, .846, -.012]); o = pecah('hipfx', fem, nk, (.80, .60, .1), .002, 9); gerak('hipfx', KAKI + [o[1]], (-.004, .017, -.002), putar((0, 1, 0), -24), (-.105, .83, -.02))
kes('hipoa'); gerak('hipoa', KAKI + [fem], (.0010, .0034, 0)); r_ = np.random.default_rng(3); B = []
for a_ in np.linspace(20, 175, 9): t = np.radians(a_); B.append(gumpal(HC + np.array([-np.cos(t) * .0265, np.sin(t) * .0262 + .002, r_.normal() * .006]), r_.uniform(.0022, .0042), 5, int(a_)))
B += [gumpal(HC + np.array([-.027, .016, .004]), .0058, 9, 1), gumpal(HC + np.array([.016, -.022, .006]), .0048, 9, 2)]; tunjuk('hipoa', 'Osteophytes and sclerosis', dari(M.Manifold.batch_boolean(B, M.OpType.Add)), .24, .012, 0, 4, ms='Osteofit dan sklerosis', w=None); V0[len(parts) - 1] = (V0[len(parts) - 1][0], np.zeros(len(V0[len(parts) - 1][0].vertices)))
tunjuk('hipoa', 'Subchondral cysts', trimesh.util.concatenate([elip(HC + d, (.0036,) * 3, 2) for d in (np.array([-.006, .021, .002]), np.array([.005, .024, -.004]))]), -.22, .003, 0, ms='Sista subkondral')
KN = np.array(RIG['llr']['p']); vt_ = mesh(tib).vertices; top = vt_[vt_[:, 1] > .418]; xm, xl = top[:, 0].max(), top[:, 0].min(); print('dataran tibia', xm, xl, top[:, 2].min(), top[:, 2].max())
kes('kneeoa'); dist = [i for i in KAKI if i != pat]; gerak('kneeoa', dist, (0, .0022, 0), putar((0, 0, 1), -3.2), (xl + .008, .432, -.028)); B = []; r_ = np.random.default_rng(8)
for x, y in ((xm + .0005, .426), (xm + .001, .444), (xl - .0005, .427), (xl + .001, .446)):
    for z in (-.044, -.032, -.018): B.append(gumpal((x + r_.normal() * .0008, y + r_.normal() * .001, z), .0036, 7, int(1e4 * abs(x)) + int(z * 1e4) % 97))
tunjuk('kneeoa', 'Osteophytes', dari(M.Manifold.batch_boolean(B, M.OpType.Add)), .24, .02, 0, 4, ms='Osteofit', w=None); V0[len(parts) - 1] = (V0[len(parts) - 1][0], np.zeros(len(V0[len(parts) - 1][0].vertices))); tunjuk('kneeoa', 'Subchondral sclerosis', elip(((xm - .012), .4275, -.028), (.013, .0024, .017)), .42, 0, 0, 4, ms='Sklerosis subkondral'); 
kes('patella'); c = pusat(pat, .444); o = pecah('patella', pat, c, (0, 1, .08), .0015, 4); gerak('patella', [o[0]], (0, .0085, .001)); gerak('patella', [o[1]], (0, -.004, 0))
ANK = lambda y: pilih(lambda p, m: p['limb'] == 4 and p['k'] == 'tulang' and m.centroid[1] < y)
kes('tibfib'); kt, kf = pusat(tib, .215), pusat(fib, .235); o1 = pecah('tibfib', tib, kt, (.45, .85, .2), .0035, 1); o2 = pecah('tibfib', fib, kf, (-.35, .9, 0), .0025, 2); gerak('tibfib', ANK(.1) + [o1[1], o2[1]], (-.010, .008, -.004), putar((0, 0, 1), -7), kt)
kes('ankle'); k = pusat(fib, .090); o = pecah('ankle', fib, k, (-.45, .75, .55), .0015, 5); gerak('ankle', [o[1]], (-.0045, .003, -.003), putar((0, 0, 1), -4), k); tal = ANK(.074); gerak('ankle', tal, (-.0042, 0, 0))
v = mesh(tib).vertices; med = v[(v[:, 1] < .09)]; tp = med[np.argmin(med[:, 1])]; print('maleolus medial', tp); o = pecah('ankle', tib, tp + [0, .0125, 0], (-.45, .85, 0), .001, 6); gerak('ankle', [o[1]], (.001, -.0035, 0), putar((0, 0, 1), 6), tp + [0, .012, 0])
kes('mt5'); i = get('Fifth metatarsal bone', 'r'); v = mesh(i).vertices; b0 = v[np.argmin(v[:, 2])]; o = pecah('mt5', i, b0 + [0.004, 0, .0125], (.15, 0, 1), .0009, 3); gerak('mt5', [o[1]], (-.0022, 0, -.0032))

# ---------- 5. simpan ----------
# dedahan akhir untuk pengesahan
meta = []; out = {f: dict(P=[], N=[], W=[], L=[], I=[], nv=0, ni=0) for f in ('asas', 'otot', 'salur', 'kes')}
for i, p in enumerate(parts):
    m, w = V0[i]; w = np.ones(len(m.vertices)) if w is None or len(w) != len(m.vertices) else w; F = out[p['f']]
    if p['f'] == 'kes' and len(m.faces) > 1800: m = ringkas(m, max(.12, 1800 / len(m.faces)) if ('curved' in p['n'] or 'rotated' in p['n'] or 'fragment' in p['n'] and len(m.faces) < 9000) else min(1, max(.3, 4000 / len(m.faces)))); w = np.full(len(m.vertices), w.mean())
    n = np.nan_to_num(np.array(m.vertex_normals)); F['P'].append(np.asarray(m.vertices)); F['N'].append(n); F['W'].append(w); F['L'].append(np.full(len(m.vertices), i)); F['I'].append(np.asarray(m.faces) + F['nv']); F['nv'] += len(m.vertices)
    c = m.bounds.mean(0); p['i'] = [F['ni'], len(m.faces) * 3]; F['ni'] += len(m.faces) * 3; p['c'] = [round(float(x), 4) for x in c]; p['r'] = round(float(np.linalg.norm(m.vertices - c, axis=1).max()), 4); p['b'] = [round(float(x), 4) for x in m.extents / 2]; p['vol'] = round(float(m.volume * 1e6), 2); p['wt'] = int(m.is_watertight)
for f, F in out.items():
    np.vstack(F['P']).astype('<f4').tofile(f'{OUT}/{f}.p'); np.vstack(F['N']).astype('<f4').tofile(f'{OUT}/{f}.n'); np.concatenate(F['W']).astype('<f4').tofile(f'{OUT}/{f}.w'); np.concatenate(F['L']).astype('<u4').tofile(f'{OUT}/{f}.l'); np.vstack(F['I']).astype('<u4').tofile(f'{OUT}/{f}.i'); print(f, F['nv'], F['ni'] // 3)
json.dump(dict(parts=parts, kes=KES, rig=A['rig'], normal=NORMAL, dor=[float(x) for x in dor]), open(f'{OUT}/meta.json', 'w')); print('bahagian', len(parts), 'kes', len(KES))
