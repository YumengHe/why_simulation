"""Rotating GIFs of each tool's own 3D outputs (5 parts side by side, one full turn). Run with brepgen_env's python.
usage: make_gifs.py [tool ...]   (no arguments = all tools)"""
import os, sys, glob, csv, io
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
from PIL import Image
GIF = f"{ROOT}/report/gifs"; os.makedirs(GIF, exist_ok=True)
def last_per_folder(pattern):          # recipe tools save one mesh per step: keep the final one of each folder
    d = {}
    for f in sorted(glob.glob(pattern, recursive=True)): d[os.path.dirname(f)] = f
    return [d[k] for k in sorted(d)]
def csv_ok(path, key, cond): return [r[key] for r in csv.DictReader(open(path)) if cond(r)]
def cadena():
    import re
    d = {}
    for f in glob.glob(f"{R}/cadena/rl/work/inference/bench_sub200/greedy/*/greedy_*.stl"):
        k = os.path.dirname(f); n = int(re.search(r"greedy_(\d+)\.stl", f).group(1))
        if k not in d or n > d[k][0]: d[k] = (n, f)
    return [d[k][1] for k in sorted(d)]
SRC = {
 "brepgen":    lambda: sorted(glob.glob(f"{R}/brepgen/samples_deepcad/*.stl")),
 "cadfusion":  lambda: last_per_folder(f"{R}/cadfusion/v1_1/vis/**/*_final.stl"),
 "cadeditor":  lambda: last_per_folder(f"{R}/cadeditor/vis/**/*_final.stl"),
 "cadrille":   lambda: sorted(glob.glob(f"{R}/cadrille/cadrille_pc/tmp_mesh/*+0.stl")),
 "flexcad":    lambda: last_per_folder(f"{R}/flexcad/vis_sketch/**/*final.stl"),
 "futurecad":  lambda: sorted(glob.glob(f"{R}/futurecad/work/pred/*/sample0/model.stl")),
 "cadena":     cadena,
 "nurbgen":    lambda: sorted(glob.glob(f"{R}/nurbgen/work/step/*.stl")),
 "autobrep":   lambda: [f"{R}/autobrep/samples/{f[:-5]}.stl" for f in csv_ok(f"{R}/autobrep/per_sample.csv", "file", lambda r: r["valid"] == "True" and r["solids"] == "1" and r["watertight"] == "True")],
 "caddreamer": lambda: sorted(glob.glob(f"{R}/caddreamer/cases/box*/result.stl")) + sorted(glob.glob(f"{R}/caddreamer/cases/real*/result.stl")),
 "cadialogue": lambda: [f"{R}/cadialogue/runs/gpt-4.1/{i}/result.stl" for i in ("C09", "C19", "C20", "C23", "C30", "C33", "C46", "C53", "C55", "C63", "C68")],
 "brepler":    lambda: [f[:-5] + ".stl" for f in sorted(glob.glob(f"{R}/brepler/gif_src/*.step"))] if False else sorted(glob.glob(f"{R}/brepler/gif_src/*.stl")),
}
N, FRAMES = 5, 24
def pick(files):
    good = []
    step = max(1, len(files) // 40)
    for f in files[::step]:
        try:
            m = load(f)
            if 12 <= len(m.faces) <= 8000 and np.isfinite(m.vertices).all(): good.append((f, m))
        except Exception: pass
        if len(good) >= 25: break
    if len(good) <= N: return good
    good.sort(key=lambda fm: len(fm[1].faces))            # spread from simple to detailed
    idx = [round(i * (len(good) - 1) / (N - 1)) for i in range(N)]
    return [good[i] for i in idx]
out = {}
for tool in (sys.argv[1:] or list(SRC)):
    files = SRC[tool]()
    sel = pick(files)
    if not sel: print(tool, "no meshes"); continue
    fig = plt.figure(figsize=(2.2 * len(sel), 2.3)); axes = []
    for k, (f, m) in enumerate(sel):
        ax = fig.add_subplot(1, len(sel), k + 1, projection="3d"); draw_mesh(ax, m, BLUE); axes.append(ax)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0)
    frames = []
    for i in range(FRAMES):
        for ax in axes: ax.view_init(elev=24, azim=-58 + 360 * i / FRAMES)
        b = io.BytesIO(); fig.savefig(b, dpi=80, facecolor="white"); b.seek(0)
        frames.append(Image.open(b).convert("RGB"))
    pal = frames[0].quantize(colors=96, method=Image.MEDIANCUT)       # one shared palette, so colours stay the same in every frame
    frames = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    frames[0].save(f"{GIF}/{tool}.gif", save_all=True, append_images=frames[1:], duration=110, loop=0, optimize=False)
    # still strip for the PDF: the first part of the row seen from four sides
    fig2 = plt.figure(figsize=(8.8, 2.2)); f0, m0 = sel[len(sel) // 2]
    for k in range(4):
        ax = fig2.add_subplot(1, 4, k + 1, projection="3d"); draw_mesh(ax, m0, BLUE); ax.view_init(elev=24, azim=-58 + 90 * k)
    fig2.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0); fig2.savefig(f"{FIG}/turn_{tool}.png", dpi=110, facecolor="white")
    plt.close(fig); plt.close(fig2)
    out[tool] = [os.path.relpath(f, ROOT) for f, _ in sel]
    print(tool, len(files), "files ->", f"{GIF}/{tool}.gif", os.path.getsize(f"{GIF}/{tool}.gif") // 1024, "KB", flush=True)
import json
prev = json.load(open(f"{GIF}/sources.json")) if os.path.exists(f"{GIF}/sources.json") else {}
tag = "_".join(sys.argv[1:]) or "all"; json.dump(out, open(f"{GIF}/sources_{tag}.json", "w"), indent=1)
