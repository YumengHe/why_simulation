"""Pictures of BrepGen's two kinds of failure. Run with brepgen_env's python, after make_figures.py."""
import glob, os, sys
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
src = open("/home/bd469/CAD_related/report/make_figures.py").read().split("# ---------------------------------------------------------------- 1.")[0]
exec(src)
BG = f"{R}/brepgen"

# ---- kind 2: a part was produced but is flawed. Red = edges where the surface is open.
def open_edges(m):
    m = m.copy(); m.merge_vertices(digits_vertex=5)
    e = np.sort(m.edges, axis=1)
    u, c = np.unique(e, axis=0, return_counts=True)
    return m.vertices[u[c == 1]]

flawed = [("LhWzt6l2nGBqnJe_3", "Failed the software's error check"), ("e9UtZTyJd209QV6_11", "Surface is not sealed")]
fig = plt.figure(figsize=(8.4, 4.0))
for k, (name, title) in enumerate(flawed):
    m = load(f"{BG}/samples_deepcad/{name}.stl")
    ax = fig.add_subplot(1, 2, k + 1, projection="3d")
    draw_mesh(ax, m, ORANGE, title)
    seg = open_edges(m)
    print(name, "open edges:", len(seg), "watertight:", m.is_watertight)
    if len(seg):
        ax.computed_zorder = False          # keep the red lines on top of the surface
        ax.add_collection3d(Line3DCollection(seg, colors="#d01c1c", linewidths=1.6, zorder=10))
fig.subplots_adjust(wspace=0)
save(fig, "brepgen_flawed")

# ---- kind 1: nothing was produced. Draw the loose surfaces the tool had made before joining failed.
def surfaces(npz):
    d = np.load(npz)
    out = []
    for ncs, pos in zip(d["surf_ncs"], d["surf_pos"]):
        lo, hi = np.minimum(pos[:3], pos[3:]), np.maximum(pos[:3], pos[3:])
        out.append(ncs * ((hi - lo) / 2) + (lo + hi) / 2)          # 32x32 grid of points in space
    return out

def draw_surfaces(ax, surfs, title):
    allp = np.concatenate([s.reshape(-1, 3) for s in surfs]); c = (allp.min(0) + allp.max(0)) / 2; e = (allp.max(0) - allp.min(0)).max()
    cmap = plt.get_cmap("tab20")
    for i, s in enumerate(surfs):
        s = (s - c) / e; g = s[::3, ::3]
        q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], axis=2).reshape(-1, 4, 3)
        ax.add_collection3d(Poly3DCollection(q, facecolors=cmap(i % 20), edgecolors=(0, 0, 0, 0.15), linewidths=0.2, alpha=0.9))
    setup(ax, title)

fc = f"{BG}/failcases"
fails = sorted(glob.glob(f"{fc}/vertex_*.npz")) + sorted(glob.glob(f"{fc}/edge_*.npz")) + sorted(glob.glob(f"{fc}/sew_*.npz"))
oks = sorted(glob.glob(f"{fc}/ok_*.npz"))
print("failed dumps:", len(fails), "ok dumps:", len(oks))
def chunky(f):          # prefer parts that are not flat slivers, they are easier to read in a picture
    allp = np.concatenate([x.reshape(-1, 3) for x in surfaces(f)]); e = np.sort(allp.max(0) - allp.min(0))
    return e[0] / e[2]
fails.sort(key=chunky, reverse=True); oks.sort(key=chunky, reverse=True)
import json
json.dump({"cap": f"Four attempts that produced nothing. Each colour is one surface piece the tool generated; the pieces are rough sheets that were meant to be "
                  f"trimmed and joined where they meet, and here they did not line up. These come from a short re-run made for this picture "
                  f"({len(fails) + len(oks)} new attempts, {len(fails)} produced nothing), because the original failed attempts left no files behind."},
          open(f"{FIG}/failcap.json", "w"))
if fails:
    n = min(4, len(fails))
    fig = plt.figure(figsize=(3.1 * n, 3.3))
    for k, f in enumerate(fails[:n]):
        s = surfaces(f)
        draw_surfaces(fig.add_subplot(1, n, k + 1, projection="3d"), s, f"{len(s)} surface pieces")
    fig.subplots_adjust(wspace=0)
    save(fig, "brepgen_nothing")
if oks:   # one success, before and after joining
    best = max(oks[:6], key=lambda f: len(np.load(f)["surf_ncs"]))
    stl = f"{fc}/{os.path.basename(best)[3:-4]}.stl"
    fig = plt.figure(figsize=(6.4, 3.3))
    s = surfaces(best)
    draw_surfaces(fig.add_subplot(1, 2, 1, projection="3d"), s, f"Before: {len(s)} surface pieces")
    draw_mesh(fig.add_subplot(1, 2, 2, projection="3d"), load(stl), BLUE, "After: joined into one solid")
    fig.subplots_adjust(wspace=0)
    save(fig, "brepgen_joined")

# ---- cadrille: the same three parts, copied from dots vs built from a written description
import json, pickle
picks = json.load(open(f"{FIG}/cadrille_picks.json"))
gt_dir = f"{ROOT}/repos/cadrille/data/deepcad_test_sub500"
pcd, txd = f"{R}/cadrille/cadrille_pc/tmp_mesh", f"{R}/cadrille/cadrille_text/tmp_mesh"
fig = plt.figure(figsize=(9.6, 9.0))
for row, key in enumerate(["good", "typical", "worst"]):
    stem = picks[key]; t = row == 0
    for k, (path, col, title) in enumerate([(f"{pcd}/{stem}+0.stl", BLUE, "From dots"), (f"{txd}/{stem}+0.stl", ORANGE, "From a description"), (f"{gt_dir}/{stem}.stl", GREY, "True shape")]):
        ax = fig.add_subplot(3, 3, 3 * row + k + 1, projection="3d")
        draw_mesh(ax, load(path), col, title if t else None) if os.path.exists(path) else draw_missing(ax, title if t else None)
fig.subplots_adjust(wspace=0, hspace=0)
save(fig, "cadrille_dots_vs_text")
ann = {x["uid"]: x["description"] for x in pickle.load(open(f"{ROOT}/repos/cadrille/data/text2cad/test.pkl", "rb"))}
tx = json.load(open(f"{FIG}/texts.json")); tx["cadrille_description"] = ann[picks["typical"]]
json.dump(tx, open(f"{FIG}/texts.json", "w"), indent=1)
print(len(ann[picks["typical"]]), ann[picks["typical"]][:300])
