"""360-degree turning GIFs for the Task results web pages: five results of one tool side by side, one full turn.
Run with brepgen_env's python.   usage: make_web_gifs.py [tool ...]   (no arguments = all tools)

The five parts of each tool are the ones listed in gifs/sources_<tool>.json, which make_gifs.py wrote for the PDF:
of the results that gave a shape, a spread from the plainest to the most detailed (by number of triangles).
Output: web_gifs/<tool>-turn.gif (36 frames, 10 degrees apart) and web_gifs/<tool>-turn.png (first frame, for print
and for readers who switched motion off)."""
import os, sys, io, json
exec("".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_figures.py")).readlines()[:69]))
from PIL import Image
SRC = f"{ROOT}/report/gifs"; OUT = f"{ROOT}/report/web_gifs"; os.makedirs(OUT, exist_ok=True)
TOOLS = ["flexcad", "cadfusion", "cadeditor", "cadrille", "futurecad", "cadena", "brepgen", "nurbgen", "autobrep", "caddreamer", "brepler", "cadialogue"]
FRAMES, DPI = 36, 100
for tool in (sys.argv[1:] or TOOLS):
    files = json.load(open(f"{SRC}/sources_{tool}.json"))[tool]
    meshes = [load(f"{ROOT}/{f}") for f in files]
    fig = plt.figure(figsize=(2.2 * len(meshes), 2.3)); axes = []
    for k, m in enumerate(meshes):
        ax = fig.add_subplot(1, len(meshes), k + 1, projection="3d"); draw_mesh(ax, m, BLUE); axes.append(ax)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0)
    frames = []
    for i in range(FRAMES):
        for ax in axes: ax.view_init(elev=24, azim=-58 + 360 * i / FRAMES)
        b = io.BytesIO(); fig.savefig(b, dpi=DPI, facecolor="white"); b.seek(0)
        frames.append(Image.open(b).convert("RGB"))
    frames[0].save(f"{OUT}/{tool}-turn.png", optimize=True)
    pal = frames[0].quantize(colors=64, method=Image.MEDIANCUT)       # one shared palette, so colours stay the same in every frame
    q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    q[0].save(f"{OUT}/{tool}-turn.gif", save_all=True, append_images=q[1:], duration=100, loop=0, optimize=False)
    plt.close(fig)
    print(tool, len(meshes), "parts", frames[0].size, os.path.getsize(f"{OUT}/{tool}-turn.gif") // 1024, "KB", flush=True)
