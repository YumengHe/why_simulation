"""B-repLer pictures. Run with brepgen_env's python, after prep_brepler_meshes.py."""
import os, json
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
S_ = f"{R}/brepler/fig_src"; meta = json.load(open(f"{S_}/meta.json")); n = len(meta)
fig = plt.figure(figsize=(2.3 * n, 7.0))
for k, m in enumerate(meta):
    for row, (nm, col, ttl) in enumerate([("input", GREY, f"{chr(65 + k)}: part before"), ("result", BLUE, "B-repLer's edit"), ("target", GREEN, "reference edit")]):
        ax = fig.add_subplot(3, n, row * n + k + 1, projection="3d"); draw_mesh(ax, load(f"{S_}/{k}_{nm}.stl"), col, ttl)
fig.subplots_adjust(left=0, right=1, top=0.96, bottom=0, wspace=0, hspace=0.06)
fig.savefig(f"{FIG}/brepler_examples.png", dpi=150); plt.close(fig); print("ok")
