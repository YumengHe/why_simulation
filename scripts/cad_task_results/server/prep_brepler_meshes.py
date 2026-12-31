"""Tessellate B-repLer inputs / results / targets to STL for figures and GIFs. Run with brepler_env's python."""
import csv, json, os
from pathlib import Path
from OCC.Extend.DataExchange import read_step_file
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
from OCC.Core.StlAPI import StlAPI_Writer
ROOT = Path("/home/bd469/CAD_related"); OUT = ROOT / "results/brepler"; RAW = ROOT / "weights/brepler/data/brepler"
def stl(step, dst):
    s = read_step_file(str(step), verbosity=False); BRepMesh_IncrementalMesh(s, 0.005, False, 0.3, True); StlAPI_Writer().Write(s, str(dst))
rows = [r for r in csv.DictReader(open(OUT / "per_sample.csv")) if r["ok_trial"] != "" and r["cd_pred_target"] != "" and r["cd_input_target"] != ""]
rows.sort(key=lambda r: float(r["cd_pred_target"])); n = len(rows)
picks = [rows[n // 10], rows[n // 3], rows[n // 2], rows[2 * n // 3], rows[int(n * 0.92)]]
(OUT / "fig_src").mkdir(exist_ok=True); (OUT / "gif_src").mkdir(exist_ok=True); meta = []
for k, r in enumerate(picks):
    c = r["case"]; tk = c.split("_"); name = "_".join(tk[:4]); op = "_".join(tk[4:6]); is_delete = tk[6] == "0"
    d = RAW / name / op
    stl(d / ("before.step" if is_delete else "after.step"), OUT / "fig_src" / f"{k}_input.stl")
    stl(d / ("after.step" if is_delete else "before.step"), OUT / "fig_src" / f"{k}_target.stl")
    stl(OUT / "run" / f"{c}_{int(r['ok_trial']):02d}" / "pp" / "recon_brep.step", OUT / "fig_src" / f"{k}_result.stl")
    meta.append({"k": k, "case": c, "prompt": r["prompt"], "cd_pred_target": r["cd_pred_target"], "cd_input_target": r["cd_input_target"], "trials_ok": r["trials_ok"]})
json.dump(meta, open(OUT / "fig_src" / "meta.json", "w"), indent=1)
for i, r in enumerate(rows[:: max(1, n // 30)]):          # a spread of results for the rotating GIF
    try: stl(OUT / "run" / f"{r['case']}_{int(r['ok_trial']):02d}" / "pp" / "recon_brep.step", OUT / "gif_src" / f"{i:02d}.stl")
    except Exception as e: print("skip", r["case"], str(e)[:60])
for m in meta: print(m["k"], m["cd_pred_target"], m["cd_input_target"], m["trials_ok"], "|", m["prompt"][:230])
