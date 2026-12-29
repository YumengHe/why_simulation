#!/usr/bin/env python3
"""Figures for the CAD papers page: the map, the timeline, one pipeline per paper,
and the worked examples.

Needs only NumPy. The paper list, dates and pipeline stages come from
cad_papers.json. Kernel facts (the plate with a hole, the "who touches whom"
tables, the linked and typed recipes) come from the examples.json written by
export_cad_papers_examples.py. Every other number in a figure is computed here
and recorded in manifest.json, so check_cad_papers_page.py can compare the page
with it.
"""
from pathlib import Path
from html import escape
import base64, json, math, re, struct, zlib
import numpy as np
from draw_cad_equations import text, poly, seg, dot, view, num, INK, MUTED, GOLD, BLUE, TEAL, LINE, PAPER, TOWARD_VIEWER

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'book/assets/cad-papers'
W = 600
PLAN = '#b9772e'
ROLE = {  # fill, stroke, legend label
    'input': ('#eaf0f4', BLUE, 'input'),
    'model': ('#f6efdc', GOLD, 'trained model'),
    'plan': ('#f6e6d6', PLAN, 'plan (trained)'),
    'data': ('#f7f6f2', '#b7b5ac', 'result or tool'),
    'check': ('#eef3f1', TEAL, 'rule, check, or frozen tool'),
    'output': ('#dfeae8', TEAL, 'output'),
}
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def save(name, title, body, height):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height:.0f}" viewBox="0 0 {W} {height:.0f}" role="img">'
           f'<title>{escape(title)}</title><rect width="{W}" height="{height:.0f}" fill="{PAPER}"/>'
           f'<g font-family="Arial, Helvetica, sans-serif">{body}</g></svg>\n')
    (OUT / name).write_text(svg)
    return {'file': name, 'title': title, 'width': W, 'height': int(round(height))}


def wrap(s, limit):
    lines, current = [], ''
    for word in s.split(' '):
        if current and len(current) + 1 + len(word) > limit:
            lines.append(current)
            current = word
        else:
            current = (current + ' ' + word).strip()
    return lines + ([current] if current else [])


def rect(x, y, w, h, fill, stroke, width=1.4, radius=6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{d}/>'


def arrow(points, color=MUTED, width=1.6, dash=None, head=6.5):
    """Polyline with an arrow head at its last point."""
    (x1, y1), (x2, y2) = points[-2], points[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    left = (x2 - head * math.cos(a - 0.45), y2 - head * math.sin(a - 0.45))
    right = (x2 - head * math.cos(a + 0.45), y2 - head * math.sin(a + 0.45))
    return poly(points, color, width, dash) + poly([left, (x2, y2), right], color, width, close=True, fill=color)


def month_index(stamp):
    year, month = (int(v) for v in stamp.split('-'))
    return (year - 2024) * 12 + month - 1


def when(stamp):
    year, month = (int(v) for v in stamp.split('-'))
    return f'{MONTHS[month - 1]} {year}'


# ---------------------------------------------------------------- pipelines
def box_lines(stage, width):
    label = wrap(stage['label'], max(8, int(width / 8.3)))
    sub = wrap(stage.get('sub', ''), max(10, int(width / 6.4))) if stage.get('sub') else []
    return label, sub


def draw_chain(stages, y, feedback=None):
    """Boxes left to right, wrapping onto more lines. Returns svg, new y, the roles used and the box centers."""
    n = len(stages)
    lines_needed = math.ceil(n / 4)
    per_line = math.ceil(n / lines_needed)
    gap = 24
    width = (W - 32 - (per_line - 1) * gap) / per_line
    out, centers, boxes = '', [], []
    index = 0
    previous_last = None
    while index < n:
        chunk = stages[index:index + per_line]
        wrapped = [box_lines(s, width) for s in chunk]
        height = max(18 + 16 * len(label) + 14 * len(sub) for label, sub in wrapped)
        if previous_last is not None:                       # elbow from the end of the last line to the start of this one
            px, py = previous_last
            mid = y - 11
            out += arrow([(px, py), (px, mid), (16 + width / 2, mid), (16 + width / 2, y - 1)], MUTED)
        for k, (stage, (label, sub)) in enumerate(zip(chunk, wrapped)):
            x = 16 + k * (width + gap)
            fill, stroke, _ = ROLE[stage['role']]
            out += rect(x, y, width, height, fill, stroke, 2.0 if stage['role'] == 'output' else 1.4)
            block = 16 * len(label) + 14 * len(sub)
            ty = y + (height - block) / 2 + 12.5
            for line in label:
                out += text(x + width / 2, ty, line, 13.5, INK, 'middle', True)
                ty += 16
            ty -= 1.5
            for line in sub:
                out += text(x + width / 2, ty, line, 11.5, MUTED, 'middle')
                ty += 14
            if k:
                out += arrow([(x - gap + 3, y + height / 2), (x - 3, y + height / 2)], MUTED)
            centers.append((x + width / 2, y + height / 2))
            boxes.append((x, y, width, height))
        previous_last = (16 + (len(chunk) - 1) * (width + gap) + width / 2, y + height + 1)
        y += height + 26
        index += per_line
    y -= 26
    if feedback:
        fx, fy, fw, fh = boxes[feedback['from']]
        tx, ty_, tw, th = boxes[feedback['to']]
        low = max(fy + fh, ty_ + th) + 17
        out += arrow([(fx + fw / 2, fy + fh + 1), (fx + fw / 2, low), (tx + tw / 2, low), (tx + tw / 2, ty_ + th + 2)], GOLD, 1.8, '5 4')
        out += text((fx + fw / 2 + tx + tw / 2) / 2, low + 15, feedback['label'], 12.5, GOLD, 'middle', True)
        y = low + 20
    return out, y, previous_last, boxes


def pipeline(paper):
    spec = paper['pipeline']
    rows = spec.get('rows') or [{'title': None, 'stages': spec['stages'], 'feedback': spec.get('feedback')}]
    b, y = '', 18
    used = []
    last = None
    for r, row in enumerate(rows):
        if row.get('title'):
            b += text(16, y + 11, row['title'], 13, MUTED, bold=True)
            y += 22
        if spec.get('link_rows') and last is not None:
            px, py = last
            first_width = (W - 32 - (min(len(row['stages']), 4) - 1) * 24) / min(len(row['stages']), 4)
            y += 9                                             # the connecting arrow runs just under the row title
            b += arrow([(px, py), (px, y - 10), (16 + first_width / 2, y - 10), (16 + first_width / 2, y - 1)], MUTED)
        chain, y, last, _ = draw_chain(row['stages'], y, row.get('feedback'))
        b += chain
        used += [s['role'] for s in row['stages']]
        y += 20 if r < len(rows) - 1 else 0
    y += 18
    x = 16
    for role in ROLE:                                        # legend: only the roles this figure uses
        if role not in used:
            continue
        fill, stroke, label = ROLE[role]
        b += rect(x, y, 14, 12, fill, stroke, 1.3, 3) + text(x + 20, y + 10.5, label, 12, MUTED)
        x += 20 + 6.3 * len(label) + 16
    return save(f"pipeline-{paper['id']}.svg", f"{paper['name']} pipeline. {spec['alt']}", b, y + 24)


# ---------------------------------------------------------------- Part 4: the papers about editing, by what goes in and what comes out
KIND = {'trained': (GOLD, 'trains its own model'), 'prompted': (TEAL, 'no training: a prompted model, rules, and a CAD kernel'), 'benchmark': (BLUE, 'a dataset and a test')}


def editing_map(data):
    papers, groups = data['editing_papers'], data['editing_groups']
    b, y = '', 14
    name_x, in_x, in_w, gap = 28, 250, 148, 30
    out_x = in_x + in_w + gap
    out_w = W - 16 - out_x
    b += text(in_x + in_w / 2, y + 12, 'what you give it', 13, MUTED, 'middle', True) + text(out_x + out_w / 2, y + 12, 'what comes back', 13, MUTED, 'middle', True)
    y += 24
    cells = {}
    for g, group in enumerate(groups):
        b += rect(16, y, W - 32, 30, '#f1efe8', LINE, 1, 5) + text(name_x, y + 20.5, f"{g + 1}. {group['title']}", 15, INK, bold=True)
        y += 40
        members = [p for p in papers if p['group'] == group['id']]
        cells[group['id']] = [p['name'] for p in members]
        for p in members:
            name = wrap(p['name'], 25)
            gets, gives = wrap(p['gets'], 20), wrap(p['gives'], 21)
            height = max(16 * len(name) + 18, 16 * max(len(gets), len(gives)) + 14)
            color, _ = KIND[p['kind']]
            b += rect(16, y + 7, 8, 8, PAPER, INK, 1.6, 1) if p['kind'] == 'benchmark' else dot((20, y + 11), 4, color)
            ty = y + 15
            for line in name:
                b += text(name_x, ty, line, 14, INK, bold=True)
                ty += 16
            b += text(name_x, ty + 1, when(p['arxiv']), 12.5, MUTED)
            for x, w, lines, role in ((in_x, in_w, gets, 'input'), (out_x, out_w, gives, 'output')):
                fill, stroke, _ = ROLE[role]
                b += rect(x, y, w, height, fill, stroke, 1.3, 5)
                ly = y + (height - 16 * len(lines)) / 2 + 12.5
                for line in lines:
                    b += text(x + w / 2, ly, line, 13, INK, 'middle')
                    ly += 16
            b += arrow([(in_x + in_w + 4, y + height / 2), (out_x - 4, y + height / 2)], MUTED)
            y += height + 10
        y += 6
    b += seg((16, y), (W - 16, y), LINE, 1)
    y += 20
    for kind in ('trained', 'prompted', 'benchmark'):
        if any(p['kind'] == kind for p in papers):
            color, label = KIND[kind]
            b += (rect(18, y - 8, 8, 8, PAPER, INK, 1.6, 1) if kind == 'benchmark' else dot((22, y - 4), 4, color)) + text(32, y, label, 13, MUTED)
            y += 19
    title = ('Nine papers about editing a CAD part, in three groups, each with what you give it and what comes back. '
             + ' '.join(f"{group['title']}: " + ', '.join(f"{p['name']} ({p['gets']} to {p['gives']})" for p in papers if p['group'] == group['id']) + '.' for group in groups))
    return save('editing-map.svg', title, b, y + 2), {'groups': cells, 'kinds': {p['name']: p['kind'] for p in papers}}



# ---------------------------------------------------------------- the two forms of one part
def forms(examples):
    plate = examples['plate']
    b = text(112, 28, 'Recipe', 17, bold=True, anchor='middle') + text(112, 46, 'the steps', 13, MUTED, 'middle')
    b += text(468, 28, 'B-rep', 17, bold=True, anchor='middle') + text(468, 46, 'the finished faces, edges, corners', 13, MUTED, 'middle')
    d = plate['dimensions']
    steps = [f"sketch: rectangle {d['length']:g} × {d['width']:g}", f"extrude: up {d['thickness']:g}", f"sketch: circle, radius {d['hole_radius']:g}", 'extrude: cut through']
    b += rect(18, 64, 188, 132, '#f6efdc', GOLD)
    for i, step in enumerate(steps):
        b += text(30, 90 + i * 28, f'{i + 1}', 13, GOLD, bold=True) + text(46, 90 + i * 28, step, 13, INK)
    # the solid, drawn from the edges the kernel stored
    scale, origin = 2.25, (468, 168)
    centre = np.array([0.0, 0.0, d['thickness'] / 2])
    corners = np.array([[sx * d['length'] / 2, sy * d['width'] / 2, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (0, d['thickness'])])
    hidden = corners[int(np.argmax(view(corners - centre, 1, (0, 0))[1]))]
    real_corners = set()
    for edge in plate['edges']:
        if edge['kind'] != 'boundary':
            continue
        pts = np.array(edge['points'])
        screen = view(pts - centre, scale, origin)[0]
        touches_hidden = edge['type'] == 'LINE' and (np.allclose(pts[0], hidden) or np.allclose(pts[-1], hidden))
        bottom_circle = edge['type'] == 'CIRCLE' and abs(pts[0][2]) < 1e-6
        if edge['type'] == 'LINE':
            real_corners.update([tuple(pts[0]), tuple(pts[-1])])
        b += poly(screen, BLUE, 1.6 if (touches_hidden or bottom_circle) else 2.3, '5 4' if (touches_hidden or bottom_circle) else None)
    b += text(468, 236, f"{plate['faces']} faces: {plate['face_types']['PLANE']} planes + {plate['face_types']['CYLINDER']} cylinder", 13, INK, 'middle')
    b += text(468, 254, f"{plate['real_edges']} edges · {len(real_corners)} corners", 13, INK, 'middle')
    # arrows between the two
    b += arrow([(222, 112), (352, 112)], GOLD, 2.6, head=9)
    b += text(287, 98, 'the CAD kernel runs it', 13, INK, 'middle', True) + text(287, 131, 'automatic · one answer', 12.5, MUTED, 'middle')
    b += arrow([(352, 172), (222, 172)], TEAL, 2.0, '6 5', head=9)
    b += text(287, 192, 'recover a recipe', 13, INK, 'middle', True) + text(287, 209, 'a guess · many answers', 12.5, MUTED, 'middle')
    b += text(112, 218, 'easy to edit: change one number', 12.5, MUTED, 'middle')
    b += text(112, 236, 'limited to the moves it knows', 12.5, MUTED, 'middle')
    return save('forms.svg', 'The same plate with a hole written as a recipe and as a B-rep, with an arrow each way between them', b, 272), {
        'faces': plate['faces'], 'planes': plate['face_types']['PLANE'], 'cylinders': plate['face_types']['CYLINDER'], 'edges': plate['real_edges'], 'corners': len(real_corners)}


# ---------------------------------------------------------------- shaded pictures of small solids
# Each solid is described by a distance function: for any point in space it returns how far the
# surface is (negative inside). A ray is walked forward by that distance until it reaches the surface.
def sd_box(p, lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    q = np.abs(p - (lo + hi) / 2) - (hi - lo) / 2
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0)


def sd_post(p, radius, z0, z1):
    side = np.hypot(p[..., 0], p[..., 1]) - radius
    cap = np.abs(p[..., 2] - (z0 + z1) / 2) - (z1 - z0) / 2
    return np.minimum(np.maximum(side, cap), 0) + np.hypot(np.maximum(side, 0), np.maximum(cap, 0))


def sd_plate(p):
    return sd_box(p, (-30, -20, 0), (30, 20, 10))


def sd_plate_with_hole(p):
    return np.maximum(sd_plate(p), 8 - np.hypot(p[..., 0], p[..., 1]))


def sd_bracket(p):
    return np.minimum(sd_box(p, (0, -30, 0), (50, 0, 10)), sd_box(p, (0, -30, 0), (10, 0, 40)))


def sd_boss(p):
    return np.minimum(sd_box(p, (-25, -25, 0), (25, 25, 10)), sd_post(p, 15, 5, 35))


def sd_ball(p):
    return np.linalg.norm(p, axis=-1) - 22


def sd_rounded(p):
    q = np.abs(p - (0, 0, 12)) - (np.array([25.0, 18.0, 12.0]) - 6)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - 6


def sd_pipe(p):
    ring = np.hypot(p[..., 0] - 40, p[..., 2]) - 40                 # distance from the bend's center line, in the x-z plane
    tube = np.hypot(ring, p[..., 1]) - 8
    return np.maximum(np.maximum(tube, -p[..., 2]), p[..., 0] - 40)   # keep the quarter that rises and then turns toward +x


def sd_loft(p):
    t = np.clip(p[..., 2] / 40, 0, 1)
    q = np.abs(p[..., :2]) - 22
    square = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0)
    circle = np.hypot(p[..., 0], p[..., 1]) - 14
    return np.maximum(np.maximum((1 - t) * square + t * circle, -p[..., 2]), p[..., 2] - 40)


def sd_chamfer(p):
    box = sd_box(p, (-25, -18, 0), (25, 18, 24))
    slant = np.maximum(np.abs(p[..., 0]) + p[..., 2] - (25 + 24 - 6), np.abs(p[..., 1]) + p[..., 2] - (18 + 24 - 6)) / math.sqrt(2)
    return np.maximum(box, slant)                                    # the four top edges cut off at 45 degrees, 6 wide


def sd_shell(p):
    return np.maximum(sd_box(p, (-25, -18, 0), (25, 18, 24)), -sd_box(p, (-21, -14, 4), (21, 14, 60)))   # walls and floor 4 thick, open at the top


def sd_plate_rims(p, hole=8.0, thick=10.0, f=3.0):
    """The plate with a hole, with both rims of the hole rounded with radius f."""
    r, z = np.hypot(p[..., 0], p[..., 1]), p[..., 2]
    plate = np.maximum(sd_box(p, (-30, -20, 0), (30, 20, thick)), hole - r)
    for centre_z, beyond in ((thick - f, (thick - f) - z), (f, z - f)):      # top rim, bottom rim
        gone = np.maximum(np.maximum(r - (hole + f), beyond), f - np.hypot(r - (hole + f), z - centre_z))   # negative in the sliver the fillet removes
        plate = np.maximum(plate, -gone)
    return plate


def sd_pyramid(p, half=22.0, top=36.0):
    side = np.maximum(np.abs(p[..., 0]), np.abs(p[..., 1])) * top + p[..., 2] * half - top * half      # the four leaning faces
    return np.maximum(side / math.hypot(top, half), -p[..., 2])


SLICE_COUNT, SLICE_GAP = 10, 3.0


def sd_slices(p):
    """The plate with a hole cut into SLICE_COUNT flat slices, pulled apart so that every slice shows."""
    thick = 10.0 / SLICE_COUNT
    pitch = thick + SLICE_GAP
    nearest = np.clip(np.round((p[..., 2] - thick / 2) / pitch), 0, SLICE_COUNT - 1)          # which slice this point is closest to
    q = p - np.stack([np.zeros_like(nearest), np.zeros_like(nearest), nearest * pitch], axis=-1)   # fold every slice onto the lowest one
    return np.maximum(sd_box(q, (-30, -20, 0), (30, 20, thick)), 8 - np.hypot(q[..., 0], q[..., 1]))


def sd_cube(p):
    return sd_box(p, (-20, -20, 0), (20, 20, 40))


def sd_can(p):
    return sd_post(p, 20, 0, 50)


def paint_plate(point, normal):
    """Face numbers for the plate with a hole: 0 top, 1 front, 2 right, 3 the wall of the hole."""
    label = np.full(point.shape[:-1], 3)
    label[normal[..., 0] > 0.9] = 2
    label[normal[..., 1] < -0.9] = 1
    label[normal[..., 2] > 0.9] = 0
    label[(np.hypot(point[..., 0], point[..., 1]) < 8.4) & (normal[..., 2] < 0.9)] = 3
    return label


def halo(svg):
    """The same text with a light rim, so that it reads on top of a picture."""
    return svg.replace('<text ', '<text paint-order="stroke" stroke="#fffdfb" stroke-width="3.4" stroke-linejoin="round" ', 1)


def paint_boss(point, normal):
    """Face numbers for the block with a round post: 0 block top, 1 front, 2 right, 3 side of the post, 4 top of the post."""
    label = np.full(point.shape[:-1], 3)
    label[normal[..., 0] > 0.9] = 2
    label[normal[..., 1] < -0.9] = 1
    label[normal[..., 2] > 0.9] = 0
    label[(normal[..., 2] > 0.9) & (point[..., 2] > 20)] = 4
    label[(label == 2) & (np.hypot(point[..., 0], point[..., 1]) < 16) & (point[..., 2] > 10.5)] = 3
    label[(label == 1) & (np.hypot(point[..., 0], point[..., 1]) < 16) & (point[..., 2] > 10.5)] = 3
    return label


SOLIDS = {  # distance function, bounding box, how careful the ray walk must be
    'plate-solid': (sd_plate, ((-30, -20, 0), (30, 20, 10)), 0.95),
    'plate': (sd_plate_with_hole, ((-30, -20, 0), (30, 20, 10)), 0.9),
    'bracket': (sd_bracket, ((0, -30, 0), (50, 0, 40)), 0.9),
    'boss': (sd_boss, ((-25, -25, 0), (25, 25, 35)), 0.9),
    'ball': (sd_ball, ((-22, -22, -22), (22, 22, 22)), 1.0),
    'rounded': (sd_rounded, ((-25, -18, 0), (25, 18, 24)), 1.0),
    'pipe': (sd_pipe, ((-8, -8, 0), (40, 8, 48)), 0.8),
    'loft': (sd_loft, ((-22, -22, 0), (22, 22, 40)), 0.55),
    'chamfer': (sd_chamfer, ((-25, -18, 0), (25, 18, 24)), 0.9),
    'shell': (sd_shell, ((-25, -18, 0), (25, 18, 24)), 0.9),
    'plate-rims': (sd_plate_rims, ((-30, -20, 0), (30, 20, 10)), 0.8),
    'pyramid': (sd_pyramid, ((-22, -22, 0), (22, 22, 36)), 0.9),
    'slices': (sd_slices, ((-30, -20, 0), (30, 20, 10 + (SLICE_COUNT - 1) * SLICE_GAP)), 0.8),
    'cube': (sd_cube, ((-20, -20, 0), (20, 20, 40)), 0.9),
    'can': (sd_can, ((-20, -20, 0), (20, 20, 50)), 0.9),
}
VIEW_RIGHT = np.cross([0.0, 0.0, 1.0], TOWARD_VIEWER) / np.linalg.norm(np.cross([0.0, 0.0, 1.0], TOWARD_VIEWER))
VIEW_UP = np.cross(TOWARD_VIEWER, VIEW_RIGHT)


def solid_volume(key, n=72):
    """Volume of a distance-function solid, by counting grid points inside it."""
    sdf, (lo, hi), _ = SOLIDS[key]
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    axes = [np.linspace(lo[k], hi[k], n, endpoint=False) + (hi[k] - lo[k]) / (2 * n) for k in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), axis=-1)
    return float((sdf(grid) < 0).mean() * np.prod(hi - lo))


def shade_solid(key, width, height, scale, centre, steps=96, paint=None, palette=None, mode='shade'):
    """Picture of a solid, (2·height, 2·width, 3) uint8. A world point q lands where view(q − centre, scale, tile centre) puts it.

    paint(point, normal) gives every visible point a face number and palette gives each number a colour.
    mode 'shade' is a lit picture, 'regions' paints each face in one flat colour, 'edges' shows only the edge pixels."""
    sdf, (lo, hi), relax = SOLIDS[key]
    fine = 4                                                   # rays per displayed pixel, per axis; averaged down to 2
    gx = (np.arange(width * fine) + 0.5 - width * fine / 2) / (fine * scale)
    gy = (height * fine / 2 - np.arange(height * fine) - 0.5) / (fine * scale)
    gx, gy = np.meshgrid(gx, gy)
    reach = float(np.linalg.norm(np.asarray(hi, float) - lo)) + 40
    origin = np.asarray(centre, float) + gx[..., None] * VIEW_RIGHT + gy[..., None] * VIEW_UP + reach * TOWARD_VIEWER
    travelled = np.zeros(gx.shape)
    for _ in range(int(steps / relax)):
        distance = sdf(origin - travelled[..., None] * TOWARD_VIEWER)
        travelled = np.minimum(travelled + relax * distance, 2 * reach)
    point = origin - travelled[..., None] * TOWARD_VIEWER
    hit = (np.abs(sdf(point)) < 0.05) & (travelled < 2 * reach - 1)
    eps = 0.04
    normal = np.stack([sdf(point + eps * np.eye(3)[k]) - sdf(point - eps * np.eye(3)[k]) for k in range(3)], axis=-1)
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
    light = np.array([-0.42, -0.58, 0.70])
    light /= np.linalg.norm(light)
    tone = 0.60 + 0.40 * np.clip(normal @ light, 0, 1)
    base = np.array([214, 226, 236.0]) if paint is None else np.asarray(palette, float)[paint(point, normal)]
    dark = np.array([30, 42, 51.0])
    if mode == 'shade':
        image = np.where(hit[..., None], tone[..., None] * base, np.array([254, 253, 251.0]))
    elif mode == 'regions':
        image = np.where(hit[..., None], base * np.ones(hit.shape + (3,)), dark)
    else:
        image = dark * np.ones(hit.shape + (3,))
    edge = np.zeros(hit.shape, bool)
    for axis in (0, 1):
        for shift in (1, -1):
            other_hit = np.roll(hit, shift, axis)
            other_normal = np.roll(normal, shift, axis)
            other_depth = np.roll(travelled, shift, axis)
            crease = (np.einsum('...k,...k', normal, other_normal) < 0.80) | (np.abs(travelled - other_depth) > 1.0)
            edge |= hit & (~other_hit | crease)
    wide = edge.copy()
    for axis in (0, 1):
        for shift in (1, -1):
            wide |= np.roll(edge, shift, axis)
    if mode == 'shade':
        image[wide] = (62, 92, 118)
    elif mode == 'edges':
        image[wide] = (250, 250, 246)
    h, w = hit.shape
    small = image.reshape(h // 2, 2, w // 2, 2, 3).mean(axis=(1, 3))
    return np.clip(small, 0, 255).astype(np.uint8)


def solid_tile(key, x, y, width, height, scale, centre=None, **style):
    lo, hi = (np.asarray(v, float) for v in SOLIDS[key][1])
    centre = (lo + hi) / 2 if centre is None else centre
    picture = shade_solid(key, width, height, scale, centre, **style)
    place = lambda q: view(np.asarray(q, float) - centre, scale, (x + width / 2, y + height / 2))[0]
    return f'<image x="{x:.1f}" y="{y:.1f}" width="{width}" height="{height}" href="{png_data_uri(picture)}"/>', place


def fit_scale(keys, width, height, margin=10):
    best = 1e9
    for key in keys:
        lo, hi = (np.asarray(v, float) for v in SOLIDS[key][1])
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - (lo + hi) / 2
        flat = view(corners, 1.0, (0, 0))[0]
        best = min(best, (width - 2 * margin) / (2 * np.abs(flat[:, 0]).max()), (height - 2 * margin) / (2 * np.abs(flat[:, 1]).max()))
    return best


FACE_WORD = {'PLANE': 'flat', 'CYLINDER': 'cylinder', 'SPHERE': 'sphere', 'TORUS': 'donut', 'REVOLUTION': 'curved tube', 'BSPLINE': 'free-form', 'CONE': 'cone'}


def face_words(face_types):
    order = ['PLANE', 'CYLINDER', 'SPHERE', 'CONE', 'TORUS', 'REVOLUTION', 'BSPLINE']
    parts = [f"{face_types[k]} {FACE_WORD.get(k, k.lower())}" for k in order if k in face_types] + [f'{n} {k.lower()}' for k, n in face_types.items() if k not in order]
    return ' + '.join(parts)


def mono(x, y, s, size=11.5, color=INK, bold=False, char=None):
    """Monospace text. With char set, every character is given exactly that width, so positions computed from character counts hold in any font."""
    fit = f' textLength="{char * len(s):.1f}" lengthAdjust="spacingAndGlyphs"' if char and s.strip() else ''
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Menlo, Consolas, \'DejaVu Sans Mono\', monospace" font-size="{size}" fill="{color}"'
            f' font-weight="{600 if bold else 400}" xml:space="preserve"{fit}>{escape(s)}</text>')


def recipe_steps(examples):
    steps = examples['recipe_steps']
    d = examples['plate']['dimensions']
    width, height, top = 138, 100, 44
    scale = fit_scale(['plate'], width, height, 12)
    centre = np.array([0.0, 0.0, d['thickness'] / 2])
    b = ''
    notes = []
    for k, step in enumerate(steps):
        x = 12 + k * 146
        place = lambda q, x=x: view(np.asarray(q, float) - centre, scale, (x + width / 2, top + height / 2))[0]
        b += text(x + width / 2, 28, f"{k + 1}   {step['step']}", 15, INK, 'middle', True)
        half_l, half_w = d['length'] / 2, d['width'] / 2
        if step['solid'] is None:                                       # the first sketch: a flat outline, no solid yet
            outline = [(-half_l, -half_w, 0), (half_l, -half_w, 0), (half_l, half_w, 0), (-half_l, half_w, 0)]
            b += poly(place(outline), GOLD, 2.6, close=True, fill='#f6efdc')
        else:
            key = 'plate' if 'CYLINDER' in step['solid']['face_types'] else 'plate-solid'
            image, _ = solid_tile(key, x, top, width, height, scale, centre)
            b += image
            if step['step'] == 'sketch':                                # the second sketch: a circle drawn on the top face
                ring = [(d['hole_radius'] * math.cos(a), d['hole_radius'] * math.sin(a), d['thickness']) for a in np.linspace(0, 2 * math.pi, 73)]
                b += poly(place(ring), GOLD, 2.6, close=True, fill='#f6efdc')
            elif key == 'plate-solid':
                a0, a1 = place([(0, 0, d['thickness'] + 1)])[0], place([(0, 0, d['thickness'] + 17)])[0]
                b += arrow([tuple(a0), tuple(a1)], GOLD, 2.6, head=7)
        b += text(x + width / 2, top + height + 18, step['friendly'], 13, INK, 'middle')
        b += mono(x + width / 2 - 3.45 * len(step['call']), top + height + 37, step['call'], 11.5, MUTED)
        if step['step'] == 'sketch':
            note = 'a flat drawing, no solid yet' if step['solid'] is None else 'a flat drawing on the top face'
            color = GOLD
        else:
            note = 'solid: ' + face_words(step['solid']['face_types']) + (' faces' if step['solid']['faces'] > 1 else ' face')
            color = TEAL
        notes.append(note)
        for i, line in enumerate(wrap(note, 23)):
            b += text(x + width / 2, top + height + 56 + i * 15, line, 12, color, 'middle')
        if k:
            b += arrow([(x - 8, top + height / 2), (x + 2, top + height / 2)], MUTED, 1.6, head=5)
    return save('recipe-steps.svg', 'The plate recipe in four pictures: a rectangle is sketched, pulled up into a plate, a circle is sketched on top, and the circle is cut through', b, top + height + 92), {
        'calls': [s['call'] for s in steps], 'notes': notes}


def moves_examples(examples):
    items = {item['id']: item for item in examples['move_examples']}
    volumes = {}
    b = ''
    y = 14
    for group, title, color, width, height, pitch in (('can', 'Sketch and extrude can build these', TEAL, 180, 126, 194), ('cannot', 'Sketch and extrude cannot build these', '#b5533c', 138, 112, 146)):
        row = [item for item in examples['move_examples'] if item['group'] == group]
        scale = fit_scale([item['id'] for item in row], width, height, 10)
        b += text(16, y + 16, title, 15.5, color, bold=True)
        y += 28
        for k, item in enumerate(row):
            x = 14 + k * pitch if group == 'can' else 12 + k * pitch
            image, _ = solid_tile(item['id'], x, y, width, height, scale)
            b += image
            b += text(x + width / 2, y + height + 16, item['name'], 13, INK, 'middle', True)
            b += text(x + width / 2, y + height + 33, item['move'] if group == 'can' else 'needs ' + item['move'], 12.5, color, 'middle', group == 'cannot')
            faces = face_words(item['face_types'])
            for i, line in enumerate(wrap('faces: ' + faces, 26 if group == 'can' else 22)):
                b += text(x + width / 2, y + height + 50 + i * 14, line, 11.5, MUTED, 'middle')
            volumes[item['id']] = {'picture_mm3': round(solid_volume(item['id']), 1), 'kernel_mm3': item['volume_mm3']}
        y += height + 84
        if group == 'can':
            b += seg((16, y - 10), (W - 16, y - 10), LINE, 1)
            y += 4
    b += text(300, y + 4, 'The face lists were read from the same solids built in a CAD kernel with exactly these moves.', 12, MUTED, 'middle')
    return save('moves.svg', 'Seven small solids. Three can be built with sketch and extrude only: a plate with a hole, an L-shaped bracket, and a block with a round post. Four cannot: a ball, a block with rounded edges, a bent pipe, and a free curved skin', b, y + 20), {'volumes': volumes}


# ---------------------------------------------------------------- the moves by name, and four ways to write a recipe
KNOWN_BY = {'all': ('all six papers', TEAL), 'two': ('FutureCAD, CADENA', GOLD), 'one': ('CADENA only', '#b5533c')}
NAMED_MOVES = [  # move, the example solid that shows it, what it does, who knows it
    ('extrude', 'bracket', ['Pull a flat sketch', 'straight out.'], 'all'),
    ('revolve', 'ball', ['Spin a flat sketch', 'around an axis.'], 'two'),
    ('fillet', 'rounded', ['Round the edges.'], 'two'),
    ('chamfer', 'chamfer', ['Cut the edges off', 'at a slant.'], 'two'),
    ('shell', 'shell', ['Hollow the solid,', 'keep thin walls.'], 'two'),
    ('loft', 'loft', ['Stretch a skin between', 'two different sketches.'], 'one'),
    ('sweep', 'pipe', ['Drag a sketch', 'along a path.'], 'one'),
]


def move_call(item, move):
    """The call of this move, copied from the lines that built the example solid."""
    args = re.search(rf'\.{move}\(([^()]*(?:\([^()]*\)[^()]*)*)\)', ' '.join(item['code'])).group(1)
    first = args.split(',')[0]
    return f'.{move}({first}, …)' if ',' in args else f'.{move}({args})'


def moves_named(examples):
    items = {item['id']: item for item in examples['move_examples']}
    width, height, pitch = 138, 100, 146
    scale = fit_scale([key for _, key, _, _ in NAMED_MOVES], width, height, 9)
    b, volumes, calls = '', {}, {}
    for k, (move, key, what, who) in enumerate(NAMED_MOVES):
        x, y = 12 + (k % 4) * pitch, 12 + (k // 4) * 196
        image, _ = solid_tile(key, x, y, width, height, scale)
        calls[move] = move_call(items[key], move)
        label, color = KNOWN_BY[who]
        b += image + text(x + width / 2, y + height + 17, move, 15, INK, 'middle', True)
        b += mono(x + width / 2 - 3.3 * len(calls[move]), y + height + 34, calls[move], 11, MUTED, char=6.6)
        for i, line in enumerate(what):
            b += text(x + width / 2, y + height + 52 + i * 15, line, 12.5, INK, 'middle')
        tag = 6.4 * len(label) + 16
        b += rect(x + width / 2 - tag / 2, y + height + 74, tag, 19, 'none', color, 1.3, 9) + text(x + width / 2, y + height + 87.5, label, 11.5, color, 'middle', True)
        volumes[key] = {'picture_mm3': round(solid_volume(key), 1), 'kernel_mm3': items[key]['volume_mm3']}
    x, y = 12 + 3 * pitch, 12 + 196                                   # the free place in the second row
    b += rect(x + 2, y + 16, width - 4, 150, '#f7f6f2', LINE, 1, 8)
    for i, line in enumerate(['Sketch is not', 'drawn here. It is', 'the flat drawing', 'that each of these', 'moves starts from.']):
        b += text(x + width / 2, y + 44 + i * 17, line, 12.5, MUTED, 'middle')
    b += text(x + width / 2, y + 142, 'The tag shows which', 11.5, MUTED, 'middle') + text(x + width / 2, y + 157, 'papers know the move.', 11.5, MUTED, 'middle')
    return save('moves-named.svg', 'Seven moves by name, each with a small solid built with it: extrude, revolve, fillet, chamfer, shell, loft, and sweep. A tag under each move says which of the six recipe papers know it', b, 12 + 2 * 196 + 6), {
        'calls': calls, 'known_by': {move: KNOWN_BY[who][0] for move, _, _, who in NAMED_MOVES}, 'volumes': volumes}


DENSE_WORD, DENSE_NUMBER, DENSE_END = INK, BLUE, '#8a877c'


def dense_colored(x, y, s, size, char):
    """Dense recipe text with words dark, numbers blue and end markers grey."""
    out, cx = '', x
    for piece in re.findall(r'<[a-z_]+>|[a-z]+|-?\d+|[, ]', s):
        if piece.strip():
            color = DENSE_END if piece.startswith('<') else DENSE_NUMBER if piece.lstrip('-').isdigit() else MUTED if piece == ',' else DENSE_WORD
            out += mono(cx, y, piece, size, color, piece.isalpha(), char)
        cx += char * len(piece)
    return out


def dense_wrap(s, limit):
    lines, current = [], ''
    for token in s.split(' '):
        if current and len(current) + 1 + len(token) > limit:
            lines.append(current)
            current = token
        else:
            current = (current + ' ' + token).strip()
    return lines + [current]


def recipe_dense(examples):
    formats = examples['recipe_formats']
    dense = formats['dense']
    parts = dense['parts']
    steps = formats['grid_steps']

    # 1. the whole text
    b = text(16, 28, '1. The whole recipe for the plate', 15.5, bold=True)
    y, char, count = 52, 7.1, {'sketch': 0, 'extrude': 0}
    for part in parts:
        count[part['kind']] += 1
        color = GOLD if part['kind'] == 'sketch' else TEAL
        b += seg((18, y - 9), (18, y + 8 + 17 * len(dense_wrap(part['text'], 76))), color, 3)
        b += text(28, y, f"{part['kind']} {count[part['kind']]}: {part['what']}", 12, color, bold=True)
        for line in dense_wrap(part['text'], 76):
            y += 17
            b += dense_colored(28, y, line, 11.8, char)
        y += 26
    y -= 4
    for x, swatch, color, bold, label in ((28, 'line', DENSE_WORD, True, 'a word: what to draw or do'), (232, '57', DENSE_NUMBER, False, 'a number: a step on a grid'),
                                          (422, '<…_end>', DENSE_END, False, 'an end marker')):
        b += mono(x, y, swatch, 11.8, color, bold, char) + text(x + char * len(swatch) + 8, y, label, 12, MUTED)
    y += 18
    b += seg((16, y), (W - 16, y), LINE, 1)

    # 2. the grid
    y += 26
    b += text(16, y, f'2. The numbers are steps on a grid, from 0 to {steps - 1}', 15.5, bold=True)
    size, top = 168, y + 34
    sketches = [part for part in parts if part['kind'] == 'sketch']
    for k, part in enumerate(sketches):
        left = 44 + k * 212
        at = lambda q, left=left: (left + q[0] * size / (steps - 1), top + size - q[1] * size / (steps - 1))
        b += text(left + size / 2, top - 10, f"sketch {k + 1}: {part['what']}", 12.5, GOLD, 'middle', True)
        for step in range(0, steps, 8):
            b += seg(at((step, 0)), at((step, steps - 1)), '#ecebe4', 1) + seg(at((0, step)), at((steps - 1, step)), '#ecebe4', 1)
        b += f'<rect x="{left}" y="{top}" width="{size}" height="{size}" fill="none" stroke="#b7b5ac" stroke-width="1.2"/>'
        b += text(left - 5, top + size + 4, '0', 11, MUTED, 'end') + text(left - 5, top + 9, str(steps - 1), 11, MUTED, 'end')
        b += text(left + size, top + size + 15, str(steps - 1), 11, MUTED, 'middle') + text(left, top + size + 15, '0', 11, MUTED, 'middle')
        points = part['points']
        if 'circle' in part['text']:
            (tx, ty), (bx, by), (rx, ry), (lx, ly) = points                      # top, bottom, right, left
            cx, cy, radius = (rx + lx) / 2, (ty + by) / 2, (abs(ty - by) + abs(rx - lx)) / 4
            ring = [at((cx + radius * math.cos(a), cy + radius * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 97)]
            b += poly(ring, BLUE, 2.2, close=True, fill='#eaf0f4')
            for (qx, qy), dx, dy, anchor in zip(points, (0, 0, -7, 7), (-8, 17, 4, 4), ('middle', 'middle', 'end', 'start')):
                px, py = at((qx, qy))
                b += dot((px, py), 4.2, GOLD) + text(px + dx, py + dy, f'{qx},{qy}', 12, INK, anchor, True)
        else:
            corners = [at(q) for q in points]
            b += poly(corners, BLUE, 2.2, close=True, fill='#eaf0f4')
            for i, (q, c) in enumerate(zip(points, corners)):
                nxt = corners[(i + 1) % len(corners)]
                mid = ((c[0] + nxt[0]) / 2, (c[1] + nxt[1]) / 2)
                ahead = (mid[0] + 0.01 * (nxt[0] - c[0]), mid[1] + 0.01 * (nxt[1] - c[1]))
                b += arrow([mid, ahead], BLUE, 2.2, head=7)
                below = q[1] < (steps - 1) / 2
                b += dot(c, 4.2, GOLD) + text(c[0] + (4 if q[0] < (steps - 1) / 2 else -4), c[1] + (17 if below else -8), f'{q[0]},{q[1]}', 12, INK, 'start' if q[0] < (steps - 1) / 2 else 'end', True)
            b += text(left + size / 2, top + size / 2 + 4, 'start at 5,14', 11.5, MUTED, 'middle') if points[0] == [5, 14] else ''
    notes = ['Every sketch is first', 'stretched until it', 'fills the grid.', '', 'So these numbers do', 'not show the real', 'size. The real size', 'is in the extrude', 'line that follows.']
    for i, line in enumerate(notes):
        b += text(468, top + 16 + i * 16.5, line, 12.5, MUTED)
    y = top + size + 34
    b += text(44 + size / 2, y, 'A line stores only its start point.', 12, MUTED, 'middle') + text(44 + size / 2, y + 15, 'It ends where the next one starts.', 12, MUTED, 'middle')
    b += text(256 + size / 2, y, 'A circle stores four points:', 12, MUTED, 'middle') + text(256 + size / 2, y + 15, 'top, bottom, right, left.', 12, MUTED, 'middle')
    y += 30
    b += seg((16, y), (W - 16, y), LINE, 1)

    # 3. one extrude line
    y += 26
    b += text(16, y, '3. One extrude line, piece by piece', 15.5, bold=True)
    extrude = next(part for part in parts if part['kind'] == 'extrude')
    line, char, x0, y0 = extrude['text'], 9.0, 30, y + 64
    b += dense_colored(x0, y0, line, 15, char)
    field = {f['name']: ','.join(str(n) for n in f['numbers']) for f in extrude['fields']}
    cursor, where = len(extrude['operation']) + 1, {}
    for f in extrude['fields']:
        where[f['name']] = cursor
        cursor += len(field[f['name']]) + 1
    spots = [  # start column, piece, label, side, tier, anchor
        (0, extrude['operation'], 'what to do', 'above', 0, 'start'),
        (where['heights'], field['heights'], 'bottom and top of the pull', 'below', 0, 'start'),
        (where['origin'], field['origin'], 'where the sketch plane sits', 'above', 1, 'start'),
        (where['axes'], field['axes'], 'which way the plane faces', 'below', 1, 'middle'),
        (where['scale'], field['scale'], 'real size of the sketch', 'above', 0, 'middle'),
        (where['centre'], field['centre'], 'real centre of the sketch', 'below', 0, 'middle'),
        (line.index('<'), line[line.index('<'):], 'end marker', 'above', 0, 'middle'),
    ]
    for column, piece, label, side, tier, anchor in spots:
        assert line[column:column + len(piece)] == piece
        left, right = x0 + char * column, x0 + char * (column + len(piece))
        centre = (left + right) / 2
        color = DENSE_END if piece.startswith('<') else INK if piece.isalpha() else DENSE_NUMBER
        if side == 'below':
            b += poly([(left + 1, y0 + 6), (left + 1, y0 + 10), (right - 1, y0 + 10), (right - 1, y0 + 6)], color, 1.4) + seg((centre, y0 + 10), (centre, y0 + 20 + 17 * tier), color, 1.2)
            ty = y0 + 33 + 17 * tier
        else:
            b += poly([(left + 1, y0 - 15), (left + 1, y0 - 19), (right - 1, y0 - 19), (right - 1, y0 - 15)], color, 1.4) + seg((centre, y0 - 19), (centre, y0 - 27 - 17 * tier), color, 1.2)
            ty = y0 - 32 - 17 * tier
        b += text({'start': left, 'middle': centre, 'end': right}[anchor], ty, label, 12.5, INK, anchor)
    y = y0 + 72
    b += seg((16, y), (W - 16, y), LINE, 1)
    back, true = dense['read_back_mm'], dense['true_mm']
    sizes = lambda d, digits: f"{d['length']:.{digits}f} × {d['width']:.{digits}f} × {d['thickness']:.{digits}f} mm, hole radius {d['hole_radius']:.{digits}f} mm"
    b += text(300, y + 21, 'Read back from this text alone:  ' + sizes(back, 1), 12.5, INK, 'middle', True)
    b += text(300, y + 39, 'The real plate:  ' + sizes(true, 0) + f'.  A grid of {steps} steps cannot hold every size exactly.', 12.5, MUTED, 'middle')
    return save('recipe-dense.svg', 'The plate with a hole written as dense text. Top: the whole text, two sketches and two extrudes. Middle: the numbers of each sketch drawn on a grid from 0 to 63. Bottom: one extrude line split into its pieces', b, y + 54), {
        'text': dense['text'], 'numbers': dense['numbers'], 'end_markers': dense['end_markers'], 'read_back_mm': back}


def rim_marks(place, rims, thickness):
    """Gold circles on the rims of the hole: solid for the rim on the top face, dashed for the one underneath."""
    out = ''
    for rim in rims:
        ring = [tuple(q) for q in place([(rim['radius'] * math.cos(a), rim['radius'] * math.sin(a), rim['height']) for a in np.linspace(0, 2 * math.pi, 97)])]
        on_top = abs(rim['height'] - thickness) < 1e-6
        out += poly(ring, GOLD, 3.4, close=True) if on_top else poly(ring, GOLD, 1.6, '3 3', close=True, opacity=0.8)
    return out


def pointer_rims(examples):
    pointer = examples['recipe_formats']['pointer']
    d = examples['plate']['dimensions']
    centre = np.array([0.0, 0.0, d['thickness'] / 2])
    hole, f, thick, half = d['hole_radius'], pointer['radius'], d['thickness'], d['length'] / 2
    quoted = f'"{pointer["sentence"]}"'

    b = text(16, 24, 'The word-pointer in line 3', 12.5, MUTED)
    box = 7.4 * len(quoted) + 24
    b += rect(16, 32, box, 30, '#fbf6e9', GOLD, 1.5, 6) + mono(28, 52, quoted, 12.5, GOLD, True, 7.4)
    b += text(16 + box + 14, 44, 'The sentence names a feature: holes.', 12.5, INK) + text(16 + box + 14, 60, 'A fillet needs edges. Which edges?', 12.5, INK)

    width, height, pitch, top = 184, 106, 196, 104
    scale = fit_scale(['plate'], width, height, 8)
    panels = [('1. Lines 1 and 2 have run', 'plate', ['a plate with one hole,', f"{pointer['edges_in_solid']} edges in all"], INK),
              ('2. BRepGround answers', 'plate', [f"{pointer['edges_picked']} edges: the rims of the hole,", 'on the top and the bottom face'], GOLD),
              ('3. The fillet runs', 'plate-rims', ['both rims are round,', f"radius {f:g}"], INK)]
    for k, (title, key, notes, color) in enumerate(panels):
        x = 12 + k * pitch
        image, place = solid_tile(key, x, top, width, height, scale, centre)
        b += text(x + width / 2, top - 8, title, 13.5, INK, 'middle', True) + image
        if k == 1:
            b += rim_marks(place, pointer['picked'], thick)
        if k:
            b += arrow([(x - 14, top + height / 2), (x + 2, top + height / 2)], MUTED, 1.8, head=6)
        for i, note in enumerate(notes):
            b += text(x + width / 2, top + height + 15 + i * 15, note, 12, color, 'middle', color == GOLD)

    # the same plate cut through the middle
    y = top + height + 56
    b += seg((16, y), (W - 16, y), LINE, 1)
    b += text(16, y + 24, 'What a rim is: the plate cut through the middle, seen from the side', 13.5, INK, bold=True)
    s, base = 3.4, y + 96                                        # pixels per millimeter, and the height of the bottom face on the page
    def section(x0, rounded):
        at = lambda px, pz: (x0 + (px + half) * s, base - pz * s)
        out = ''
        for side in (-1, 1):                                     # the material left and right of the hole
            if rounded:
                low = [(side * (hole + f - f * math.sin(a)), f - f * math.cos(a)) for a in np.linspace(0, math.pi / 2, 13)]
                high = [(side * (hole + f - f * math.cos(a)), thick - f + f * math.sin(a)) for a in np.linspace(0, math.pi / 2, 13)]
                outline = [(side * half, 0)] + low + high + [(side * half, thick)]
                out += poly([at(*q) for q in outline], INK, 1.4, close=True, fill='#dfe6ec')
                out += poly([at(*q) for q in low], GOLD, 3.4) + poly([at(*q) for q in high], GOLD, 3.4)
            else:
                outline = [(side * half, 0), (side * hole, 0), (side * hole, thick), (side * half, thick)]
                out += poly([at(*q) for q in outline], INK, 1.4, close=True, fill='#dfe6ec')
                out += dot(at(side * hole, 0), 4.6) + dot(at(side * hole, thick), 4.6)
        return out, at
    before, at = section(40, False)
    b += before
    b += text(at(-half / 2 - hole / 2, thick)[0], at(0, thick)[1] - 9, 'top face', 12, MUTED, 'middle')
    b += text(at(0, thick / 2)[0], at(0, thick / 2)[1] + 4, 'hole', 12, MUTED, 'middle')
    b += seg((at(-hole, thick)[0] + 3, at(0, thick)[1] - 5), (at(-hole, thick)[0] + 30, at(0, thick)[1] - 24), GOLD, 1.3)
    b += text(at(-hole, thick)[0] + 34, at(0, thick)[1] - 22, 'rim', 12, GOLD, 'start', True)
    b += text(40 + half * s, base + 20, 'before: each rim is a sharp edge (gold dots)', 12, INK, 'middle')
    after, at2 = section(350, True)
    b += after + arrow([(40 + 2 * half * s + 22, base - thick * s / 2), (350 - 22, base - thick * s / 2)], MUTED, 1.8, head=6)
    b += text(350 + half * s, base + 20, f'after: each rim is rounded, radius {f:g}', 12, INK, 'middle')
    b += text(300, base + 44, 'A rim is the edge where the wall of a hole meets a flat face. This hole has two: one on top, one underneath.', 12, MUTED, 'middle')
    return save('pointer-rims.svg', 'How a sentence about holes becomes edges. Three pictures of the plate: before the fillet, with the two rims of the hole marked, and after the rims are rounded. Below, the plate cut through the middle before and after', b, base + 58), {
        'sentence': pointer['sentence'], 'edges_picked': pointer['edges_picked'], 'edges_in_solid': pointer['edges_in_solid'], 'radius': f}


def recipe_code(examples):
    formats = examples['recipe_formats']
    d = examples['plate']['dimensions']
    char, size = 6.9, 11.5
    centre = np.array([0.0, 0.0, d['thickness'] / 2])

    def code_box(x, y, lines, width, mark=None):
        out = rect(x, y, width, 17 * len(lines) + 16, '#f7f6f2', LINE, 1, 6)
        for i, line in enumerate(lines):
            ty = y + 23 + 17 * i
            if mark and mark in line:
                head, tail = line.split(mark)
                out += mono(x + 10, ty, head, size, INK, False, char) + mono(x + 10 + char * len(head), ty, mark, size, GOLD, True, char)
                out += mono(x + 10 + char * (len(head) + len(mark)), ty, tail, size, INK, False, char)
            else:
                out += mono(x + 10, ty, line, size, INK, False, char)
        return out

    def heading(y, title, who):
        return text(16, y, title, 15.5, bold=True) + text(W - 16, y, who, 12.5, MUTED, 'end')

    # A. plain code
    y = 28
    b = heading(y, 'A. Plain CadQuery code', 'cadrille')
    plain = formats['code']['lines']
    b += code_box(16, y + 14, plain, 396)
    width, height = 160, 96
    scale = fit_scale(['plate'], width, height, 8)
    image, _ = solid_tile('plate', 424, y + 2, width, height, scale, centre)
    b += image
    b += text(16, y + 84, 'This code is the recipe. The numbers are the real sizes, and', 12.5, MUTED) + text(16, y + 100, 'CAD software runs the lines as they are.', 12.5, MUTED)
    y += 118
    b += seg((16, y), (W - 16, y), LINE, 1)

    # B. a word-pointer
    y += 28
    pointer = formats['pointer']
    b += heading(y, 'B. CadQuery code with a word-pointer', 'FutureCAD')
    quoted = f'"{pointer["sentence"]}"'
    last = pointer['lines'][-1]
    head, tail = last.split('cq.Query(')
    lines = pointer['lines'][:-1] + [head, '      cq.Query(' + tail.split('), ')[0] + '),', '      ' + tail.split('), ')[1]]
    assert ''.join(part.strip() for part in lines[-3:]).replace('),radius', '), radius') == last
    b += code_box(16, y + 14, lines, 420, quoted)
    for i, note in enumerate(['The sentence stands', 'where the code must', 'name real edges.']):
        b += text(448, y + 62 + i * 16, note, 12.5, GOLD, bold=True)
    y += 14 + 17 * len(lines) + 16 + 12
    width, height = 168, 100
    scale = fit_scale(['plate'], width, height, 8)
    before, place = solid_tile('plate', 16, y, width, height, scale, centre)
    b += before
    b += rim_marks(place, pointer['picked'], d['thickness'])
    after, _ = solid_tile('plate-rims', 16 + width + 44, y, width, height, scale, centre)
    b += after + arrow([(16 + width + 8, y + height / 2), (16 + width + 36, y + height / 2)], MUTED, 1.8, head=6)
    b += text(16, y + height + 14, f"the {pointer['edges_picked']} edges the sentence means:", 12, GOLD, 'start', True)
    b += text(16, y + height + 29, 'the rims of the hole, top and bottom', 12, GOLD, 'start', True)
    b += text(16 + width + 44 + width / 2, y + height + 14, 'after the move: round rims', 12, INK, 'middle', True)
    for i, note in enumerate(['CadQuery cannot read', 'the sentence. A second', 'small network reads it,', 'looks at the solid built', 'so far, and hands back', 'the real edges.']):
        b += text(416, y + 14 + i * 16, note, 12.5, MUTED)
    y += height + 44
    b += seg((16, y), (W - 16, y), LINE, 1)

    # C. one move per round
    y += 28
    b += heading(y, 'C. CadQuery code, one move per round', 'CADENA')
    width, height = 150, 88
    scale = fit_scale(['plate'], width, height, 8)
    y += 16
    rows = []
    for k, item in enumerate(formats['rounds']):
        top = y + k * (height + 34)
        rows.append(top)
        b += text(16, top + 16, f"Round {item['round']}", 13.5, TEAL, bold=True) + text(78, top + 16, 'the model writes one line' if k == 0 else 'the model looks at the picture, then writes one more line', 12.5, MUTED)
        b += code_box(16, top + 26, [item['line']], 380)
        b += arrow([(400, top + 43), (424, top + 43)], MUTED, 1.8, head=6)
        image, _ = solid_tile('plate' if item['faces'] > 6 else 'plate-solid', 430, top, width, height, scale, centre)
        b += image + text(430 + width / 2, top + height + 12, f"run it: {item['faces']} faces", 12, MUTED, 'middle')
    link_y = rows[0] + height + 20
    b += arrow([(440, rows[0] + 76), (440, link_y), (40, link_y), (40, rows[1] + 3)], TEAL, 1.6, '5 4', head=6)
    b += text(232, link_y - 6, 'a picture of the build goes back to the model', 12, TEAL, 'middle', True)
    y = rows[-1] + height + 42
    b += text(300, y, 'The code is the same as in A. What changes is when it is written: one line, a look, the next line.', 12, MUTED, 'middle')
    return save('recipe-code.svg', 'The plate with a hole written as CadQuery code in three ways. A: plain code, two lines. B: code where a sentence about holes points at the two rims of the hole, which are then rounded. C: one line per round, with a picture of the build after each line', b, y + 18), {
        'plain': plain, 'pointer_lines': lines, 'sentence': pointer['sentence'], 'edges_picked': pointer['edges_picked'],
        'rounded_volume': {'picture_mm3': round(solid_volume('plate-rims'), 1), 'kernel_mm3': pointer['volume_mm3']}}


# ---------------------------------------------------------------- the general shape of a recipe and of a B-rep
KIND_STYLE = {'sketch': ('#fbf3df', GOLD), 'move': ('#e6f0ee', TEAL)}
FACE_COLOURS = [(196, 216, 234), (242, 226, 188), (206, 230, 205), (240, 200, 190), (222, 208, 236)]       # one soft colour per face
FACE_HEX = ['#c4d8ea', '#f2e2bc', '#cee6cd', '#f0c8be', '#ded0ec']


def chip(x, y, label, kind, width=58):
    fill, stroke = KIND_STYLE[kind]
    return rect(x, y - 13, width, 19, fill, stroke, 1.3, 9) + text(x + width / 2, y + 1, label, 12.5, stroke, 'middle', True)


def recipe_shape(examples):
    parts = examples['recipe_shapes']
    b = text(16, 28, 'Every recipe has this shape: a list of steps, run from top to bottom', 15.5, bold=True)
    b += chip(16, 56, 'sketch', 'sketch') + text(82, 57, 'a flat drawing: where it is, what outline, how big', 13.5)
    b += chip(16, 82, 'move', 'move') + text(82, 83, 'what to do with the drawing: which move, how far', 13.5)
    y = 104
    width, height = 150, 104
    scale = fit_scale([part['id'] for part in parts], width, height, 8)
    counts = {}
    for part in parts:
        b += seg((16, y), (W - 16, y), LINE, 1)
        rows = len(part['steps'])
        block = max(height + 30, 44 + rows * 25 + 26)
        b += text(16, y + 26, part['name'], 14.5, bold=True)
        for i, step in enumerate(part['steps']):
            ty = y + 54 + i * 25
            b += text(22, ty + 1, str(i + 1), 13, MUTED, 'middle', True) + chip(36, ty, step['kind'], step['kind']) + text(104, ty + 1, step['text'], 13.5)
        b += text(16, y + 54 + rows * 25 + 4, f"{rows} steps, {part['numbers']} numbers", 13, MUTED)
        image, _ = solid_tile(part['id'], W - 16 - width, y + (block - height) / 2, width, height, scale)
        b += image + arrow([(W - 16 - width - 26, y + block / 2), (W - 16 - width - 4, y + block / 2)], MUTED, 1.8, head=6)
        counts[part['id']] = {'steps': rows, 'numbers': part['numbers']}
        y += block
    b += seg((16, y), (W - 16, y), LINE, 1)
    b += text(300, y + 24, 'Three different parts, one shape: sketches and moves in a list. Nothing else is written down.', 13, MUTED, 'middle')
    return save('recipe-shape.svg', 'The general shape of a recipe. A recipe is a list of steps of two kinds, sketch and move. Three parts are shown with their lists: a plate with a hole in four steps, a ball in two, and a block with round edges in three', b, y + 40), {'parts': counts}


def brep_shape(examples):
    brep = examples['plate_brep']
    d = examples['plate']['dimensions']
    faces = {f['name']: f for f in brep['faces']}
    b = text(16, 28, 'Every B-rep has this shape: three lists that point at each other', 15.5, bold=True)

    # the plate, one colour per face
    width, height, x0, y0 = 286, 176, 10, 44
    scale = fit_scale(['plate'], width, height, 26)
    centre = np.array([0.0, 0.0, d['thickness'] / 2])
    image, place = solid_tile('plate', x0, y0, width, height, scale, centre, paint=paint_plate, palette=FACE_COLOURS)
    b += image
    L, Wd, T, R = d['length'] / 2, d['width'] / 2, d['thickness'], d['hole_radius']
    edge = next(e for e in brep['edges'] if e['kind'] == 'LINE' and e['faces'] == ['top', 'front'])
    edge['from'], edge['to'] = sorted([edge['from'], edge['to']])
    a, c = place([edge['from']])[0], place([edge['to']])[0]
    b += seg(tuple(a), tuple(c), GOLD, 4.2)
    corner = max((k['at'] for k in brep['corners']), key=lambda q: float(np.dot(q, TOWARD_VIEWER)))          # the corner nearest to the viewer
    cp = place([corner])[0]
    b += dot(tuple(cp), 5.2)
    labels = [  # text, point on the face, where the label sits, anchor
        ('top face: flat', (-14, 9, T), (24, y0 + 8), 'start'),
        ('wall of the hole: cylinder', (R * math.cos(2.2), R * math.sin(2.2), T * 0.45), (150, y0 + 8), 'start'),
        ('front face: flat', (-24, -Wd, T * 0.3), (16, y0 + height + 4), 'start'),
        ('right face: flat', (L, 10, T * 0.45), (x0 + width - 4, y0 + height + 4), 'end'),
    ]
    for label, on, (tx, ty), anchor in labels:
        q = place([on])[0]
        hook = (tx + (30 if anchor == 'start' else -30), ty + (5 if ty < y0 + 60 else -13))
        b += seg(hook, tuple(q), INK, 1.0, None, 0.7) + dot(tuple(q), 2.2, INK) + text(tx, ty, label, 13, INK, anchor)
    b += text(x0 + 8, y0 + height + 26, '3 more faces are behind: bottom, back, left.', 13, MUTED)
    along = lambda s: (a[0] + s * (c[0] - a[0]), a[1] + s * (c[1] - a[1]))
    b += halo(text(along(0.34)[0], along(0.34)[1] - 9, 'one edge', 13.5, GOLD, 'middle', True))
    b += halo(text(cp[0] - 9, cp[1] + 22, 'one corner', 13.5, INK, 'end', True))

    # the three lists
    lx, lw = 306, 282
    def listing(y, title, rows, more):
        out = rect(lx, y, lw, 32 + sum(22 + 16 * (len(row) - 2) for row in rows) + 24, '#fbfaf6', LINE, 1.2, 8) + text(lx + 12, y + 21, title, 14.5, bold=True)
        ry = y + 32
        for swatch, first, *rest in rows:
            out += swatch(lx + 12, ry + 4) + text(lx + 34, ry + 13, first, 13.5, INK)
            for k, line in enumerate(rest):
                out += text(lx + 34, ry + 30 + 16 * k, line, 13, MUTED)
            ry += 22 + 16 * len(rest)
        return out + text(lx + 12, ry + 13, more, 13, MUTED), ry + 24
    square = lambda colour: (lambda x, y: rect(x, y, 14, 14, colour, '#8a877c', 1, 3))
    line = lambda x, y: seg((x, y + 7), (x + 14, y + 7), GOLD, 4)
    point = lambda x, y: dot((x + 7, y + 7), 4.6)
    top, wall = faces['top'], faces['hole wall']
    face_rows = [(square(FACE_HEX[0]), f"top: a plane, {top['says']}", f"border: {top['border_edges']} edges (4 straight, 1 round)"),
                 (square(FACE_HEX[3]), f"wall of the hole: a cylinder, radius {R:g}", f"border: {wall['border_edges']} edges (both round)")]
    fmt = lambda q: '(' + ', '.join(f'{v:g}'.replace('-', '−') for v in q) + ')'
    edge_rows = [(line, 'a straight line', f"from {fmt(edge['from'])} to {fmt(edge['to'])}", f"joins 2 faces: {edge['faces'][0]} and {edge['faces'][1]}")]
    corner_rows = [(point, f"a point, {fmt(corner)}", f"{next(k['edges_ending_here'] for k in brep['corners'] if k['at'] == corner)} edges end here")]
    y = 44
    part, y1 = listing(y, f"Faces: {brep['counts']['faces']}", face_rows, f"and {brep['counts']['faces'] - len(face_rows)} more faces, written the same way")
    b += part
    part, y2 = listing(y1 + 12, f"Edges: {brep['counts']['edges']}", edge_rows, f"and {brep['counts']['edges'] - 1} more edges")
    b += part
    part, y3 = listing(y2 + 12, f"Corners: {brep['counts']['corners']}", corner_rows, f"and {brep['counts']['corners'] - 1} more corners")
    b += part

    # the same three lists for other solids
    y = max(y3, y0 + height + 40) + 18
    b += seg((16, y), (W - 16, y), LINE, 1)
    b += text(16, y + 24, 'Other solids, the same three lists', 14.5, bold=True)
    cube, can = examples['touching']['cube'], examples['touching']['can']
    others = [('plate', 'The plate', brep['counts']['faces'], brep['counts']['edges'], brep['counts']['corners']),
              ('cube', 'Cube', len(cube['faces']), cube['edges_total'], 8),
              ('can', 'Can', len(can['faces']), can['edges_total'], 0)]
    tile_w, tile_h = 86, 74
    tile_scale = fit_scale(['plate', 'cube', 'can'], tile_w, tile_h, 6)
    for k, (key, name, n_faces, n_edges, n_corners) in enumerate(others):
        x = 16 + k * 192
        image, _ = solid_tile(key, x, y + 34, tile_w, tile_h, tile_scale)
        b += image + text(x + tile_w + 6, y + 56, name, 13.5, bold=True)
        for i, row in enumerate((f'{n_faces} faces', f'{n_edges} edges', f'{n_corners} corners')):
            b += text(x + tile_w + 6, y + 74 + i * 16, row, 13, INK)
    y += 34 + tile_h + 10
    b += text(300, y + 14, 'No steps and no order. Every edge joins exactly two faces, so the skin is closed.', 13, MUTED, 'middle')
    return save('brep-shape.svg', 'The general shape of a B-rep. The plate with a hole with each face in its own colour, one edge and one corner marked, next to three lists: 7 faces, 14 edges, 8 corners. Below, the same counts for a cube and a can', b, y + 30), {
        'counts': brep['counts'], 'cube': [len(cube['faces']), cube['edges_total'], 8], 'can': [len(can['faces']), can['edges_total'], 0],
        'volumes': {key: {'picture_mm3': round(solid_volume(key), 1)} for key in ('cube', 'can')}}


# ---------------------------------------------------------------- two recipes, one solid
def two_recipes(examples):
    clumsy = examples['clumsy_recipe']
    d = examples['plate']['dimensions']
    n = clumsy['slices']
    assert n == SLICE_COUNT
    thick = d['thickness'] / n
    b = text(16, 28, 'Two recipes that build exactly the same solid', 15.5, bold=True)
    half = (W - 48) / 2
    cols = [(16, f"Recipe A: {clumsy['one_cut']['steps']} moves", [('sketch', f"rectangle {d['length']:g} × {d['width']:g}"), ('move', f"extrude: pull it up {d['thickness']:g}"),
                                                                    ('sketch', f"circle, radius {d['hole_radius']:g}"), ('move', 'extrude: cut it through')]),
            (32 + half, f"Recipe B: {n} moves", [('sketch', f"plate outline with a hole, radius {d['hole_radius']:g}"), ('move', f"extrude: pull it up {thick:g}"),
                                                 ('sketch', 'the same outline again, on top'), ('move', f"extrude: pull it up {thick:g}")])]
    for x, title, steps in cols:
        b += rect(x, 42, half, 158, '#fbfaf6', LINE, 1.2, 8) + text(x + 12, 64, title, 14.5, bold=True)
        for i, (kind, words) in enumerate(steps):
            ty = 90 + i * 24
            b += chip(x + 12, ty, kind, kind, 52) + text(x + 72, ty + 1, words, 12.5)
    b += text(32 + half + 12, 90 + 4 * 24 + 1, f'… and so on, {n} slices in all', 12.5, MUTED)
    # pictures: the plate, and the plate as pulled-apart slices
    y = 210
    width, height = 190, 150
    scale = fit_scale(['slices'], width, height, 8)
    plate, _ = solid_tile('plate', 16 + (half - width) / 2, y + 26, width, height - 52, scale)
    slices, _ = solid_tile('slices', 32 + half + (half - width) / 2, y, width, height, scale)
    b += plate + slices
    b += text(16 + half / 2, y + height + 10, 'one block, one cut', 13, INK, 'middle')
    b += text(32 + half + half / 2, y + height + 10, f'{n} thin slices, pulled apart to show them', 13, INK, 'middle')
    y += height + 26
    b += rect(16, y, W - 32, 44, '#eef3f1', TEAL, 1.3, 8)
    b += text(300, y + 19, 'Run in CAD software, both give the same solid', 14, TEAL, 'middle', True)
    b += text(300, y + 36, f"volume {clumsy['one_cut']['volume_mm3']:,.3f} mm³ and {clumsy['stacked']['volume_mm3']:,.3f} mm³, overlap {100 * clumsy['overlap_iou']:.0f}%", 13, INK, 'middle')
    y += 62
    b += text(16, y + 6, f"Now edit: make the hole bigger, radius {d['hole_radius']:g} → 12", 14.5, bold=True)
    box = lambda x, yy: rect(x, yy, 46, 22, '#fbf3df', GOLD, 1.3, 5) + text(x + 23, yy + 15.5, f"{d['hole_radius']:g} → 12", 12.5, GOLD, 'middle', True)
    b += text(16, y + 38, 'Recipe A', 13.5, bold=True) + box(88, y + 22) + text(144, y + 38, f"{clumsy['one_cut']['numbers_to_change_for_a_bigger_hole']} number to change", 13.5)
    b += text(16, y + 72, 'Recipe B', 13.5, bold=True)
    for k in range(clumsy['stacked']['numbers_to_change_for_a_bigger_hole']):
        b += box(88 + k * 50, y + 56)
    y += 96
    b += text(88, y, f"{clumsy['stacked']['numbers_to_change_for_a_bigger_hole']} numbers to change, one in every slice", 13.5)
    b += text(300, y + 26, 'Both are right answers for this solid. Only Recipe A is easy to edit.', 13, MUTED, 'middle')
    return save('two-recipes.svg', f'Two recipes for the plate with a hole. Recipe A sketches a rectangle, pulls it up, and cuts one circle. Recipe B stacks {n} thin ring-shaped slices. Both give the same solid, but a bigger hole means changing 1 number in A and {n} in B', b, y + 42), {
        'slices': n, 'gap_in_picture': SLICE_GAP}


# ---------------------------------------------------------------- AutoBrep: squeezing, the writing order, giving faces first
def toy_compressor():
    """A real, tiny compressor made for the figure: 1,024 points in, 4 words out of 1,000, and back.

    It fits z = a·x² + b·y² + c·x·y + d·x to the points (the squeeze), snaps each of the 4 numbers to 1 of 1,000 values (the words),
    and rebuilds the points from the words (the un-squeeze). AutoBrep's compressor is a trained network; this one only shows the job."""
    u = np.linspace(-1, 1, 32)
    x, y = np.meshgrid(u, u)
    z = 0.34 * x ** 2 - 0.21 * y ** 2 + 0.17 * x * y + 0.09 * x + 0.03 * x ** 3                 # the face that goes in
    basis = np.stack([x ** 2, y ** 2, x * y, x], axis=-1).reshape(-1, 4)
    numbers = np.linalg.lstsq(basis, z.reshape(-1), rcond=None)[0]                                # squeeze: 1,024 heights become 4 numbers
    words = np.clip(np.round((numbers + 0.5) * 999), 0, 999).astype(int)                          # snap each to 1 of 1,000 words
    back = (basis @ (words / 999 - 0.5)).reshape(z.shape)                                         # un-squeeze: 4 words become 1,024 heights again
    return x, y, z, words, back


def autobrep_squeeze(examples):
    x, y, z, words, back = toy_compressor()
    error = float(np.abs(back - z).max())
    b = text(16, 28, 'What the compressor does: squeeze, and un-squeeze', 15.5, bold=True)
    scale, shown = 44, slice(None, None, 3)
    def patch(cx, cy, heights, colour):
        pts = np.stack([x, y, heights * 1.6], axis=-1)
        out = ''
        for row in list(pts[shown]) + list(np.transpose(pts, (1, 0, 2))[shown]):
            out += poly([tuple(q) for q in view(row, scale, (cx, cy))[0]], colour, 0.9, None, opacity=0.55)
        for q in view(pts[shown, shown].reshape(-1, 3), scale, (cx, cy))[0]:
            out += dot(tuple(q), 1.7, colour)
        return out
    top = 138
    b += patch(92, top + 6, z, BLUE) + patch(508, top + 6, back, TEAL)
    b += text(92, 62, 'one face, as points', 13.5, INK, 'middle', True) + text(92, top + 76, f'{z.size:,} points (32 × 32)', 13, MUTED, 'middle')
    b += text(508, 62, 'the face, back again', 13.5, INK, 'middle', True) + text(508, top + 76, f'{z.size:,} points', 13, MUTED, 'middle')
    for k, word in enumerate(words):
        bx = 222 + k * 40
        b += rect(bx, top - 24, 36, 30, '#f6efdc', GOLD, 1.4, 6) + text(bx + 18, top - 4, str(word), 13.5, INK, 'middle', True)
    b += text(300, 62, f'{len(words)} shape-words', 13.5, GOLD, 'middle', True)
    b += text(300, top + 30, 'each word is 1 of 1,000', 13, MUTED, 'middle')
    b += arrow([(172, top - 9), (214, top - 9)], MUTED, 2, head=7) + arrow([(386, top - 9), (428, top - 9)], MUTED, 2, head=7)
    b += text(193, top - 20, 'squeeze', 13, INK, 'middle', True) + text(407, top - 34, 'un-', 13, INK, 'middle', True) + text(407, top - 20, 'squeeze', 13, INK, 'middle', True)
    b += text(300, top + 100, f'After the round trip the points are almost the same: the largest difference is {error:.3f}, on a face 2 wide.', 13, MUTED, 'middle')
    y = top + 116
    b += seg((16, y), (W - 16, y), LINE, 1)
    b += text(16, y + 26, 'Both directions are used, at different times', 14.5, bold=True)
    rows = [('Training', 'real faces', 'squeeze', 'words', 'The big model reads these words and learns to write them.'),
            ('Making a part', 'words the model wrote', 'un-squeeze', 'points', 'A smooth surface is then fitted through the points.')]
    for i, (when, start, action, end, note) in enumerate(rows):
        ry = y + 44 + i * 62
        b += rect(16, ry, W - 32, 52, '#fbfaf6', LINE, 1.2, 8) + text(28, ry + 21, when, 13.5, bold=True)
        b += text(150, ry + 21, start, 13.5) + arrow([(300, ry + 16), (330, ry + 16)], MUTED, 1.8, head=6) + text(340, ry + 21, action, 13.5, GOLD, bold=True)
        b += arrow([(424, ry + 16), (454, ry + 16)], MUTED, 1.8, head=6) + text(464, ry + 21, end, 13.5)
        b += text(150, ry + 41, note, 13, MUTED)
    return save('autobrep-squeeze.svg', 'What squeezing means. A face given as 1,024 points is squeezed into 4 shape-words, and the 4 words are turned back into 1,024 points that are almost the same. Squeezing is used on real faces for training, and un-squeezing on the words the model writes', b, y + 44 + 2 * 62 + 4), {
        'points': int(z.size), 'words': [int(w) for w in words], 'largest_error': round(error, 4)}


RIPPLE_FILL = ['#cfe3df', '#f6efdc', '#e8e4f3']
RIPPLE_STROKE = [TEAL, GOLD, '#7b6aa8']
NET_SPOT = {'Bottom': (1, 2), 'Left': (0, 2), 'Right': (2, 2), 'Front': (1, 3), 'Back': (1, 1), 'Top': (1, 0)}     # the cube unfolded flat: column, row


def cube_net(x, y, cell, order, mark=None):
    """The six faces of the cube unfolded flat, coloured by ripple."""
    ripple = {o['face']: o['ripple'] for o in order}
    out = ''
    for name, (col, row) in NET_SPOT.items():
        fx, fy = x + col * cell, y + row * cell
        strong = mark and name in mark
        out += rect(fx, fy, cell, cell, RIPPLE_FILL[ripple[name]], RIPPLE_STROKE[ripple[name]], 2.6 if strong else 1.4, 2)
        out += text(fx + cell / 2, fy + cell / 2 - 1, name, 12.5, INK, 'middle', True) + text(fx + cell / 2, fy + cell / 2 + 14, f'ripple {ripple[name]}', 12, MUTED, 'middle')
    return out


def stream_rows(y, order, numbers=True):
    """One row per face, in writing order: the face, then the edges that can be written now, each with its tag."""
    out = ''
    for i, item in enumerate(order):
        ry = y + i * 34
        fill, stroke = RIPPLE_FILL[item['ripple']], RIPPLE_STROKE[item['ripple']]
        out += text(26, ry + 16, str(i + 1), 13, MUTED, 'middle', True) if numbers else ''
        out += rect(40, ry, 96, 26, fill, stroke, 1.5, 6) + text(88, ry + 17.5, f"face {item['face']}", 13, INK, 'middle', True)
        for k, other in enumerate(item['edges_to']):
            ex = 146 + k * 110
            out += rect(ex, ry, 104, 26, '#fbfaf6', '#b7b5ac', 1.2, 6) + text(ex + 52, ry + 17.5, f'edge → {other}', 12.5, INK, 'middle')
    return out


def autobrep_stream(examples):
    plan = examples['autobrep_order']
    order = plan['order']
    b = text(16, 28, 'How AutoBrep writes a cube, token by token', 15.5, bold=True)
    cell = 54
    b += cube_net(18, 46, cell, order)
    notes = ['The cube, unfolded flat.', '', f"Writing starts at one face: {plan['start']}.", 'Then come all faces that touch it,', 'then the faces that touch those.',
             f"Like ripples in water: {plan['ripples']} ripples here."]
    for i, line in enumerate(notes):
        b += text(200, 80 + i * 20, line, 13.5, INK if i else MUTED)
    b += rect(200, 206, 388, 40, '#fbfaf6', LINE, 1.2, 8)
    b += text(212, 223, f"A face is {plan['tokens_per_face']} tokens: 6 for its box, 4 shape-words.", 13)
    b += text(212, 240, f"An edge is {plan['tokens_per_edge']} tokens: 6 for its box, 2 shape-words, 1 tag.", 13)
    y = 46 + 4 * cell + 22
    b += seg((16, y), (W - 16, y), LINE, 1)
    b += text(16, y + 24, 'The row of tokens, read from top to bottom', 14.5, bold=True)
    b += stream_rows(y + 38, order)
    y += 38 + len(order) * 34 + 6
    b += seg((16, y), (W - 16, y), LINE, 1)
    lines = ['"edge → Bottom" is the tag. It says: this edge joins the face written just before it to the face Bottom.',
             'An edge is written once, as soon as both of its faces have been written.',
             f"{len(order)} faces × {plan['tokens_per_face']} + {plan['edges_written']} edges × {plan['tokens_per_edge']} = {plan['tokens_total']} tokens, and the whole cube is said."]
    for i, line in enumerate(lines):
        b += text(16, y + 22 + i * 19, line, 13, INK if i < 2 else MUTED)
    return save('autobrep-stream.svg', 'The order in which AutoBrep writes a cube. The cube is unfolded flat and coloured by ripple: the bottom face first, then the four side faces, then the top. Below, one row per face shows the face followed by its edges, each edge tagged with the earlier face it joins', b, y + 22 + 3 * 19), {
        'order': [o['face'] for o in order], 'edges_written': plan['edges_written'], 'tokens_total': plan['tokens_total']}


def autobrep_autocomplete(examples):
    plan = examples['autobrep_autocomplete']
    order = plan['order']
    given = [o for o in order if o['given']]
    rest = [o for o in order if not o['given']]
    b = text(16, 28, 'Giving faces first: you start the row, the model finishes it', 15.5, bold=True)
    cell = 54
    b += cube_net(18, 46, cell, order, mark=[o['face'] for o in given])
    steps = [(0, '1. You already have a part, as a B-rep (a STEP file).'),
             (0, f"2. You pick the faces to keep. Here: {' and '.join(o['face'] for o in given)}."),
             (0, '3. A script turns each picked face into tokens:'),
             (17, 'its box, and its points squeezed into shape-words.'),
             (0, '4. Those tokens go at the start of the row.'),
             (0, '5. The model writes on from there.'),
             (17, 'Your tokens stay exactly as they are.')]
    for i, (indent, line) in enumerate(steps):
        b += text(200 + indent, 70 + i * 21, line, 13.5)
    y = 46 + 4 * cell + 20
    b += seg((16, y), (W - 16, y), LINE, 1)
    y += 14
    block = len(given) * 34 + 30
    b += rect(16, y, W - 32, block, '#fffdf5', GOLD, 1.6, 8) + text(28, y + 20, 'You give these', 14, GOLD, bold=True)
    b += stream_rows(y + 30, given, numbers=False)
    for i, item in enumerate(given):
        ex = 146 + len(item['edges_to']) * 110
        b += rect(ex, y + 30 + i * 34, 184, 26, '#fffdf5', GOLD, 1.2, 6, '4 3') + text(ex + 92, y + 47.5 + i * 34, f"{item['open_edges']} edges still open", 12.5, GOLD, 'middle')
    y += block + 10
    block = len(rest) * 34 + 30
    b += rect(16, y, W - 32, block, '#fbfaf6', '#b7b5ac', 1.4, 8) + text(28, y + 20, 'The model writes these', 14, INK, bold=True)
    b += stream_rows(y + 30, rest, numbers=False)
    y += block + 10
    lines = ['"Still open" means: this edge of your face has no second face yet.', 'The model has to attach one of its new faces to it.',
             'You also give a box: the space the finished part may fill.']
    for i, line in enumerate(lines):
        b += text(16, y + 16 + i * 19, line, 13, MUTED)
    y += 19
    return save('autobrep-autocomplete.svg', 'Giving faces first. Two faces of a cube, Bottom and Front, are picked from a part the user already has and turned into tokens at the start of the row. The model writes the other four faces and their edges after them', b, y + 16 + 2 * 19), {
        'given': [o['face'] for o in given], 'written': [o['face'] for o in rest], 'open_edges': [o['open_edges'] for o in given]}


# ---------------------------------------------------------------- which shapes each kind of method can make
VERDICT = {'yes': ('yes', TEAL), 'no': ('no', '#b5533c'), 'awkward': ('awkward', GOLD)}
LIMIT_SHAPES = [('plate', 'Plate with a hole'), ('ball', 'Ball or dome'), ('pyramid', 'Pyramid'), ('loft', 'Free curved skin')]
SPLAT_FACES = {'PLANE', 'CYLINDER', 'SPHERE'}             # the face types BrepGaussian can fit


def shape_limits(examples):
    items = {item['id']: item for item in examples['move_examples']}
    width, height, pitch = 138, 104, 146
    scale = fit_scale([key for key, _ in LIMIT_SHAPES], width, height, 9)
    b, verdicts, volumes = '', {}, {}
    for k, (key, name) in enumerate(LIMIT_SHAPES):
        item = items[key]
        x = 12 + k * pitch
        image, _ = solid_tile(key, x, 12, width, height, scale)
        by_moves = 'yes' if item['group'] == 'can' else 'awkward' if set(item['face_types']) == {'PLANE'} else 'no'      # flat faces that lean: possible, with tilted cuts
        by_faces = 'yes' if set(item['face_types']) <= SPLAT_FACES else 'no'
        verdicts[key] = {'cadrille': by_moves, 'BrepGaussian': by_faces}
        volumes[key] = {'picture_mm3': round(solid_volume(key), 1), 'kernel_mm3': item['volume_mm3']}
        b += image + text(x + width / 2, 12 + height + 18, name, 14.5, INK, 'middle', True)
        b += text(x + width / 2, 12 + height + 36, face_words(item['face_types']), 12.5, MUTED, 'middle')
        for i, (who, verdict) in enumerate((('cadrille', by_moves), ('BrepGaussian', by_faces))):
            word, colour = VERDICT[verdict]
            ry = 12 + height + 50 + i * 28
            b += rect(x + 4, ry, width - 8, 23, 'none', colour, 1.4, 11) + text(x + width / 2, ry + 16, f'{who}: {word}', 12.5, colour, 'middle', True)
    y = 12 + height + 50 + 2 * 28 + 6
    b += text(300, y + 14, 'cadrille can only sketch a flat outline and pull it straight.', 13, MUTED, 'middle')
    b += text(300, y + 32, 'BrepGaussian can only fit planes, cylinders, and spheres.', 13, MUTED, 'middle')
    y += 18
    return save('shape-limits.svg', 'Four example shapes and whether two methods can make them. Plate with a hole: both can. Ball: only BrepGaussian. Pyramid: awkward for cadrille, fine for BrepGaussian. Free curved skin: neither', b, y + 30), {
        'verdicts': verdicts, 'volumes': volumes}


# ---------------------------------------------------------------- BrepGaussian: where the labels come from
def brepgaussian_labels(examples):
    width, height, pitch = 180, 128, 196
    scale = fit_scale(['boss'], width, height, 10)
    panels = [('One photo of the object', 'about 50 photos, from all sides', {}),
              ('Edge label', 'made by an edge detector', {'mode': 'edges'}),
              ('Face label', 'made by SAM (it finds regions)', {'mode': 'regions', 'paint': paint_boss, 'palette': FACE_COLOURS})]
    b = ''
    for k, (title, note, style) in enumerate(panels):
        x = 12 + k * pitch
        image, _ = solid_tile('boss', x, 36, width, height, scale, **style)
        b += text(x + width / 2, 24, title, 14.5, INK, 'middle', True) + image + text(x + width / 2, 36 + height + 18, note, 13, MUTED, 'middle')
        if k:
            b += arrow([(x - 14, 36 + height / 2), (x + 2, 36 + height / 2)], MUTED, 1.8, head=6)
    y = 36 + height + 34
    b += seg((16, y), (W - 16, y), LINE, 1)
    lines = [('The two labels are made by ready-made tools, one photo at a time.', INK, True),
             ('Nobody draws them, and they do not come from the true CAD model.', INK, False),
             ('On hard photos the paper fixed them by hand.', INK, False),
             ('The edge score is something else: one number on each disk, which training adjusts until the', MUTED, False),
             ('rendered scores look like the edge label in every photo.', MUTED, False)]
    for i, (line, colour, bold) in enumerate(lines):
        b += text(16, y + 22 + i * 19, line, 13, colour, bold=bold)
    y += 19
    return save('brepgaussian-labels.svg', 'Where the labels come from. One photo of a block with a round post, the edge label an edge detector makes from it, and the face label a segmentation model makes from it, with one colour per face', b, y + 22 + 4 * 19 - 4), {
        'object': 'boss', 'faces_coloured': 5}


# ---------------------------------------------------------------- how to read a STEP file
def step_file(examples):
    step = examples['plate_step']
    lines = {item['role']: item for item in step['hole_wall']}
    hue = {lines['surface']['number']: BLUE, lines['placement']['number']: GOLD, lines['point']['number']: TEAL, lines['axis']['number']: '#8a5fb0'}

    def tokens(line):
        """Split a STEP line into pieces, so that every #number can get its own color."""
        return [piece for piece in re.split(r'(#\d+)', line) if piece]

    def colored(x, y, line, size, char):
        out, cx = '', x
        for piece in tokens(line):
            number = int(piece[1:]) if piece.startswith('#') else None
            out += mono(cx, y, piece, size, hue.get(number, MUTED if number else INK), number in hue, char)
            cx += char * len(piece)
        return out

    radius = float(re.search(r',([0-9.]+)\);$', lines['surface']['line']).group(1))
    point = [float(v) for v in re.search(r'\(([^()]*)\)\);$', lines['point']['line']).group(1).split(',')]
    axis = [float(v) for v in re.search(r'\(([^()]*)\)\);$', lines['axis']['line']).group(1).split(',')]
    n_surface, n_place, n_point, n_axis = (lines[k]['number'] for k in ('surface', 'placement', 'point', 'axis'))
    k = int(np.argmax(np.abs(axis)))
    way = {(2, -1): 'straight down', (2, 1): 'straight up'}.get((k, int(np.sign(axis[k]))), f"along {'−' if axis[k] < 0 else '+'}{'xyz'[k]}")

    b = text(16, 30, '1. One line, piece by piece', 15.5, bold=True)
    line = lines['surface']['line']
    char, x0, y0 = 9.0, 96, 92
    b += colored(x0, y0, line, 15, char)
    at = lambda piece: x0 + char * line.index(piece)
    spots = [  # piece of the line, its label, above or below, where the label is anchored
        (f'#{n_surface}', "this line's own number", 'below', 'end'),
        ('CYLINDRICAL_SURFACE', 'what the line describes: a cylinder surface', 'above', 'end'),
        ("''", 'a name, left empty', 'below', 'end'),
        (f'#{n_place}', f'a pointer: "now read line #{n_place}"', 'above', 'start'),
        (f'{radius:g}.', f'a plain value: the radius is {radius:g}', 'below', 'start'),
    ]
    for piece, label, side, anchor in spots:
        left, right = at(piece), at(piece) + char * len(piece)
        number = int(piece[1:]) if piece.startswith('#') else None
        color = hue.get(number, MUTED)
        if side == 'below':
            b += poly([(left, y0 + 6), (left, y0 + 10), (right, y0 + 10), (right, y0 + 6)], color, 1.4) + seg(((left + right) / 2, y0 + 10), ((left + right) / 2, y0 + 22), color, 1.2)
            ty = y0 + 36
        else:
            b += poly([(left, y0 - 15), (left, y0 - 19), (right, y0 - 19), (right, y0 - 15)], color, 1.4) + seg(((left + right) / 2, y0 - 19), ((left + right) / 2, y0 - 29), color, 1.2)
            ty = y0 - 34
        tx = {'middle': (left + right) / 2, 'start': left - 4, 'end': right + 4 if piece.startswith('#') else right}[anchor]
        b += text(tx, ty, label, 12.5, color if number else INK, anchor)

    b += seg((16, 150), (W - 16, 150), LINE, 1) + text(16, 176, '2. Follow the pointers', 15.5, bold=True)
    char, top, pitch = 6.6, 204, 47
    rows = [
        (0, 'surface', f'a cylinder with radius {radius:g}. Its position is in line #{n_place}.'),
        (1, 'placement', f'a position: the point #{n_point} and the axis direction #{n_axis}'),
        (2, 'point', f'a point on the axis: x = {num(round(point[0], 3))}, y = {num(round(point[1], 3))}, z = {num(round(point[2], 3))}'),
        (2, 'axis', f'the direction of the axis: {way}'),
    ]
    starts = {}
    for i, (level, role, note) in enumerate(rows):
        x, y = 20 + 18 * level, top + i * pitch
        starts[role] = (x, y)
        b += colored(x, y, lines[role]['line'], 11, char) + text(x, y + 16, note, 11.5, MUTED)
    for parent, child in (('surface', 'placement'), ('placement', 'point'), ('placement', 'axis')):
        px, py = starts[parent]
        cx, cy = starts[child]
        b += arrow([(px + 8, py + 22), (px + 8, cy - 4), (cx - 5, cy - 4)], hue[lines[child]['number']], 1.5, head=5)

    # the solid, with the same colors
    width, height, scale = 186, 150, 1.5
    centre = np.array([0.0, 0.0, -14.0])
    px, py = 404, 186
    image, place = solid_tile('plate', px, py, width, height, scale, centre)
    b += image
    d = examples['plate']['dimensions']
    top_centre, rim = place([(0, 0, d['thickness'])])[0], place([(radius, 0, d['thickness'])])[0]
    below = place([point])[0]
    b += seg(tuple(place([(0, 0, d['thickness'] + 14)])[0]), tuple(below), hue[n_axis], 1.4, '5 4')
    b += seg(tuple(top_centre), tuple(rim), hue[n_surface], 2.6)
    b += seg((rim[0] + 3, rim[1] - 3), (rim[0] + 26, rim[1] - 24), hue[n_surface], 1, '2 3') + text(rim[0] + 30, rim[1] - 27, f'radius {radius:g}', 12.5, hue[n_surface], 'middle', True)
    tip = place([np.array(point) + 12 * np.array(axis)])[0]
    b += arrow([tuple(below), tuple(tip)], hue[n_axis], 2.4, head=6)
    b += dot(tuple(below), 4.5, hue[n_point])
    b += text(px + width / 2, py - 4, f'#{n_surface}: the wall of the hole', 12, hue[n_surface], 'middle', True)
    b += text(below[0] + 10, below[1] + 4, f'#{n_point}: a point', 12, hue[n_point], 'start', True) + text(below[0] + 10, below[1] + 18, 'on the axis', 12, hue[n_point], 'start', True)
    b += text(tip[0], tip[1] + 17, f'#{n_axis}: the axis direction', 12, hue[n_axis], 'middle', True)
    bottom = top + 4 * pitch + 6
    b += seg((16, bottom), (W - 16, bottom), LINE, 1)
    b += text(300, bottom + 20, 'A number after # is a name. At the start of a line it names that line.', 12.5, MUTED, 'middle')
    b += text(300, bottom + 37, 'Inside the brackets it means "read that line". Each number has the same color everywhere.', 12.5, MUTED, 'middle')
    return save('step-file.svg', f'How to read a STEP file. Top: one line split into its pieces. Bottom: four lines that point to each other, next to the plate whose hole they describe', b, bottom + 52), {
        'numbered_lines': step['entity_count'], 'surface_line': n_surface, 'placement_line': n_place, 'point_line': n_point, 'axis_line': n_axis,
        'hole_radius': radius, 'point': [round(v, 3) for v in point], 'axis_direction': way}


# ---------------------------------------------------------------- map and timeline
def paper_map(data):
    papers = data['papers']
    left, col_w, top = 166, 209, 62
    rows = [('generate', 'Generate', 'make a new part from text,', 'or from nothing'), ('edit', 'Edit', 'change a part', 'you already have'),
            ('reconstruct', 'Convert', 'rebuild a real object from', 'a photo, a scan, or a mesh')]
    b = ''
    for c, (form, label, color, fill) in enumerate((('recipe', 'Writes a recipe', GOLD, '#f6efdc'), ('brep', 'Writes a B-rep', TEAL, '#dfeae8'))):
        x = left + c * col_w
        b += rect(x + 4, 16, col_w - 8, 34, fill, color, 1.4) + text(x + col_w / 2, 38, label, 15, INK, 'middle', True)
    y = top
    cells = {}
    for task, label, line1, line2 in rows:
        counts = [sum(1 for p in papers if p['task'] == task and p['form'] == form) for form in ('recipe', 'brep')]
        height = 22 + 21 * max(max(counts), 3)
        b += seg((16, y), (W - 16, y), LINE, 1)
        b += text(16, y + 26, label, 15, INK, bold=True) + text(16, y + 45, line1, 11.5, MUTED) + text(16, y + 60, line2, 11.5, MUTED)
        for c, form in enumerate(('recipe', 'brep')):
            group = sorted((p for p in papers if p['task'] == task and p['form'] == form), key=lambda p: p['arxiv'])
            cells[f'{form}/{task}'] = [p['name'] for p in group]
            for k, p in enumerate(group):
                tx = left + c * col_w + 22
                b += dot((tx, y + 21 + k * 21), 3.5, GOLD if form == 'recipe' else TEAL)
                b += text(tx + 11, y + 26 + k * 21, p['name'], 14, INK) + text(left + c * col_w + col_w - 24, y + 26 + k * 21, when(p['arxiv']), 12, MUTED, 'end')
        y += height
    b += seg((16, y), (W - 16, y), LINE, 1) + seg((left, 56), (left, y), LINE, 1) + seg((left + col_w, 56), (left + col_w, y), LINE, 1)
    b += seg((left, y), (left, y + 98), LINE, 1)
    b += text(16, y + 26, 'Switching', 15, INK, bold=True) + text(16, y + 45, 'from one form', 11.5, MUTED) + text(16, y + 60, 'to the other', 11.5, MUTED)
    for r, (start, end, label, color, dash) in enumerate((('a recipe', 'a B-rep', 'CAD software runs it: always works', GOLD, None),
                                                           ('a B-rep', 'a recipe', 'the steps must be guessed (Part 3)', TEAL, '6 5'))):
        ry = y + 14 + r * 42
        b += rect(left + 12, ry, 74, 26, '#f6efdc' if start == 'a recipe' else '#dfeae8', GOLD if start == 'a recipe' else TEAL, 1.3, 5) + text(left + 49, ry + 17.5, start, 13, INK, 'middle', True)
        b += rect(W - 16 - 86, ry, 74, 26, '#f6efdc' if end == 'a recipe' else '#dfeae8', GOLD if end == 'a recipe' else TEAL, 1.3, 5) + text(W - 16 - 49, ry + 17.5, end, 13, INK, 'middle', True)
        b += arrow([(left + 94, ry + 19), (W - 16 - 94, ry + 19)], color, 1.9, dash, head=7) + text((left + 86 + W - 16 - 86) / 2, ry + 10, label, 12, INK, 'middle')
    y += 98
    b += seg((16, y), (W - 16, y), LINE, 1)
    return save('map.svg', 'A grid that sorts the thirteen papers by what they write, a recipe or a B-rep, and by task: generate, edit, or convert. A last strip shows that a recipe becomes a B-rep automatically, while going back must be guessed', b, y + 14), cells


def timeline(data):
    papers = data['papers']
    x0, x1 = 44, 572
    per_month = (x1 - x0) / 35
    xs = lambda stamp: x0 + month_index(stamp) * per_month
    task_color = {'generate': GOLD, 'edit': BLUE, 'reconstruct': TEAL}
    lanes = {'recipe': 136, 'brep': 300}
    b = ''
    for year in (2024, 2025, 2026):
        gx = x0 + (year - 2024) * 12 * per_month
        b += seg((gx, 40), (gx, 372), LINE, 1, '3 4') + text(gx + 4, 34, str(year), 14, MUTED, bold=True)
    for form, label in (('recipe', 'Writes a recipe'), ('brep', 'Writes a B-rep')):
        ly = lanes[form]
        b += seg((x0 - 14, ly), (x1 + 8, ly), '#b7b5ac', 2.4)
        b += text(x0 - 14, ly - 70, label, 14, INK, bold=True)
        for q in range(0, 36, 3):
            b += seg((x0 + q * per_month, ly - 4), (x0 + q * per_month, ly + 4), '#b7b5ac', 1.2)
        group = sorted((p for p in papers if p['form'] == form), key=lambda p: p['arxiv'])
        placed = []                                           # (x, level, half width) of the labels already set
        levels = [-26, 30, -46, 50, -66, 70]
        for p in group:
            px = xs(p['arxiv'])
            half = 3.6 * len(p['name']) + 4

            def free(level):
                for qx, q_level, q_half in placed:
                    if q_level == level and abs(px - qx) < half + q_half + 6:
                        return False                          # two labels on top of each other
                    if q_level * level > 0 and abs(q_level) < abs(level) and abs(px - qx) < q_half + 3:
                        return False                          # this stem would cross a nearer label
                    if q_level * level > 0 and abs(q_level) > abs(level) and abs(px - qx) < half + 3:
                        return False                          # a farther stem would cross this label
                return True
            level = next(candidate for candidate in levels if free(candidate))
            placed.append((px, level, half))
            color = task_color[p['task']]
            b += seg((px, ly), (px, ly + level + (12 if level < 0 else -13)), color, 1.2)
            if p['task'] == 'generate':
                b += dot((px, ly), 5.5, color)
            elif p['task'] == 'edit':
                b += f'<rect x="{px - 5:.1f}" y="{ly - 5:.1f}" width="10" height="10" fill="{color}"/>'
            else:
                b += poly([(px, ly - 6.5), (px + 6.5, ly + 5), (px - 6.5, ly + 5)], color, 0, close=True, fill=color)
            lx = min(max(px, half + 4), W - half - 4)
            b += text(lx, ly + level + (8 if level < 0 else 0), p['name'], 13, INK, 'middle', True)
            b += text(lx, ly + level + (21 if level < 0 else 13), when(p['arxiv']), 10.5, MUTED, 'middle') if False else ''
    ly = 402
    b += seg((16, ly - 22), (W - 16, ly - 22), LINE, 1)
    b += dot((34, ly - 4), 5.5, GOLD) + text(46, ly, 'generate', 12.5, MUTED)
    b += f'<rect x="{128}" y="{ly - 9}" width="10" height="10" fill="{BLUE}"/>' + text(146, ly, 'edit', 12.5, MUTED)
    b += poly([(202, ly - 10.5), (208.5, ly + 1), (195.5, ly + 1)], TEAL, 0, close=True, fill=TEAL) + text(216, ly, 'convert', 12.5, MUTED)
    b += text(W - 16, ly, 'position = first arXiv posting · small ticks = 3 months', 12, MUTED, 'end')
    dates = {p['name']: when(p['arxiv']) for p in papers}
    return save('timeline.svg', 'Timeline from 2024 to 2026 with two lanes: papers that write a recipe and papers that write a B-rep', b, 418), dates


# ---------------------------------------------------------------- BrepGen: web and tree
def node(x, y, label, fill, stroke, w=86, h=30, size=13):
    return rect(x - w / 2, y - h / 2, w, h, fill, stroke) + text(x, y + 4.5, label, size, INK, 'middle', True)


def brepgen_tree():
    b = text(150, 28, 'A real B-rep is a web', 16, bold=True, anchor='middle') + text(450, 28, 'BrepGen writes it as a tree', 16, bold=True, anchor='middle')
    b += seg((300, 44), (300, 250), LINE, 1)
    for x in (95, 205):
        b += seg((x, 96), (150, 176), '#8d8b83', 1.6)
    b += node(95, 82, 'Face A', '#dfeae8', TEAL) + node(205, 82, 'Face B', '#dfeae8', TEAL) + node(150, 190, 'Edge 2', '#f6efdc', GOLD)
    b += text(150, 228, 'one edge, two parent faces', 12.5, MUTED, 'middle')
    b += seg((450, 74), (385, 110), '#8d8b83', 1.6) + seg((450, 74), (515, 110), '#8d8b83', 1.6)
    b += seg((385, 138), (385, 176), '#8d8b83', 1.6) + seg((515, 138), (515, 176), '#8d8b83', 1.6)
    b += node(450, 60, 'Solid', '#f7f6f2', '#b7b5ac') + node(385, 124, 'Face A', '#dfeae8', TEAL) + node(515, 124, 'Face B', '#dfeae8', TEAL)
    b += node(385, 190, 'Edge 2 (copy)', '#f6efdc', GOLD, 104) + node(515, 190, 'Edge 2 (copy)', '#f6efdc', GOLD, 104)
    b += poly([(437, 190), (463, 190)], GOLD, 1.8, '4 3')
    b += text(450, 228, 'twins: no link between them in the tree', 12.5, MUTED, 'middle')
    b += text(450, 245, 'merged afterwards if nearly identical', 12.5, GOLD, 'middle')
    return save('brepgen-tree.svg', 'Left: two faces share one edge. Right: BrepGen stores that edge as two copies, one under each face, and merges them afterwards', b, 262)


# ---------------------------------------------------------------- cadrille: reward and advantage
def cadrille_advantage():
    names = ['Program A', 'Program B', 'Program C', 'Program D']
    iou = [0.9, 0.3, 0.6, None]                                # None = the program crashed
    reward = [10 * v if v is not None else -10.0 for v in iou]
    average = sum(reward) / len(reward)
    advantage = [r - average for r in reward]
    keep = sorted(range(4), key=lambda i: -abs(advantage[i]))[:2]
    b = text(300, 28, 'One input, four tries', 16, bold=True, anchor='middle')
    left, col = 168, 104
    labels = [('overlap (IoU)', 76), ('reward', 108), ('advantage', 140)]
    for label, y in labels:
        b += text(16, y + 5, label, 13.5, INK, bold=True)
    b += text(16, 124, '10 · IoU, −10 if it crashed', 11.5, MUTED) + text(16, 156, f'reward − average ({num(average)})', 11.5, MUTED)
    zero = 228
    b += seg((left - 30, zero), (W - 16, zero), '#b7b5ac', 1.2) + text(16, zero + 4, 'push on the model', 13.5, INK, bold=True)
    for i, name in enumerate(names):
        x = left + i * col + 22
        b += text(x, 52, name, 13.5, INK, 'middle', True)
        b += text(x, 81, 'crashed' if iou[i] is None else f'{iou[i]:.2f}', 14, MUTED if iou[i] is None else INK, 'middle')
        b += text(x, 113, num(reward[i]), 14, INK, 'middle')
        color = GOLD if advantage[i] > 0 else BLUE
        b += text(x, 145, ('+' if advantage[i] > 0 else '') + num(advantage[i]), 15, color, 'middle', True)
        height = advantage[i] * 4.2
        b += f'<rect x="{x - 20:.1f}" y="{min(zero, zero - height):.1f}" width="40" height="{abs(height):.1f}" fill="{color}" opacity="{0.95 if i in keep else 0.4}"/>'
        b += text(x, zero - height - 7 if height > 0 else zero - height + 16, 'more likely' if advantage[i] > 0 else 'less likely', 11.5, color, 'middle')
    b += text(300, 316, 'The two tries with the largest advantage, plus or minus, are used for the update (solid bars).', 12.5, MUTED, 'middle')
    return save('cadrille-advantage.svg', 'Four programs for one input with their overlap, reward, and advantage, and how hard each one pushes the model', b, 332), {
        'iou': iou, 'reward': reward, 'average': average, 'advantage': advantage, 'used_for_update': [names[i] for i in sorted(keep)]}


# ---------------------------------------------------------------- FutureCAD: sharp, fillet, chamfer
def fillet_chamfer():
    b, r = '', 26
    for k, (label, note) in enumerate((('Sharp edge', 'no extra move'), ('Fillet', 'the edge is rounded'), ('Chamfer', 'the edge is cut at a slant'))):
        cx = 100 + k * 200
        x0, y0, x1, y1 = cx - 62, 64, cx + 62, 158
        if k == 0:
            outline = [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
        elif k == 1:
            arc = [(x1 - r + r * math.sin(a), y0 + r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)]
            outline = [(x0, y1), (x0, y0)] + arc + [(x1, y1)]
        else:
            outline = [(x0, y1), (x0, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1)]
        b += poly(outline, 'none', 0, close=True, fill='#eaf0f4') + poly(outline, BLUE, 2.2)
        b += seg((x0 - 10, y1), (x1 + 10, y1), BLUE, 2.2)
        corner = outline[2:-1] if k else [(x1 - 14, y0), (x1, y0), (x1, y0 + 14)]
        b += poly(corner, GOLD, 4)
        b += text(cx, 34, label, 16, INK, 'middle', True) + text(cx, 184, note, 12.5, MUTED, 'middle')
        if k < 2:
            b += seg((cx + 100, 44), (cx + 100, 190), LINE, 1)
    b += text(300, 214, 'A block seen from the side. The gold part is the edge that the move changes.', 12.5, MUTED, 'middle')
    return save('fillet-chamfer.svg', 'A block seen from the side three times: with a sharp edge, with a rounded fillet, and with a slanted chamfer', b, 230)


# ---------------------------------------------------------------- CADENA: loft and sweep
def loft_sweep():
    b = text(150, 28, 'Loft', 16, bold=True, anchor='middle') + text(450, 28, 'Sweep', 16, bold=True, anchor='middle')
    b += seg((300, 44), (300, 270), LINE, 1)
    side, radius, height = 62.0, 20.0, 78.0
    angles = np.linspace(0, 2 * math.pi, 97)

    def square(a):
        c, s = math.cos(a), math.sin(a)
        k = (side / 2) / max(abs(c), abs(s))
        return np.array([k * c, k * s])

    scale, origin = 1.6, (150, 196)
    ring_at = lambda f: [(*((1 - f) * square(a) + f * radius * np.array([math.cos(a), math.sin(a)])), f * height) for a in angles]
    for f in np.linspace(0, 1, 7)[1:-1]:
        b += poly(view(ring_at(f), scale, origin)[0], '#b7c9d6', 1.0)
    for a in np.linspace(0, 2 * math.pi, 17)[:-1]:
        lo = (*square(a), 0.0)
        hi = (radius * math.cos(a), radius * math.sin(a), height)
        b += poly(view([lo, hi], scale, origin)[0], '#b7c9d6', 1.0)
    b += poly(view(ring_at(0), scale, origin)[0], GOLD, 2.6) + poly(view(ring_at(1), scale, origin)[0], TEAL, 2.6)
    b += text(150, 262, 'a skin stretched between two outlines', 12.5, MUTED, 'middle')
    b += text(46, 186, 'square', 12.5, GOLD, 'middle') + text(212, 72, 'circle', 12.5, TEAL, 'middle')

    bend, tube = 62.0, 13.0
    scale, origin = 1.6, (416, 204)
    path = lambda t: np.array([bend * (1 - math.cos(t)), 0.0, bend * math.sin(t)])          # rises, then bends toward +x
    tangent = lambda t: np.array([math.sin(t), 0.0, math.cos(t)])
    def ring(t):
        normal = np.cross(tangent(t), np.array([0.0, 1.0, 0.0]))
        return [path(t) + tube * (math.cos(a) * normal + math.sin(a) * np.array([0.0, 1.0, 0.0])) for a in angles]
    ts = np.linspace(0, math.pi / 2, 10)
    for t in ts[1:-1]:
        b += poly(view(ring(t), scale, origin)[0], '#b7c9d6', 1.0)
    for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
        line = []
        for t in np.linspace(0, math.pi / 2, 40):
            normal = np.cross(tangent(t), np.array([0.0, 1.0, 0.0]))
            line.append(path(t) + tube * (math.cos(a) * normal + math.sin(a) * np.array([0.0, 1.0, 0.0])))
        b += poly(view(line, scale, origin)[0], '#b7c9d6', 1.0)
    b += poly(view([path(t) for t in np.linspace(0, math.pi / 2, 40)], scale, origin)[0], TEAL, 2.2, '6 4')
    b += poly(view(ring(0), scale, origin)[0], GOLD, 2.6) + poly(view(ring(math.pi / 2), scale, origin)[0], GOLD, 1.6)
    b += text(450, 262, 'one outline dragged along a path', 12.5, MUTED, 'middle')
    b += text(356, 214, 'outline', 12.5, GOLD, 'middle') + text(430, 118, 'path', 12.5, TEAL, 'middle')
    return save('loft-sweep.svg', 'Left: a loft, a skin stretched from a square outline up to a circle. Right: a sweep, a circle dragged along a bent path to make a pipe', b, 280)


# ---------------------------------------------------------------- NURBGen: weights and local control
def nurbs_weights():
    p0, p1, p2 = np.array([1.0, 0.0]), np.array([1.0, 1.0]), np.array([0.0, 1.0])
    s, origin = 190.0, (120, 262)
    to = lambda q: (origin[0] + s * q[0], origin[1] - s * q[1])
    t = np.linspace(0, 1, 121)[:, None]
    b = text(300, 28, 'Three control points, three strengths for the middle one', 16, bold=True, anchor='middle')
    b += poly([to(p0), to(p1), to(p2)], '#b7b5ac', 1.3, '5 4')
    worst = None
    for w, color, width, label, at in ((0.3, MUTED, 2.0, 'weak (w = 0.3)', 0.5), (math.sqrt(0.5), GOLD, 3.2, 'w = 0.707: exact quarter circle', 0.5), (3.0, BLUE, 2.0, 'strong (w = 3)', 0.5)):
        curve = ((1 - t) ** 2 * p0 + 2 * t * (1 - t) * w * p1 + t ** 2 * p2) / ((1 - t) ** 2 + 2 * t * (1 - t) * w + t ** 2)
        b += poly([to(q) for q in curve], color, width)
        mid = curve[60]
        if abs(w - math.sqrt(0.5)) < 1e-9:
            worst = float(np.abs(np.linalg.norm(curve, axis=1) - 1).max())
        lx, ly = to(mid)
        b += seg((lx, ly), (368, {0.3: 205, 3.0: 96}.get(w, 150)), color, 1, '2 3') + text(374, {0.3: 209, 3.0: 100}.get(w, 154), label, 12.5, color)
    for q, name, dx, dy in ((p0, 'P₀', 12, 5), (p1, 'P₁, the middle point', 12, -8), (p2, 'P₂', -12, -9)):
        x, y = to(q)
        b += dot((x, y), 5, PAPER, INK) + text(x + dx, y + dy, name, 13, INK, 'end' if dx < 0 else 'start')
    b += text(300, 292, 'The curve starts at P₀ and ends at P₂. It never reaches P₁: it is only pulled toward it.', 12.5, MUTED, 'middle')
    return save('nurbs-weights.svg', 'A curve defined by three control points, drawn for a weak, a medium, and a strong middle point. The medium one is an exact quarter circle', b, 308), {
        'circle_weight': math.sqrt(0.5), 'max_distance_error_from_unit_circle': worst}


def bspline_basis(i, degree, knots, t):
    if degree == 0:
        return 1.0 if (knots[i] <= t < knots[i + 1] or (t == knots[-1] and knots[i] < t <= knots[i + 1])) else 0.0
    left = 0.0 if knots[i + degree] == knots[i] else (t - knots[i]) / (knots[i + degree] - knots[i]) * bspline_basis(i, degree - 1, knots, t)
    right = 0.0 if knots[i + degree + 1] == knots[i + 1] else (knots[i + degree + 1] - t) / (knots[i + degree + 1] - knots[i + 1]) * bspline_basis(i + 1, degree - 1, knots, t)
    return left + right


def nurbs_local():
    xs = np.linspace(28, 572, 12)
    control = np.column_stack([xs, [212, 150, 218, 152, 214, 156, 216, 150, 214, 154, 218, 160]]).astype(float)
    moved = control.copy()
    moved[5] += (0, -92)
    degree = 3
    spans = len(control) - degree
    knots = [0] * degree + list(range(spans + 1)) + [spans] * degree
    ts = np.linspace(0, spans, 40 * spans + 1)
    weights = np.array([[bspline_basis(i, degree, knots, t) for i in range(len(control))] for t in ts])
    before, after = weights @ control, weights @ moved
    changed = np.abs(after - before).sum(axis=1) > 1e-9
    b = text(300, 28, 'Move one control point: only a stretch of the curve changes', 16, bold=True, anchor='middle')
    b += poly(control, '#b7b5ac', 1.2, '5 4') + poly(moved[4:7], GOLD, 1.2, '5 4')
    b += poly(before, BLUE, 2.4)
    first, last = int(np.argmax(changed)), len(changed) - int(np.argmax(changed[::-1])) - 1
    b += poly(after[first:last + 1], GOLD, 3.0)
    for i, q in enumerate(control):
        b += dot(q, 4.5, PAPER, MUTED)
    b += arrow([control[5] + (0, -8), moved[5] + (0, 9)], GOLD, 1.6) + dot(moved[5], 5.5, GOLD)
    b += text(moved[5][0] + 12, moved[5][1] + 4, 'moved point', 12.5, GOLD)
    for end in (first, last):
        b += seg((before[end][0], before[end][1] - 12), (before[end][0], before[end][1] + 12), GOLD, 1.4)
    share = float(ts[last] - ts[first]) / spans
    b += text(300, 258, f'Blue: the curve before. Gold: the part that moved ({share:.0%} of the length here). The rest is exactly the same.', 12.5, MUTED, 'middle')
    return save('nurbs-local.svg', 'A smooth curve with twelve control points. One point is moved, and only the stretch of the curve near it changes', b, 276), {
        'degree': degree, 'control_points': len(control), 'changed_from_t': float(ts[first]), 'changed_to_t': float(ts[last]), 'unchanged_points': int((~changed).sum())}


# ---------------------------------------------------------------- HiDiGen: the "who touches whom" table
def hidigen_table(examples):
    b = ''
    summary = {}
    for key, title, x0, cell in (('cube', 'A cube: 6 faces', 92, 40), ('can', 'A can: 3 faces', 458, 40)):
        table = examples['touching'][key]
        faces, grid = table['faces'], table['shared_edges']
        n = len(faces)
        y0 = 74
        b += text(x0 + n * cell / 2 - (0 if key == 'cube' else 20), 28, title, 16, INK, 'middle', True)
        ones = 0
        for i in range(n):
            short = faces[i].replace(' lid', '')
            b += text(x0 - 8, y0 + i * cell + cell / 2 + 4.5, faces[i], 12.5, INK, 'end')
            b += text(x0 + i * cell + cell / 2, y0 - 8, short, 12, INK, 'middle')
            for j in range(n):
                value = grid[i][j]
                upper = j > i and value > 0
                ones += value if j > i else 0
                fill = '#f3ecd9' if upper else ('#f0efea' if i == j else PAPER)
                b += f'<rect x="{x0 + j * cell}" y="{y0 + i * cell}" width="{cell}" height="{cell}" fill="{fill}" stroke="{LINE}" stroke-width="1.2"/>'
                b += text(x0 + j * cell + cell / 2, y0 + i * cell + cell / 2 + 5, '–' if i == j else str(value), 15, GOLD if upper else (MUTED if value == 0 else INK), 'middle', upper)
        note_y = y0 + n * cell + 26
        b += text(x0 + n * cell / 2 - (0 if key == 'cube' else 20), note_y, f'{ones} ones above the diagonal', 12.5, GOLD, 'middle')
        b += text(x0 + n * cell / 2 - (0 if key == 'cube' else 20), note_y + 17, f'= {table["edges_total"]} edges', 12.5, GOLD, 'middle')
        summary[key] = {'ones_above_diagonal': ones, 'edges': table['edges_total']}
    b += seg((372, 44), (372, 362), LINE, 1)
    b += text(300, 392, 'Each number is how many edges the two faces share. Gold cells are counted once each.', 12.5, MUTED, 'middle')
    return save('hidigen-table.svg', 'Two tables of how many edges each pair of faces shares, for a cube and for a can', b, 408), summary


# ---------------------------------------------------------------- AutoBrep: tokens
def autobrep_tokens():
    slots, x = 1024, 0.3172
    slot = int(round((x + 1) / 2 * (slots - 1)))
    width = 2 / slots
    b = text(16, 30, 'Snapping one coordinate to a slot', 15, bold=True)
    x0, x1, y = 40, 560, 74
    b += seg((x0, y), (x1, y), '#b7b5ac', 2)
    for k in range(0, 33):
        b += seg((x0 + k * (x1 - x0) / 32, y - 4), (x0 + k * (x1 - x0) / 32, y + 4), '#b7b5ac', 1)
    px = x0 + (x + 1) / 2 * (x1 - x0)
    b += text(x0, y + 22, '−1', 12, MUTED, 'middle') + text(x1, y + 22, '1', 12, MUTED, 'middle') + text(x0, y - 12, 'slot 0', 12, MUTED, 'middle') + text(x1, y - 12, f'slot {slots - 1}', 12, MUTED, 'middle')
    b += dot((px, y), 5.5, GOLD) + text(px, y - 13, f'x = {x} → slot {slot}', 13, GOLD, 'middle', True)
    b += text(300, y + 44, f'{slots:,} slots between −1 and 1, so one slot is about {width:.3f} wide. Anything finer is rounded away.'.replace(',', ','), 12.5, MUTED, 'middle')

    def cells(y, groups, start=40):
        out, cx = '', start
        for labels, fill, stroke in groups:
            for label in labels:
                out += rect(cx, y, 38, 30, fill, stroke, 1.3, 4) + text(cx + 19, y + 20, label, 12.5, INK, 'middle')
                cx += 42
            cx += 10
        return out
    box, shape, tag = ('#eaf0f4', BLUE), ('#f6efdc', GOLD), ('#dfeae8', TEAL)
    b += text(16, 162, 'A face = 10 tokens', 15, bold=True)
    b += cells(174, [(['x₀', 'y₀', 'z₀', 'x₁', 'y₁', 'z₁'], *box), (['s₁', 's₂', 's₃', 's₄'], *shape)])
    b += text(40 + 3 * 42 - 2, 222, 'where it is: its box', 12, BLUE, 'middle') + text(40 + 6 * 42 + 10 + 2 * 42 - 2, 222, 'what it looks like', 12, GOLD, 'middle')
    b += text(16, 262, 'An edge = 8 tokens + a tag', 15, bold=True)
    b += cells(274, [(['x₀', 'y₀', 'z₀', 'x₁', 'y₁', 'z₁'], *box), (['s₁', 's₂'], *shape), (['T3'], *tag)])
    b += text(40 + 3 * 42 - 2, 322, 'its box', 12, BLUE, 'middle') + text(40 + 6 * 42 + 10 + 42 - 2, 322, 'its curve', 12, GOLD, 'middle')
    b += text(40 + 8 * 42 + 20 + 19, 322, 'joins face 3', 12, TEAL, 'middle')
    return save('autobrep-tokens.svg', 'How AutoBrep turns a coordinate into a slot number, a face into ten tokens, and an edge into eight tokens plus a tag', b, 340), {
        'slots': slots, 'example_x': x, 'example_slot': slot, 'slot_width': width, 'face_tokens': 10, 'edge_tokens': 8}


# ---------------------------------------------------------------- CADDreamer: the two maps
def png_data_uri(rgb):
    """Encode an (h, w, 3) uint8 array as a PNG data URI without any imaging library."""
    h, w, _ = rgb.shape
    raw = b''.join(b'\x00' + rgb[row].tobytes() for row in range(h))
    chunk = lambda kind, payload: struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', zlib.crc32(kind + payload) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    return 'data:image/png;base64,' + base64.b64encode(png).decode()


def render_can_on_plate(width=176, height=150):
    """Ray-cast a can standing on a plate. Returns per-pixel normal, surface type (0 none, 1 plane, 2 cylinder) and face id."""
    toward = TOWARD_VIEWER / np.linalg.norm(TOWARD_VIEWER)
    right = np.cross([0, 0, 1.0], toward)
    right /= np.linalg.norm(right)
    up = np.cross(toward, right)
    lo, hi = np.array([-50.0, -35.0, 0.0]), np.array([50.0, 35.0, 10.0])
    radius, top = 18.0, 55.0
    centre = np.array([0.0, 0.0, 24.0])
    px = (np.arange(width) - width / 2 + 0.5) * 0.74
    py = (height / 2 - np.arange(height) - 0.5) * 0.74
    gx, gy = np.meshgrid(px, py)
    origin = centre + gx[..., None] * right + gy[..., None] * up + 400 * toward
    d = -toward
    best = np.full((height, width), np.inf)
    normal = np.zeros((height, width, 3))
    kind = np.zeros((height, width), int)
    face = np.zeros((height, width), int)
    # the plate: slab test, remembering which side was hit
    with np.errstate(divide='ignore', invalid='ignore'):
        t1, t2 = (lo - origin) / d, (hi - origin) / d
    near, far = np.minimum(t1, t2), np.maximum(t1, t2)
    t_in, t_out = near.max(axis=2), far.min(axis=2)
    hit = (t_in < t_out) & (t_in > 0)
    axis = near.argmax(axis=2)
    for a in range(3):
        mask = hit & (axis == a)
        n = np.zeros(3)
        n[a] = -np.sign(d[a])
        normal[mask], kind[mask], face[mask], best[mask] = n, 1, 1 + a, t_in[mask]
    # the can wall
    a_ = d[0] ** 2 + d[1] ** 2
    b_ = 2 * (origin[..., 0] * d[0] + origin[..., 1] * d[1])
    c_ = origin[..., 0] ** 2 + origin[..., 1] ** 2 - radius ** 2
    disc = b_ ** 2 - 4 * a_ * c_
    t_wall = (-b_ - np.sqrt(np.maximum(disc, 0))) / (2 * a_)
    z = origin[..., 2] + t_wall * d[2]
    mask = (disc > 0) & (z > hi[2]) & (z < top) & (t_wall < best)
    point = origin + t_wall[..., None] * d
    wall_normal = np.dstack([point[..., 0], point[..., 1], np.zeros_like(z)]) / radius
    normal[mask], kind[mask], face[mask], best[mask] = wall_normal[mask], 2, 5, t_wall[mask]
    # the can lid
    t_lid = (top - origin[..., 2]) / d[2]
    lid = origin + t_lid[..., None] * d
    mask = (lid[..., 0] ** 2 + lid[..., 1] ** 2 < radius ** 2) & (t_lid < best)
    normal[mask], kind[mask], face[mask], best[mask] = (0, 0, 1.0), 1, 6, t_lid[mask]
    return normal, kind, face


def caddreamer_maps():
    normal, kind, face = render_can_on_plate()
    h, w = kind.shape
    background = np.array([254, 253, 251])
    light = np.array([0.35, -0.5, 0.8])
    light = light / np.linalg.norm(light)
    shade = np.clip(normal @ light, 0, 1)[..., None]
    photo = np.where(kind[..., None] > 0, 96 + 150 * shade * np.array([1.0, 0.98, 0.94]), background)
    normal_map = np.where(kind[..., None] > 0, (normal + 1) / 2 * 255, background)
    colors = np.array([background, [143, 127, 201], [98, 168, 122]])
    type_map = colors[kind].astype(float)
    border = np.zeros((h, w), bool)
    border[:, 1:] |= face[:, 1:] != face[:, :-1]
    border[1:, :] |= face[1:, :] != face[:-1, :]
    border &= kind > 0
    thick = border.copy()
    thick[:-1, :] |= border[1:, :]
    thick[:, :-1] |= border[:, 1:]
    type_map[thick & (kind > 0)] = (214, 138, 46)
    b = ''
    panels = (('What a camera sees', photo, 'shape + lighting'), ('Normal map', normal_map, 'color = which way the surface faces'), ('Surface-type map', type_map, 'color = what kind of surface'))
    for k, (title, image, note) in enumerate(panels):
        x = 14 + k * 194
        b += text(x + 88, 26, title, 15, INK, 'middle', True)
        b += f'<image x="{x}" y="38" width="{w}" height="{h}" href="{png_data_uri(np.clip(image, 0, 255).astype(np.uint8))}"/>'
        b += f'<rect x="{x}" y="38" width="{w}" height="{h}" fill="none" stroke="{LINE}" stroke-width="1"/>'
        b += text(x + 88, 206, note, 12, MUTED, 'middle')
    b += rect(206, 222, 14, 12, 'rgb(143,127,201)', 'none', 0, 2) + text(226, 232.5, 'plane', 12, MUTED) + rect(280, 222, 14, 12, 'rgb(98,168,122)', 'none', 0, 2) + text(300, 232.5, 'cylinder', 12, MUTED)
    b += rect(368, 222, 14, 12, 'rgb(214,138,46)', 'none', 0, 2) + text(388, 232.5, 'border between two regions', 12, MUTED)
    faces_seen = sorted(int(v) for v in np.unique(face) if v)
    return save('caddreamer-maps.svg', 'A can standing on a plate, shown as a shaded picture, as a normal map, and as a surface-type map with border lines', b, 248), {
        'pixels': [w, h], 'regions_visible': len(faces_seen), 'plane_pixels': int((kind == 1).sum()), 'cylinder_pixels': int((kind == 2).sum())}


# ---------------------------------------------------------------- CADDreamer: fit, cross, tidy up
def ransac_line(points, rng, rounds=200, close=1.2):
    best = None
    for _ in range(rounds):
        a, c = points[rng.choice(len(points), 2, replace=False)]
        direction = c - a
        length = np.linalg.norm(direction)
        if length < 1e-6:
            continue
        direction /= length
        offsets = points - a
        distance = np.abs(offsets[:, 0] * direction[1] - offsets[:, 1] * direction[0])
        votes = int((distance < close).sum())
        if best is None or votes > best[0]:
            best = (votes, a, direction, distance < close)
    votes, _, _, inliers = best
    chosen = points[inliers]                                   # refit on the voters with least squares
    centre = chosen.mean(axis=0)
    direction = np.linalg.svd(chosen - centre)[2][0]
    return centre, direction, votes, inliers


def edge_from_faces():
    rng = np.random.default_rng(7)
    true_a, true_b = math.radians(1.5), math.radians(88.0)       # the two walls of a corner, seen from the side, slightly off square
    def wall(angle, n, start, stop):
        d = np.array([math.cos(angle), math.sin(angle)])
        along = rng.uniform(start, stop, n)
        return along[:, None] * d + rng.normal(0, 0.55, (n, 2))
    groups = {'A': np.vstack([wall(true_a, 70, 6, 78), rng.uniform([10, 6], [70, 26], (7, 2))]),
              'B': np.vstack([wall(true_b, 60, 6, 60), rng.uniform([6, 10], [22, 55], (6, 2))])}
    s, origin = 3.0, (176, 252)
    to = lambda q: (origin[0] + s * q[0], origin[1] - s * q[1])
    b = text(300, 28, 'Fit one surface per group, then cross them', 16, bold=True, anchor='middle')
    fits = {}
    for name, color in (('A', BLUE), ('B', GOLD)):
        centre, direction, votes, inliers = ransac_line(groups[name], rng)
        fits[name] = (centre, direction, votes, len(groups[name]))
        for q, voter in zip(groups[name], inliers):
            b += dot(to(q), 2.4, color if voter else PAPER, 'none' if voter else '#a09e96')
    (ca, da, va, na), (cb, db, vb, nb) = fits['A'], fits['B']
    da = da if da[0] > 0 else -da
    db = db if db[1] > 0 else -db
    solve = np.linalg.solve(np.column_stack([da, -db]), cb - ca)
    crossing = ca + solve[0] * da
    b += poly([to(crossing - 36 * da), to(crossing + 112 * da)], BLUE, 1.2, '5 4') + poly([to(crossing - 14 * db), to(crossing + 70 * db)], GOLD, 1.2, '5 4')
    b += poly([to(crossing), to(crossing + 80 * da)], BLUE, 2.6) + poly([to(crossing), to(crossing + 62 * db)], GOLD, 2.6)
    cx, cy = to(crossing)
    b += dot((cx, cy), 6.5, INK) + seg((cx - 7, cy + 5), (cx - 40, cy + 24), INK, 1, '2 3')
    b += text(cx - 44, cy + 30, 'the edge', 13, INK, 'end', True) + text(cx - 44, cy + 46, 'where A and B cross', 12, MUTED, 'end')
    angle = math.degrees(math.acos(abs(float(da @ db))))
    b += text(to((40, 0))[0], to((40, 0))[1] + 24, f'surface A: {va} of {na} points vote', 12.5, BLUE, 'middle')
    b += text(to((0, 58))[0] + 16, to((0, 58))[1] - 4, f'surface B: {vb} of {nb} points vote', 12.5, GOLD)
    b += dot((to((34, 34))[0] - 9, to((34, 34))[1] - 4), 2.4, PAPER, '#a09e96') + text(to((34, 34))[0], to((34, 34))[1], 'hollow: sits off the surface, does not vote', 12, MUTED)
    b += text(300, 322, f'Seen from the side, so each surface is a line and the edge is a point. The raw fit meets at {angle:.1f}°.', 12.5, MUTED, 'middle')
    return save('edge-from-faces.svg', 'Noisy points on two walls of a corner. One line is fitted to each wall by voting, and the edge is the point where the two lines cross', b, 338), {
        'votes_a': [va, na], 'votes_b': [vb, nb], 'raw_angle_deg': round(angle, 2)}


def caddreamer_snap():
    tolerance = 5.0
    raw = [88.0, 91.5, 60.0]
    targets = [0.0, 90.0, 180.0]
    snapped = []
    for angle in raw:
        nearest = min(targets, key=lambda target: abs(angle - target))
        snapped.append(nearest if abs(angle - nearest) <= tolerance else angle)
    b = text(300, 28, 'Tidy up: believe what is nearly true, then make it exact', 16, bold=True, anchor='middle')
    for k, (before, after) in enumerate(zip(raw, snapped)):
        cx = 100 + k * 200
        ox, oy, length = cx - 44, 176, 96
        b += seg((ox, oy), (ox + length, oy), BLUE, 3)
        tip = lambda deg, scale=1.0: (ox + scale * length * math.cos(math.radians(deg)), oy - scale * length * math.sin(math.radians(deg)))
        changed = abs(before - after) > 1e-9
        if changed:
            b += seg((ox, oy), tip(before), '#a09e96', 1.6, '5 4')
        b += seg((ox, oy), tip(after), TEAL, 3)
        arc = [(ox + 26 * math.cos(math.radians(a)), oy - 26 * math.sin(math.radians(a))) for a in np.linspace(0, after, 24)]
        b += poly(arc, GOLD, 1.5)
        b += text(cx, 62, f'raw fit: {num(before)}°', 14, INK, 'middle', True)
        b += text(cx, 212, f'made exactly {num(after)}°' if changed else 'left alone', 13.5, TEAL if changed else MUTED, 'middle', True)
        b += text(cx, 230, 'within the tolerance of a right angle' if changed else 'too far from 0°, 90°, or 180°', 12, MUTED, 'middle')
        if k < 2:
            b += seg((cx + 100, 48), (cx + 100, 236), LINE, 1)
    b += text(300, 262, f'Two walls seen from above. In this drawing the tolerance is {num(tolerance)}°. Dashed gray: the wall before the tidy-up.', 12.5, MUTED, 'middle')
    return save('caddreamer-snap.svg', 'Three pairs of walls with raw fitted angles of 88, 91.5 and 60 degrees. The first two are made exactly 90 degrees, the third is left alone', b, 278), {
        'tolerance_deg': tolerance, 'raw_deg': raw, 'after_deg': snapped}


# ---------------------------------------------------------------- Part 3: linked and typed recipes
def linked_vs_typed(examples):
    intent = examples['design_intent']
    plate = intent['plate']
    s = 1.6
    b = text(262, 30, f"Today: hole 1 radius {plate['radius_before']:g}", 15, INK, 'middle', True) + text(476, 30, f"Change hole 1 to {plate['radius_after']:g}", 15, INK, 'middle', True)
    rows = (('linked', 'Recipe A, linked', GOLD), ('typed', 'Recipe B, typed', BLUE))
    for r, (key, label, color) in enumerate(rows):
        recipe = intent['recipes'][key]
        y = 56 + r * 150
        b += text(16, y + 20, label, 14.5, color, bold=True)
        for k, line in enumerate(recipe['lines']):
            b += text(16, y + 44 + k * 18, line.replace('radius = r', f"r = {plate['radius_before']:g}").replace('radius = hole 1 radius', "r = hole 1's r").replace('radius =', 'r ='), 12.5, INK)
        for c, moment in enumerate(('before', 'after')):
            cx, cy = 262 + c * 214, y + 52
            w, h = plate['length'] * s, plate['width'] * s
            b += f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#eaf0f4" stroke="{BLUE}" stroke-width="2"/>'
            radii = recipe[moment]['hole_radii']
            for sign, radius in zip((-1, 1), radii):
                hx = cx + sign * plate['hole_x'] * s
                unequal = moment == 'after' and len(set(radii)) > 1
                b += f'<circle cx="{hx:.1f}" cy="{cy:.1f}" r="{radius * s:.1f}" fill="{PAPER}" stroke="{GOLD if not unequal else "#b5533c"}" stroke-width="2.2"/>'
                b += text(hx, cy + h / 2 + 16, f'r = {radius:g}', 12.5, INK, 'middle')
            if moment == 'after':
                verdict = 'the holes still match' if len(set(radii)) == 1 else 'the holes no longer match'
                b += text(cx, cy - h / 2 - 8, verdict, 12.5, TEAL if len(set(radii)) == 1 else '#b5533c', 'middle', True)
        if r == 0:
            b += seg((16, y + 136), (W - 16, y + 136), LINE, 1)
    b += seg((369, 44), (369, 346), LINE, 1)
    same = intent['same_solid_before']
    b += text(300, 366, 'Left column: the kernel builds the same solid from both recipes. Nothing in it shows which one was used.' if same else 'The two recipes differ.', 12.5, MUTED, 'middle')
    return save('linked-vs-typed.svg', 'A plate with two holes built from a linked recipe and from a typed recipe. Today both give the same solid. After hole 1 is changed, only the linked recipe keeps the holes equal', b, 382), {
        'before': {k: intent['recipes'][k]['before']['hole_radii'] for k in ('linked', 'typed')}, 'after': {k: intent['recipes'][k]['after']['hole_radii'] for k in ('linked', 'typed')}, 'same_solid_before': same}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((Path(__file__).with_name('cad_papers.json')).read_text())
    examples = json.loads((OUT / 'examples.json').read_text())
    figures, parameters = [], {}

    def add(result):
        meta, extra = result if isinstance(result, tuple) else (result, {})
        figures.append(meta)
        parameters[meta['file']] = extra

    add(forms(examples))
    add(recipe_steps(examples))
    add(step_file(examples))
    add(moves_examples(examples))
    add(moves_named(examples))
    add(recipe_dense(examples))
    add(recipe_code(examples))
    add(pointer_rims(examples))
    add(recipe_shape(examples))
    add(brep_shape(examples))
    add(two_recipes(examples))
    add(autobrep_squeeze(examples))
    add(autobrep_stream(examples))
    add(autobrep_autocomplete(examples))
    add(shape_limits(examples))
    add(brepgaussian_labels(examples))
    add(paper_map(data))
    add(timeline(data))
    for paper in data['papers']:
        add(pipeline(paper))
    add(editing_map(data))
    for paper in data['editing_papers']:
        add(pipeline(paper))
    for fn in (brepgen_tree, cadrille_advantage, fillet_chamfer, loft_sweep, nurbs_weights, nurbs_local, autobrep_tokens, caddreamer_maps, edge_from_faces, caddreamer_snap):
        add(fn())
    add(hidigen_table(examples))
    add(linked_vs_typed(examples))
    import draw_cad_editing                              # worked pictures for Part 4 and for the reference page
    for fn in draw_cad_editing.FIGURES:
        add(fn())
    parameters['slider-demo.html'] = draw_cad_editing.slider_demo()
    triplet = [{'d_same': a, 'd_other': c, 'margin': 0.5, 'loss': round(max(0.0, a - c + 0.5), 6)} for a, c in ((0.2, 0.9), (0.2, 0.4))]
    manifest = {'generator': 'scripts/draw_cad_papers.py',
                'note': 'Teaching diagrams for the CAD papers page. Pipelines, map and timeline are drawn from scripts/cad_papers.json. Worked examples are computed in the script; kernel facts come from examples.json.',
                'figures': figures, 'parameters': parameters, 'triplet_example': triplet}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Wrote {len(figures)} figures to {OUT}')


if __name__ == '__main__':
    main()
