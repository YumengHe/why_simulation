"""CAD-Assistant: example questions with the picture the tool drew for GPT. brepgen_env python."""
import json, textwrap
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
R = "/home/bd469/CAD_related/results/cadassistant"; ex = json.load(open(R + "/examples.json"))
fig, axes = plt.subplots(2, 3, figsize=(13, 9.6))
for i, S in enumerate(("2D", "3D")):
    for k, e in enumerate(ex[S][:3]):
        ax = axes[i][k]; ax.imshow(Image.open("/home/bd469/CAD_related/" + e["img"] if not e["img"].startswith("/") else e["img"]).convert("RGB")); ax.set_axis_off()
        q = "\n".join(textwrap.wrap(e["question"], 52))
        opts = "   ".join("%s: %s" % (a, str(b).strip()) for a, b in e["options"].items())
        opts = "\n".join(textwrap.wrap(opts, 60))
        ax.set_title(("2D sketch question" if S == "2D" else "3D part question") + "\n" + q + "\n" + opts, fontsize=9.5, color="#222222")
        ok = e["correct"]
        ax.text(0.5, -0.06, "Tool answered %s, correct answer %s: %s" % (e["predicted"], e["answer"], "right" if ok else "wrong"),
                transform=ax.transAxes, ha="center", va="top", fontsize=10.5, color="#2e7d4f" if ok else "#b04040", weight="bold")
fig.tight_layout(h_pad=2.5)
fig.savefig("/home/bd469/CAD_related/report/figs/cadassistant_examples.png", dpi=150, bbox_inches="tight", facecolor="white"); print("ok")
