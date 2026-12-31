"""CADDreamer pictures. Run with brepgen_env's python."""
import os, csv
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
from PIL import Image
C_ = f"{R}/caddreamer/cases"; rows = [r for r in csv.DictReader(open(f"{R}/caddreamer/per_sample.csv")) if r["kind"] == "box_testing_case"]
ok = [r for r in rows if r["step"] == "True"]; bad = [r for r in rows if r["step"] != "True"]
picks = ok[::max(1, len(ok) // 4)][:4] + bad[:1]
fig = plt.figure(figsize=(2.3 * len(picks), 7.0))
for k, r in enumerate(picks):
    c = r["case"]; n = len(picks)
    ax = fig.add_subplot(3, n, k + 1); im = Image.open(f"{C_}/{c}/input.png").convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im)
    ax.imshow(bg); ax.axis("off"); ax.set_title(f"{chr(65 + k)}: picture given", fontsize=10, color="#333333")
    ax = fig.add_subplot(3, n, n + k + 1, projection="3d")
    if r["step"] == "True": draw_mesh(ax, load(f"{C_}/{c}/result.stl"), BLUE, f"CADDreamer ({r['faces']} surfaces)")
    else: draw_missing(ax, "CADDreamer", "no part produced")
    ax = fig.add_subplot(3, n, 2 * n + k + 1, projection="3d"); draw_mesh(ax, load(f"{C_}/{c}/gt.obj"), GREY, "true part")
fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0, wspace=0.02, hspace=0.08)
fig.savefig(f"{FIG}/caddreamer_examples.png", dpi=150); plt.close(fig); print([r["case"] for r in picks])
