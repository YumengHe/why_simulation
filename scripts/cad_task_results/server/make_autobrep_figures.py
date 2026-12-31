"""AutoBrep pictures. Run with brepgen_env's python, after report_autobrep.py."""
import os, csv
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
S_ = f"{R}/autobrep/samples"; rows = list(csv.DictReader(open(f"{R}/autobrep/per_sample.csv")))
ok = [r for r in rows if r["valid"] == "True" and r["solids"] == "1" and r["watertight"] == "True"]
bad = [r for r in rows if r not in ok]
ok = ok[::max(1, len(ok) // 10)][:10]; bad = bad[::max(1, len(bad) // 5)][:5]
fig = plt.figure(figsize=(11.5, 4.8))
for k, r in enumerate(ok):
    ax = fig.add_subplot(2, 5, k + 1, projection="3d"); draw_mesh(ax, load(f"{S_}/{r['file'][:-5]}.stl"), BLUE, f"{r['faces']} faces")
fig.subplots_adjust(left=0, right=1, top=0.94, bottom=0, wspace=0, hspace=0.08)
fig.savefig(f"{FIG}/autobrep_examples.png", dpi=150); plt.close(fig)
fig = plt.figure(figsize=(11.5, 2.5))
for k, r in enumerate(bad):
    why = "fails error check" if r["valid"] != "True" else ("not one solid" if r["solids"] != "1" else "surface not sealed")
    ax = fig.add_subplot(1, 5, k + 1, projection="3d"); draw_mesh(ax, load(f"{S_}/{r['file'][:-5]}.stl"), "#d98b3a", why)
fig.subplots_adjust(left=0, right=1, top=0.9, bottom=0, wspace=0)
fig.savefig(f"{FIG}/autobrep_flawed.png", dpi=150); plt.close(fig)
print(len(ok), len(bad)); 
import collections; print(collections.Counter((r["valid"], r["solids"], r["watertight"]) for r in rows))
