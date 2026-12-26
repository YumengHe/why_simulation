"""NURBGen pictures. Run with brepgen_env's python, after report_nurbgen.py."""
import os, csv, json
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
W_ = f"{R}/nurbgen/work"; cap = {d["uid"]: d["caption"].strip() for d in json.load(open(f"{W_}/prompts.json"))}
rows = sorted([r for r in csv.DictReader(open(f"{R}/nurbgen/per_sample.csv")) if r["rebuilt"] == "True" and r["cd_x1000"]], key=lambda r: float(r["cd_x1000"]))
n = len(rows); picks = [rows[n // 10], rows[n // 4], rows[n // 2], rows[3 * n // 4], rows[int(n * 0.95)]]
lab = ["one of the closest", "better than typical", "typical", "worse than typical", "one of the worst"]
fig = plt.figure(figsize=(2.3 * len(picks), 5.0)); texts = {}
for k, r in enumerate(picks):
    u = r["uid"]
    ax = fig.add_subplot(2, len(picks), k + 1, projection="3d"); draw_mesh(ax, load(f"{W_}/step/{u}.stl"), BLUE, f"{chr(65 + k)}: {lab[k]}")
    ax = fig.add_subplot(2, len(picks), len(picks) + k + 1, projection="3d"); draw_mesh(ax, load(f"{W_}/gt_step/{u}.stl"), GREY, "intended part")
    texts[chr(65 + k)] = {"uid": u, "caption": cap[u], "cd_x1000": r["cd_x1000"], "faces": r["faces"]}
fig.text(0.004, 0.73, "NURBGen", rotation=90, va="center", fontsize=10.5, color="#333333")
fig.subplots_adjust(left=0.02, right=1, top=0.94, bottom=0, wspace=0, hspace=0.06)
fig.savefig(f"{FIG}/nurbgen_examples.png", dpi=150); plt.close(fig)
json.dump(texts, open(f"{FIG}/nurbgen_texts.json", "w"), indent=1)
for k, v in texts.items(): print(k, v["cd_x1000"], v["faces"], "|", v["caption"][:260])
