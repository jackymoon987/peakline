#!/usr/bin/env python3
"""Build models/rider.glb from Quaternius's CC0 Universal Animation Library mannequin.

Keeps the mesh and skeleton, drops animations and UVs, splits the body into clothing regions
(jacket, pants, boot, glove, face) by skin weights, and puffs the clothing out along the normals.
Usage: python3 tools/make-rider.py path/to/AnimationLibrary_Godot_Standard.gltf models/rider.glb
"""
import json, struct, sys, pathlib
import numpy as np

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
g = json.loads(src.read_text())
blob = (src.parent / g['buffers'][0]['uri']).read_bytes()
CT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def read(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = v.get('byteStride', dt.itemsize * n)
    raw = np.frombuffer(blob, np.uint8, count=stride * (a['count'] - 1) + dt.itemsize * n, offset=off)
    arr = np.lib.stride_tricks.as_strided(raw, (a['count'], dt.itemsize * n), (stride, 1)).copy()
    return arr.view(dt).reshape(a['count'], n)

skin = g['skins'][0]
jn = [g['nodes'][j]['name'] for j in skin['joints']]
def region_of(name, y):
    n = name.replace('DEF-', '')
    if n.startswith(('foot', 'toe')): return 'boot'
    if n.startswith(('hand', 'f_', 'thumb')): return 'glove'
    if n.startswith(('neck', 'head')): return 'face'
    if n.startswith(('thigh', 'shin')): return 'pants'
    if n.startswith('hips'): return 'pants' if y < 1.0 else 'jacket'
    return 'jacket'
PUFF = {'jacket': 0.03, 'pants': 0.02, 'boot': 0.025, 'glove': 0.012, 'face': 0.004}

pos, nor, jnt, wgt, idx = [], [], [], [], []
base = 0
for p in g['meshes'][0]['primitives']:
    A = p['attributes']
    P, N, J, W = read(A['POSITION']), read(A['NORMAL']), read(A['JOINTS_0']), read(A['WEIGHTS_0'])
    I = read(p['indices']).reshape(-1)
    pos.append(P); nor.append(N); jnt.append(J.astype(np.uint16)); wgt.append(W); idx.append(I + base); base += len(P)
P, N, J, W, I = map(np.concatenate, (pos, nor, jnt, wgt, idx))
W = W / W.sum(1, keepdims=True)

# per-vertex region by dominant joint, and a smooth puff amount from the weights
dom = J[np.arange(len(J)), W.argmax(1)]
vreg = [region_of(jn[d], P[i, 1]) for i, d in enumerate(dom)]
jpuff = np.array([PUFF[region_of(n, 1.2 if 'hips' in n else 0)] for n in jn])
puff = (W * jpuff[J]).sum(1)
# weld: vertices at the same spot (seams between the model's separate pieces) get one shared normal
# and one puff amount, so inflating the clothing doesn't open cracks
key = np.round(P / 0.002).astype(np.int64)
_, grp = np.unique(key, axis=0, return_inverse=True); grp = grp.reshape(-1)
ns = np.zeros((grp.max() + 1, 3)); np.add.at(ns, grp, N); ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-9
ps = np.zeros(grp.max() + 1); cnt = np.zeros(grp.max() + 1); np.add.at(ps, grp, puff); np.add.at(cnt, grp, 1)
N = ns[grp]; puff = (ps / cnt)[grp]
P = P + N * puff[:, None]

tris = I.reshape(-1, 3)
regions = ['jacket', 'pants', 'boot', 'glove', 'face']
out_bin = bytearray(); views = []; accs = []
def add(arr, target=None, typ=None, minmax=False):
    while len(out_bin) % 4: out_bin.append(0)
    off = len(out_bin); b = arr.tobytes(); out_bin.extend(b)
    v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(b)}
    if target: v['target'] = target
    views.append(v)
    ct = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[arr.dtype]
    a = {'bufferView': len(views) - 1, 'componentType': ct, 'count': arr.shape[0], 'type': typ}
    if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
    accs.append(a); return len(accs) - 1

prims = []; mats = []
for r in regions:
    sel = [t for t in tris if max(set(vreg[v] for v in t), key=[vreg[v] for v in t].count) == r]
    if not sel: continue
    sel = np.array(sel); used = np.unique(sel); remap = {v: i for i, v in enumerate(used)}
    ti = np.vectorize(remap.get)(sel).astype(np.uint16).reshape(-1)
    prims.append({'attributes': {
        'POSITION': add(P[used].astype(np.float32), 34962, 'VEC3', True),
        'NORMAL': add(N[used].astype(np.float32), 34962, 'VEC3'),
        'JOINTS_0': add(J[used].astype(np.uint16), 34962, 'VEC4'),
        'WEIGHTS_0': add(W[used].astype(np.float32), 34962, 'VEC4')},
        'indices': add(ti, 34963, 'SCALAR'), 'material': len(mats)})
    mats.append({'name': r, 'pbrMetallicRoughness': {'baseColorFactor': [0.8, 0.8, 0.8, 1], 'metallicFactor': 0, 'roughnessFactor': 0.8}})

ibm = add(read(skin['inverseBindMatrices']).astype(np.float32), None, 'MAT4')
nodes = []
for n in g['nodes']:
    m = {k: v for k, v in n.items() if k in ('name', 'children', 'translation', 'rotation', 'scale', 'mesh', 'skin')}
    nodes.append(m)
out = {'asset': {'version': '2.0', 'generator': 'peakline make-rider.py',
                 'copyright': 'Mannequin by Quaternius (Universal Animation Library), CC0 1.0'},
       'scene': 0, 'scenes': [{'nodes': g['scenes'][0]['nodes']}], 'nodes': nodes,
       'meshes': [{'name': 'Rider', 'primitives': prims}], 'materials': mats,
       'skins': [{'joints': skin['joints'], 'inverseBindMatrices': ibm}],
       'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(out_bin)}]}
js = json.dumps(out, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
while len(out_bin) % 4: out_bin.append(0)
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out_bin))
glb += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out_bin), 0x004E4942) + bytes(out_bin)
dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(glb)
print(f'{dst}: {len(glb)//1024} KB, {len(P)} verts, regions ' + ', '.join(f"{mats[p['material']]['name']}:{accs[p['indices']]['count']//3}" for p in prims))
