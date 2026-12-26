"""Batch-2 pictures (FlexCAD, CADENA). Run with brepgen_env's python."""
import os, glob, csv, json, re, sys
import numpy as np
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))  # shared helpers only
picks = {}

def final(folder):
    f = sorted(glob.glob(f"{folder}/*final.stl")); return f[-1] if f else None

# ---------------- FlexCAD: original vs refilled, two examples per mask type
masks = [("sketch", "blanked: an outline"), ("extrusion", "blanked: a push-out step"), ("face", "blanked: one face")]
fig = plt.figure(figsize=(11, 8.2))
for r, (m, label) in enumerate(masks):
    rows = [x for x in csv.DictReader(open(f"{R}/flexcad/per_sample_{m}.csv")) if x["valid"] == "True" and x["chamfer_to_original"]]
    rows.sort(key=lambda x: float(x["chamfer_to_original"]))
    rows = [x for x in rows if float(x["chamfer_to_original"]) > 2e-3]          # visibly changed
    chosen = [rows[len(rows) // 4], rows[(2 * len(rows)) // 3]]
    picks[m] = [x["index"] for x in chosen]
    for c, x in enumerate(chosen):
        i = int(x["index"]); o = final(f"{R}/flexcad/orig_{m}/{i:05d}"); g = final(f"{R}/flexcad/vis_{m}/{i:05d}")
        ax = fig.add_subplot(3, 4, r * 4 + c * 2 + 1, projection="3d"); draw_mesh(ax, load(o), GREY, "original part" if r == 0 else None)
        ax = fig.add_subplot(3, 4, r * 4 + c * 2 + 2, projection="3d"); draw_mesh(ax, load(g), BLUE, "FlexCAD's variation" if r == 0 else None)
    fig.text(0.01, 0.84 - r * 0.325, label, fontsize=10.5, color="#333333", rotation=90, va="center")
fig.subplots_adjust(left=0.03, right=1, top=0.96, bottom=0, wspace=0, hspace=0.02)
fig.savefig(f"{FIG}/flexcad_examples.png", dpi=150); plt.close(fig)

# ---------------- CADENA
G = f"{R}/cadena/rl/work/inference/bench_sub200/greedy"; PRE = "cadena_data_bench_sub200_"; GT = f"{ROOT}/repos/cadena/data/bench_sub200"
per = {x["part_id"]: x for x in csv.DictReader(open(f"{R}/cadena/rl/eval/per_part.csv"))}
def steps(pid):
    f = glob.glob(f"{glob.escape(G)}/{glob.escape(PRE + pid)}/greedy_*.stl")
    return sorted(f, key=lambda p: int(re.search(r"greedy_(\d+)\.stl", p).group(1)))
ok = [p for p, x in per.items() if x["valid"] == "1" and x["iou"] not in ("", "nan", "None") and os.path.exists(f"{GT}/{p}.stl")]
# step-by-step strip: a well-copied part that took 5-7 steps
cand = sorted([p for p in ok if float(per[p]["iou"]) > 90 and 5 <= len(steps(p)) <= 7], key=lambda p: -len(steps(p)))
pid = cand[0]; st = steps(pid); picks["cadena_steps"] = pid
fig = plt.figure(figsize=(2.1 * (len(st) + 1), 2.5))
ax = fig.add_subplot(1, len(st) + 1, 1, projection="3d"); draw_mesh(ax, load(f"{GT}/{pid}.stl"), GREY, "part to copy")
for k, s in enumerate(st):
    ax = fig.add_subplot(1, len(st) + 1, k + 2, projection="3d")
    try: draw_mesh(ax, load(s), GREEN if k == len(st) - 1 else BLUE, f"after step {k + 1}")
    except Exception: draw_missing(ax, f"after step {k + 1}", "")
fig.subplots_adjust(left=0, right=1, top=0.9, bottom=0, wspace=0)
fig.savefig(f"{FIG}/cadena_steps.png", dpi=150); plt.close(fig)
# examples: one per family, around the median overlap, plus the worst
by = sorted(ok, key=lambda p: float(per[p]["iou"]))
chosen = [by[-len(by) // 10], by[len(by) // 2], by[len(by) // 4], by[2]]
picks["cadena_examples"] = [(p, per[p]["family"], round(float(per[p]["iou"]), 1)) for p in chosen]
fig = plt.figure(figsize=(11, 5.4))
for c, p in enumerate(chosen):
    ax = fig.add_subplot(2, 4, c + 1, projection="3d"); draw_mesh(ax, load(f"{GT}/{p}.stl"), GREY, f"part to copy")
    ax = fig.add_subplot(2, 4, c + 5, projection="3d"); draw_mesh(ax, load(steps(p)[-1]), GREEN, f"CADENA's copy ({float(per[p]['iou']):.0f}% overlap)")
fig.subplots_adjust(left=0, right=1, top=0.95, bottom=0, wspace=0, hspace=0.05)
fig.savefig(f"{FIG}/cadena_examples.png", dpi=150); plt.close(fig)
json.dump(picks, open(f"{FIG}/batch2_picks.json", "w"), indent=1); print(json.dumps(picks, indent=1))
print("steps per part:", np.bincount([len(steps(p)) for p in per if steps(p)]))
