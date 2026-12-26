"""FutureCAD pictures. Run with brepgen_env's python, after report_futurecad.py."""
import os, csv, json, textwrap
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
W_ = f"{R}/futurecad/work"; desc = json.load(open(f"{W_}/descriptions.json"))
rows = [r for r in csv.DictReader(open(f"{R}/futurecad/per_sample.csv")) if r["sample"] == "0" and r["valid"] == "True" and r["cd_x1000"]]
ops = ["revolve", "fillet", "chamfer", "shell"]
chosen, used = [], set()
for o in ops:                                   # one example per richer operation, around the median closeness for that operation
    c = sorted([r for r in rows if r[o] == "True" and r["id"] not in used], key=lambda r: float(r["cd_x1000"]))
    if c:
        r = c[len(c) // 2]; chosen.append((o, r)); used.add(r["id"])
c = sorted([r for r in rows if r["id"] not in used], key=lambda r: -float(r["cd_x1000"]))
if c: chosen.append(("miss", c[max(0, len(c) // 20)]))
fig = plt.figure(figsize=(2.3 * len(chosen), 5.0)); texts = {}
label = {"revolve": "uses a spun profile", "fillet": "uses rounded edges", "chamfer": "uses bevelled edges", "shell": "uses hollowing", "miss": "one of the worst"}
for k, (o, r) in enumerate(chosen):
    i = r["id"]
    ax = fig.add_subplot(2, len(chosen), k + 1, projection="3d"); draw_mesh(ax, load(f"{W_}/pred/{i}/sample0/model.stl"), BLUE, f"{chr(65 + k)}: {label[o]}")
    ax = fig.add_subplot(2, len(chosen), len(chosen) + k + 1, projection="3d")
    g = f"{W_}/gt/{i}/sample0/model.stl"
    if os.path.exists(g): draw_mesh(ax, load(g), GREY, "intended part")
    else: draw_missing(ax, "intended part", "not available")
    texts[chr(65 + k)] = {"id": i, "op": o, "overall": desc[i]["overall"], "detail": desc[i]["detail"], "cd_x1000": r["cd_x1000"]}
fig.text(0.004, 0.73, "FutureCAD", rotation=90, va="center", fontsize=10.5, color="#333333")
fig.subplots_adjust(left=0.02, right=1, top=0.94, bottom=0, wspace=0, hspace=0.06)
fig.savefig(f"{FIG}/futurecad_examples.png", dpi=150); plt.close(fig)
json.dump(texts, open(f"{FIG}/futurecad_texts.json", "w"), indent=1)
for k, v in texts.items(): print(k, v["op"], v["cd_x1000"], "|", v["overall"][:200])
