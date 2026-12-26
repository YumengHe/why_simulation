"""CADFusion: five tries for a description where they agree and one where they differ. brepgen_env python."""
import glob, itertools, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
exec(open("/home/bd469/CAD_related/report/make_figures.py").read().split("# ---------------------------------------------------------------- 1.")[0])
out = f"{R}/cadfusion/v1_1"; d = json.load(open(f"{out}/generation.jsonl"))
def stl(i):
    f = sorted(glob.glob(f"{out}/vis/{i:06d}/*_final.stl")); return f[-1] if f else None
def pts(m): return trimesh.sample.sample_surface(m, 2000, seed=0)[0]
def cd(a, b): return float(np.mean(cKDTree(a).query(b)[0] ** 2) + np.mean(cKDTree(b).query(a)[0] ** 2))
spread = {}
for p in range(100):
    ms = [stl(5 * p + j) for j in range(5)]
    if all(ms):
        ps = [pts(load(m)) for m in ms]
        spread[p] = max(cd(a, b) for a, b in itertools.combinations(ps, 2))
order = sorted(spread, key=spread.get)
varied = order[int(len(order) * 0.85)]            # clearly varied, but not the single most extreme case
print("all-5-valid descriptions:", len(order), "| varied pick:", varied, round(spread[varied] * 1000, 1), "|", d[5 * varied]["description"])
fig = plt.figure(figsize=(12.5, 2.9))
for j in range(5):
    draw_mesh(fig.add_subplot(1, 5, j + 1, projection="3d"), load(stl(5 * varied + j)), BLUE, f"try {j + 1}")
fig.subplots_adjust(wspace=0)
save(fig, "cadfusion_five_tries_varied")
tx = json.load(open(f"{FIG}/texts.json")); tx["cadfusion_varied"] = d[5 * varied]["description"].strip()
json.dump(tx, open(f"{FIG}/texts.json", "w"), indent=1)
