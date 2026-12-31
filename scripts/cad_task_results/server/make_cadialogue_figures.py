"""CADialogue pictures: prompts with the part GPT-4.1 built. brepgen_env python."""
import csv, json, textwrap
exec(open("/home/bd469/CAD_related/report/make_figures.py").read().split("\n# ----")[0] if False else "\n".join(open("/home/bd469/CAD_related/report/make_figures.py").read().split("\n")[:69]))
P = {r["ID"]: r["Prompt"].replace("_", "x") for r in csv.DictReader(open(f"{ROOT}/repos/CADialogue/dataset/prompts.csv", encoding="utf-8", errors="replace"))}
GOOD = ["C19", "C20", "C23", "C55", "C63", "C53", "C09", "C46"]
BAD = {"C34": "ball missing,\nonly two pegs", "C37": "not a half disc", "C48": "teeth only,\nno gear body", "C67": "plain disc,\nno teeth"}
fig = plt.figure(figsize=(17, 9.6))
for i, pid in enumerate(GOOD + list(BAD)):
    ax = fig.add_subplot(2, 6, i + 1, projection="3d")
    m = load(f"{R}/cadialogue/runs/gpt-4.1/{pid}/result.stl")
    if len(m.faces) > 40000: m = m.simplify_quadric_decimation(face_count=40000)
    bad = pid in BAD
    draw_mesh(ax, m, ORANGE if bad else BLUE)
    w = textwrap.wrap("\u201c" + P[pid] + "\u201d", 31)
    t = "\n".join(w[:5]) + (" \u2026\u201d" if len(w) > 5 else "")
    ax.set_title(t, fontsize=7.8, pad=2, color="#333333")
    ax.text2D(0.5, -0.02, ("Wrong:\n" + BAD[pid].replace("\n", " ")) if bad else "Looks right", transform=ax.transAxes, ha="center", va="top",
              fontsize=9.5, weight="bold", color="#b04040" if bad else "#2e7d4f")
fig.subplots_adjust(hspace=0.5, wspace=0.12)
save(fig, "cadialogue_examples")
