"""Render example inputs/outputs of the four runs to PNG files in report/figs/. Run with brepgen_env's python."""
import os, glob, csv, json
import numpy as np
import trimesh
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = "/home/bd469/CAD_related"
R = f"{ROOT}/results"
FIG = f"{ROOT}/report/figs"
os.makedirs(FIG, exist_ok=True)
BLUE, GREEN, GREY, ORANGE = "#5b8fd6", "#5aa772", "#9aa3ad", "#e0913f"


def load(path):
    m = trimesh.load(path, force="mesh")
    m.apply_translation(-(m.bounds[0] + m.bounds[1]) / 2)
    e = float(np.max(m.extents))
    if e > 1e-9:
        m.apply_scale(1 / e)
    return m


def setup(ax, title=None):
    ax.set_axis_off()
    ax.set_xlim(-0.5, 0.5); ax.set_ylim(-0.5, 0.5); ax.set_zlim(-0.5, 0.5)
    ax.set_box_aspect((1, 1, 1), zoom=1.12)
    ax.view_init(elev=26, azim=-58)
    if title:
        ax.set_title(title, fontsize=11, pad=0, color="#333333")


def draw_mesh(ax, m, color, title=None):
    tri = m.vertices[m.faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    light = np.array([0.35, -0.55, 0.75]); light /= np.linalg.norm(light)
    shade = 0.45 + 0.55 * np.abs(n @ light)
    base = np.array(matplotlib.colors.to_rgb(color))
    cols = np.clip(shade[:, None] * base[None, :] + 0.08, 0, 1)
    ax.add_collection3d(Poly3DCollection(tri, facecolors=cols, edgecolors=cols, linewidths=0.2))
    setup(ax, title)


def draw_points(ax, m, title=None, n=256):
    p = trimesh.sample.sample_surface(m, n, seed=0)[0]
    ax.scatter(p[:, 0], p[:, 1], p[:, 2], s=7, c="#444444", depthshade=True)
    setup(ax, title)


def draw_missing(ax, title, text="no valid shape"):
    setup(ax, title)
    ax.text2D(0.5, 0.5, text, transform=ax.transAxes, ha="center", va="center", fontsize=11, color="#b04040")


def chamfer(a, b):
    pa = trimesh.sample.sample_surface(a, 2000, seed=0)[0]; pb = trimesh.sample.sample_surface(b, 2000, seed=0)[0]
    return float(np.mean(cKDTree(pa).query(pb)[0] ** 2) + np.mean(cKDTree(pb).query(pa)[0] ** 2))


def save(fig, name):
    fig.savefig(f"{FIG}/{name}.png", dpi=170, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)
    print("wrote", name)


# ---------------------------------------------------------------- 1. BrepGen: a grid of generated shapes
rows = [r for r in csv.DictReader(open(f"{R}/brepgen/per_sample.csv"))
        if r["brep_valid"] == "True" and r["mesh_watertight"] == "True"]
rows.sort(key=lambda r: (-int(r["faces"]), r["sample"]))
boxes = [r for r in rows if int(r["faces"]) == 6][:3]
mid = [r for r in rows if 8 <= int(r["faces"]) <= 12][:2]
picks = rows[:5] + mid + boxes                      # 5 most detailed, 2 middling, 3 plain boxes
fig = plt.figure(figsize=(12.5, 5.4))
for i, r in enumerate(picks):
    ax = fig.add_subplot(2, 5, i + 1, projection="3d")
    draw_mesh(ax, load(f"{R}/brepgen/samples_deepcad/{r['sample']}.stl"), BLUE, f"{r['faces']} faces")
fig.subplots_adjust(wspace=0, hspace=0.02)
save(fig, "brepgen_grid")

# ---------------------------------------------------------------- 2. cadrille: points in, program out, shape out
pc = f"{R}/cadrille/cadrille_pc"
gt_dir = f"{ROOT}/repos/cadrille/data/deepcad_test_sub500"
cands = []
for f in sorted(glob.glob(f"{pc}/tmp_mesh/*.stl"))[:150]:
    stem = os.path.basename(f).split("+")[0]
    try:
        g, p = load(f"{gt_dir}/{stem}.stl"), load(f)
        cands.append((chamfer(g, p), len(g.faces), stem))
    except Exception:
        pass
cands.sort()
detailed = sorted(cands[: len(cands) // 2], key=lambda c: -c[1])     # among the better half, the most detailed
good, typical, worst = detailed[0], detailed[1], cands[-1]
json.dump({"good": good[2], "typical": typical[2], "worst": worst[2]}, open(f"{FIG}/cadrille_picks.json", "w"))
fig = plt.figure(figsize=(9.6, 9.0))
for row, (c, _, stem) in enumerate([good, typical, worst]):
    g, p = load(f"{gt_dir}/{stem}.stl"), load(f"{pc}/tmp_mesh/{stem}+0.stl")
    t = row == 0
    draw_points(fig.add_subplot(3, 3, 3 * row + 1, projection="3d"), g, "INPUT: dots" if t else None)
    draw_mesh(fig.add_subplot(3, 3, 3 * row + 2, projection="3d"), p, BLUE, "OUTPUT: AI shape" if t else None)
    draw_mesh(fig.add_subplot(3, 3, 3 * row + 3, projection="3d"), g, GREY, "True shape" if t else None)
fig.subplots_adjust(wspace=0, hspace=0)
save(fig, "cadrille_examples")

# ---------------------------------------------------------------- 3. CADFusion: text in, shape out
def final(out, folder, idx):
    f = sorted(glob.glob(f"{out}/{folder}/{str(idx).zfill(6)}/*_final.stl") + glob.glob(f"{out}/{folder}/{str(idx).zfill(5)}_*/*_final.stl"))
    return f[-1] if f else None

cf = f"{R}/cadfusion/v1_1"
for name, idx in [("cadfusion_a", 43), ("cadfusion_b", 246), ("cadfusion_c", 299)]:
    fig = plt.figure(figsize=(6.4, 3.2))
    out, gt = final(cf, "vis", idx), final(cf, "gt_vis", idx)
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    draw_mesh(ax, load(out), BLUE, "OUTPUT: AI's shape") if out else draw_missing(ax, "OUTPUT: AI's shape")
    draw_mesh(fig.add_subplot(1, 2, 2, projection="3d"), load(gt), GREY, "The intended shape")
    fig.subplots_adjust(wspace=0)
    save(fig, name)

# all five tries for one prompt, to show the spread between tries
fig = plt.figure(figsize=(12.5, 2.9))
for j in range(5):
    idx = 245 + j
    ax = fig.add_subplot(1, 5, j + 1, projection="3d")
    out = final(cf, "vis", idx)
    draw_mesh(ax, load(out), BLUE, f"try {j + 1}") if out else draw_missing(ax, f"try {j + 1}")
fig.subplots_adjust(wspace=0)
save(fig, "cadfusion_five_tries")

# ---------------------------------------------------------------- 4. CAD-Editor: shape + instruction in, edited shape out
ce = f"{R}/cadeditor"
for name, idx in [("cadeditor_a", 10), ("cadeditor_b", 34), ("cadeditor_c", 24)]:
    fig = plt.figure(figsize=(9.6, 3.2))
    o, out, gt = final(ce, "orig_vis", idx), final(ce, "vis", idx), final(ce, "gt_vis", idx)
    for k, (path, col, title) in enumerate([(o, GREY, "INPUT: the part before"), (out, BLUE, "OUTPUT: AI's edit"), (gt, GREEN, "The reference edit")]):
        ax = fig.add_subplot(1, 3, k + 1, projection="3d")
        draw_mesh(ax, load(path), col, title) if path else draw_missing(ax, title)
    fig.subplots_adjust(wspace=0)
    save(fig, name)

# texts the PDF needs
gen = json.load(open(f"{cf}/generation.jsonl"))
ed = json.load(open(f"{ce}/generation.jsonl"))
json.dump({
    "cadfusion": {str(i): gen[i]["description"] for i in (43, 246, 299)},
    "cadeditor": {str(i): ed[i]["instruction"] for i in (10, 34, 24)},
    "cadrille_program": open(f"{pc}/pred_py/{typical[2]}+0.py").read(),
}, open(f"{FIG}/texts.json", "w"), indent=1)
print("done")
