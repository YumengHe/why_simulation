#!/usr/bin/env python3
"""Figures for the shape-equations page (curves, surfaces, trimming, counting).

Analytic teaching diagrams: every curve and wireframe is sampled from the same
parametric formula printed on the page, using the canonical cabinet dimensions
from shared_cabinet.py. Needs only NumPy; no CAD kernel is run here. The one
figure that shows what a kernel stores (seen-and-stored.svg) reads the edges
and points that export_cad_equation_examples.py saved in examples.json. The kernel
facts quoted on the page come from export_cad_equation_examples.py.
"""
from pathlib import Path
from html import escape
import json, math
import numpy as np
from shared_cabinet import PART_BY_NAME

OUT = Path(__file__).resolve().parents[1] / 'book/assets/cad-equations'
INK = '#292b29'; MUTED = '#69675f'; GOLD = '#a87a20'; BLUE = '#4e83a7'; TEAL = '#528682'; LINE = '#dddcd4'; PAPER = '#fefdfb'; SOFT = '#f3efe4'
W = 600
MM = 1000.0
GRIP = PART_BY_NAME['drawer-handle-grip']
PANEL = PART_BY_NAME['drawer-front-center']
R = GRIP['radius'] * MM                                                     # 50 mm
L = float(np.linalg.norm(np.array(GRIP['end']) - GRIP['start'])) * MM       # 500 mm
PX, PY, PZ = [float(v) * MM for v in (np.array(PANEL['hi']) - PANEL['lo'])]  # 860 x 60 x 290 mm
KNOB_R = 20.0; FOOT_R, FOOT_H = 30.0, 60.0; RING_R, RING_TUBE = 40.0, 12.0   # teaching solids
AZ, EL = math.radians(32), math.radians(24)


def num(v):
    """Format a number for a label, with a real minus sign."""
    return f'{v:g}'.replace('-', '−')


def text(x, y, s, size=16, color=INK, anchor='start', bold=False, italic=False):
    style = ' font-style="italic"' if italic else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{600 if bold else 400}"{style}>{escape(s)}</text>'


def poly(points, color=BLUE, width=2.0, dash=None, close=False, fill='none', opacity=1.0):
    tag = 'polygon' if close else 'polyline'
    d = f' stroke-dasharray="{dash}"' if dash else ''
    o = f' opacity="{opacity}"' if opacity != 1.0 else ''
    return f'<{tag} points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in points) + f'" fill="{fill}" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"{d}{o}/>'


def seg(a, b, color=BLUE, width=2.0, dash=None, opacity=1.0):
    return poly([a, b], color, width, dash, opacity=opacity)


def dot(p, r=4.5, fill=GOLD, stroke='none'):
    sw = ' stroke-width="2"' if stroke != 'none' else ''
    return f'<circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="{r}" fill="{fill}" stroke="{stroke}"{sw}/>'


def save(name, title, body, height):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img">'
           f'<title>{escape(title)}</title><rect width="{W}" height="{height}" fill="{PAPER}"/>'
           f'<g font-family="Arial, Helvetica, sans-serif">{body}</g></svg>\n')
    (OUT / name).write_text(svg)
    return {'file': name, 'title': title, 'width': W, 'height': height}


def view(points, scale, origin):
    """Axonometric view from the front, right and above. x right, y away from the viewer, z up."""
    p = np.atleast_2d(np.asarray(points, float))
    xr = p[:, 0] * math.cos(AZ) + p[:, 1] * math.sin(AZ)
    back = -p[:, 0] * math.sin(AZ) + p[:, 1] * math.cos(AZ)
    sx = origin[0] + scale * xr
    sy = origin[1] - scale * (p[:, 2] * math.cos(EL) + back * math.sin(EL))
    depth = back * math.cos(EL) - p[:, 2] * math.sin(EL)
    return np.column_stack([sx, sy]), depth


TOWARD_VIEWER = np.array([math.sin(AZ) * math.cos(EL), -math.cos(AZ) * math.cos(EL), math.sin(EL)])


# ---------------------------------------------------------------- 1. test and walk
def test_and_walk():
    s = 1.9                               # px per mm
    b = ''
    cx, cy = 150, 172
    b += text(cx, 30, 'Walk: turn t, get a point', 17, bold=True, anchor='middle')
    b += seg((cx - 125, cy), (cx + 125, cy), LINE, 1.5) + seg((cx, cy - 125), (cx, cy + 125), LINE, 1.5)
    t = np.linspace(0, 2 * math.pi, 181)
    b += poly(np.column_stack([cx + s * R * np.cos(t), cy - s * R * np.sin(t)]), BLUE, 2.5)
    deg = 55.0; a = math.radians(deg); x, y = R * math.cos(a), R * math.sin(a)
    p = (cx + s * x, cy - s * y)
    arc = np.linspace(0, a, 30)
    b += poly(np.column_stack([cx + 24 * np.cos(arc), cy - 24 * np.sin(arc)]), GOLD, 1.5)
    b += seg((cx, cy), p, GOLD, 2.5) + seg(p, (p[0], cy), TEAL, 1.5, '5 4') + seg(p, (cx, p[1]), TEAL, 1.5, '5 4') + dot(p, 5.5)
    b += text(cx + 30, cy - 8, f't = {deg:.0f}°', 13, GOLD)
    b += text(cx, 318, f'x = {R:.0f}·cos {deg:.0f}° = {x:.1f} mm', 15, anchor='middle')
    b += text(cx, 340, f'y = {R:.0f}·sin {deg:.0f}° = {y:.1f} mm', 15, anchor='middle')

    cx = 450
    b += text(cx, 30, 'Test: give a point, check it', 17, bold=True, anchor='middle')
    b += seg((cx - 125, cy), (cx + 125, cy), LINE, 1.5) + seg((cx, cy - 125), (cx, cy + 125), LINE, 1.5)
    b += poly(np.column_stack([cx + s * R * np.cos(t), cy - s * R * np.sin(t)]), BLUE, 2.5)
    rows = []
    for (px, py), color, label_dx in (((-20.0, 10.0), TEAL, 10), ((30.0, 40.0), GOLD, 10), ((40.0, -50.0), MUTED, 10)):
        value = px * px + py * py
        verdict = 'inside' if value < R * R - 1e-9 else ('on the circle' if abs(value - R * R) < 1e-9 else 'outside')
        q = (cx + s * px, cy - s * py)
        b += dot(q, 5.5, color) + text(q[0] + label_dx, q[1] + (5 if py < 0 else -8), f'({num(px)}, {num(py)})', 13, color)
        sign = '<' if value < R * R - 1e-9 else ('=' if abs(value - R * R) < 1e-9 else '>')
        rows.append((f'({num(px)}, {num(py)}):  x² + y² = {value:.0f} {sign} {R * R:.0f}', verdict, color))
    for i, (line, verdict, color) in enumerate(rows):
        b += text(cx, 318 + 22 * i, f'{line} → {verdict}', 14, color, anchor='middle')
    b += seg((300, 50), (300, 290), LINE, 1)
    return save('test-and-walk.svg', 'The same circle written as a walk and as a test', b, 378), {'radius_mm': R, 'walk_example_deg': deg, 'walk_point_mm': [round(x, 3), round(y, 3)]}


# ---------------------------------------------------------------- 2. curve gallery
def curves():
    b = ''
    cells = [(150, 118), (450, 118), (150, 344), (450, 344)]
    # line piece
    cx, cy = cells[0]
    A, B = np.array([cx - 100, cy + 38]), np.array([cx + 100, cy - 38])
    b += text(cx, 30, 'Line piece', 17, bold=True, anchor='middle') + seg(A, B, BLUE, 2.5)
    for tt in (0, 0.25, 0.5, 0.75, 1):
        q = A + tt * (B - A)
        b += dot(q, 4.5, GOLD) + text(q[0], q[1] + 24, f't = {tt:g}', 13, MUTED, 'middle')
    b += text(A[0] - 4, A[1] - 12, 'A', 15, INK, 'middle', True) + text(B[0] + 4, B[1] - 12, 'B', 15, INK, 'middle', True)
    b += text(cx, 212, 'P = A + t·(B − A)', 15, anchor='middle')
    # circle
    cx, cy = cells[1]; rr = 52
    t = np.linspace(0, 2 * math.pi, 181)
    b += text(cx, 30, 'Circle', 17, bold=True, anchor='middle') + poly(np.column_stack([cx + rr * np.cos(t), cy - rr * np.sin(t)]), BLUE, 2.5)
    for d in (0, 90, 180, 270):
        a = math.radians(d); q = (cx + rr * math.cos(a), cy - rr * math.sin(a))
        b += dot(q, 4.5, GOLD) + text(cx + (rr + 24) * math.cos(a), cy - (rr + 16) * math.sin(a) + 5, f'{d}°', 13, MUTED, 'middle')
    b += seg((cx, cy), (cx + rr, cy), GOLD, 1.5) + text(cx + rr / 2, cy - 7, 'r', 14, GOLD, 'middle', italic=True)
    b += text(cx, 212, '(r·cos t, r·sin t)', 15, anchor='middle')
    # arc
    cx, cy = cells[2]; cy += 8
    t1, t2 = math.radians(20), math.radians(140)
    b += text(cx, 262, 'Arc', 17, bold=True, anchor='middle') + poly(np.column_stack([cx + rr * np.cos(t), cy - rr * np.sin(t)]), LINE, 2, '5 5')
    ta = np.linspace(t1, t2, 80)
    b += poly(np.column_stack([cx + rr * np.cos(ta), cy - rr * np.sin(ta)]), BLUE, 3)
    for a, lab in ((t1, 't₁ = 20°'), (t2, 't₂ = 140°')):
        q = (cx + rr * math.cos(a), cy - rr * math.sin(a))
        b += dot(q, 4.5, GOLD) + text(q[0] + (34 if a == t1 else -34), q[1] - 8, lab, 13, MUTED, 'middle')
    b += text(cx, 446, 'same formula, t from t₁ to t₂', 15, anchor='middle')
    # ellipse
    cx, cy = cells[3]; cy += 2; ea, eb = 96, 48
    b += text(cx, 262, 'Ellipse', 17, bold=True, anchor='middle') + poly(np.column_stack([cx + ea * np.cos(t), cy - eb * np.sin(t)]), BLUE, 2.5)
    b += seg((cx, cy), (cx + ea, cy), GOLD, 1.5) + seg((cx, cy), (cx, cy - eb), TEAL, 1.5)
    b += text(cx + ea / 2, cy + 18, 'a', 14, GOLD, 'middle', italic=True) + text(cx - 10, cy - eb / 2 + 5, 'b', 14, TEAL, 'middle', italic=True)
    b += text(cx, 446, '(a·cos t, b·sin t)', 15, anchor='middle')
    b += seg((300, 46), (300, 452), LINE, 1) + seg((30, 234), (570, 234), LINE, 1)
    return save('curves.svg', 'Four curves that each use one input t: a line piece, a circle, an arc, and an ellipse', b, 466)


# ---------------------------------------------------------------- 3. rectangle = four lines
def rectangle():
    s = 0.4; cx, cy = 300, 150
    hx, hz = PX / 2, PZ / 2
    c = {'A': (-hx, -hz), 'B': (hx, -hz), 'C': (hx, hz), 'D': (-hx, hz)}
    P = {k: (cx + s * x, cy - s * z) for k, (x, z) in c.items()}
    b = text(cx, 30, 'The drawer panel outline: four line pieces, four corners', 17, bold=True, anchor='middle')
    order = [('A', 'B', BLUE), ('B', 'C', TEAL), ('C', 'D', BLUE), ('D', 'A', TEAL)]
    for i, (a, bb, color) in enumerate(order, 1):
        b += seg(P[a], P[bb], color, 3)
        mx, my = (P[a][0] + P[bb][0]) / 2, (P[a][1] + P[bb][1]) / 2
        off = {1: (0, 22), 2: (40, 5), 3: (0, -12), 4: (-40, 5)}[i]
        b += text(mx + off[0], my + off[1], f'line {i}', 14, color, 'middle')
    for k, (x, z) in c.items():
        b += dot(P[k], 5.5, GOLD)
        lx = P[k][0] + (-8 if x < 0 else 8); ly = P[k][1] + (22 if z < 0 else -12)
        b += text(lx, ly, f'{k} ({num(x)}, {num(z)})', 14, INK, 'end' if x < 0 else 'start')
    b += text(cx, 262, f'line 1:  P = A + t·(B − A),  t from 0 to 1   →   ({num(-hx)} + {num(PX)}·t, {num(-hz)})', 14, MUTED, 'middle')
    return save('rectangle.svg', 'A rectangle stored as four line pieces that meet at four corners', b, 284), {'panel_width_mm': PX, 'panel_height_mm': PZ}


# ---------------------------------------------------------------- 4. surface gallery
def wire(fn, u_values, v_values, u_range, v_range, scale, origin, n=60):
    out = ''
    for u in u_values:                               # v varies: blue
        vv = np.linspace(*v_range, n)
        pts, _ = view([fn(u, v) for v in vv], scale, origin)
        out += poly(pts, BLUE, 1.3, opacity=0.85)
    for v in v_values:                               # u varies: gold
        uu = np.linspace(*u_range, n)
        pts, _ = view([fn(u, v) for u in uu], scale, origin)
        out += poly(pts, GOLD, 1.3, opacity=0.85)
    return out


def surfaces():
    b = ''
    tau = 2 * math.pi
    cells = {'plane': (105, 150), 'cylinder': (300, 168), 'sphere': (495, 138), 'cone': (200, 420), 'torus': (410, 400)}
    # plane: P0 + u U + v V
    U, V, P0 = np.array([1.0, 0.25, 0.0]), np.array([-0.15, 1.0, 0.35]), np.array([-40.0, -45.0, -8.0])
    plane = lambda u, v: P0 + u * U + v * V
    b += wire(plane, np.linspace(0, 80, 6), np.linspace(0, 80, 6), (0, 80), (0, 80), 1.25, cells['plane'], 2)
    o, _ = view([plane(0, 0), plane(34, 0), plane(0, 34)], 1.25, cells['plane'])
    b += seg(o[0], o[1], INK, 2.5) + seg(o[0], o[2], INK, 2.5) + dot(o[0], 5, INK)
    b += text(o[0][0] - 8, o[0][1] + 18, 'P₀', 14, INK, 'end') + text(o[1][0] + 4, o[1][1] + 16, 'U', 14, INK, bold=True) + text(o[2][0] - 14, o[2][1] - 2, 'V', 14, INK, bold=True)
    # cylinder, axis up here
    cyl = lambda u, v: (R * math.cos(u), R * math.sin(u), v)
    b += wire(cyl, np.linspace(0, tau, 13)[:-1], np.linspace(0, 110, 5), (0, tau), (0, 110), 1.0, cells['cylinder'])
    # sphere
    sph = lambda u, v: (KNOB_R * math.cos(v) * math.cos(u), KNOB_R * math.cos(v) * math.sin(u), KNOB_R * math.sin(v))
    b += wire(sph, np.linspace(0, tau, 13)[:-1], np.linspace(-math.pi / 2, math.pi / 2, 9)[1:-1], (0, tau), (-math.pi / 2, math.pi / 2), 3.0, cells['sphere'])
    # cone, tip at the origin
    k = FOOT_R / FOOT_H
    cone = lambda u, v: (k * v * math.cos(u), k * v * math.sin(u), v)
    b += wire(cone, np.linspace(0, tau, 13)[:-1], np.linspace(0, FOOT_H, 5)[1:], (0, tau), (0, FOOT_H), 1.9, cells['cone'])
    # torus
    tor = lambda u, v: ((RING_R + RING_TUBE * math.cos(v)) * math.cos(u), (RING_R + RING_TUBE * math.cos(v)) * math.sin(u), RING_TUBE * math.sin(v))
    b += wire(tor, np.linspace(0, tau, 25)[:-1], np.linspace(0, tau, 9)[:-1], (0, tau), (0, tau), 1.55, cells['torus'])
    for name, (x, y), cap in (('Plane', (105, 232), 'u, v step along U and V'), ('Cylinder', (300, 232), 'u around · v along the axis'),
                              ('Sphere', (495, 232), 'u around · v up or down'), ('Cone', (200, 480), 'like a cylinder, radius = k·v'),
                              ('Torus', (410, 480), 'u around the ring · v around the tube')):
        b += text(x, y, name, 17, bold=True, anchor='middle') + text(x, y + 21, cap, 13, MUTED, 'middle')
    b += seg((40, 518), (62, 518), GOLD, 2.5) + text(70, 523, 'u changes, v fixed', 13, MUTED)
    b += seg((330, 518), (352, 518), BLUE, 2.5) + text(360, 523, 'v changes, u fixed', 13, MUTED)
    return save('surfaces.svg', 'Five surfaces drawn from their two-input formulas: plane, cylinder, sphere, cone, and torus', b, 540), {
        'cylinder_radius_mm': R, 'sphere_radius_mm': KNOB_R, 'cone_base_radius_mm': FOOT_R, 'cone_height_mm': FOOT_H, 'cone_k': k,
        'torus_ring_radius_mm': RING_R, 'torus_tube_radius_mm': RING_TUBE}


# ---------------------------------------------------------------- box helpers
def box_corners(hx, hy, hz):
    return np.array([[sx * hx, sy * hy, sz * hz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])


def box_edges():
    idx = [(sx, sy, sz) for sx in (0, 1) for sy in (0, 1) for sz in (0, 1)]
    edges = []
    for i, a in enumerate(idx):
        for j, c in enumerate(idx):
            if i < j and sum(p != q for p, q in zip(a, c)) == 1:
                edges.append((i, j))
    return edges


def draw_box(hx, hy, hz, scale, origin, face_fill=True):
    C = box_corners(hx, hy, hz)
    P, depth = view(C, scale, origin)
    hidden = int(np.argmax(depth))
    out = ''
    if face_fill:
        for face, shade in (((2, 3, 7, 6), '#efe9da'), ((4, 5, 7, 6), '#e6efee'), ((1, 3, 7, 5), '#f6f2e8')):   # back? chosen below by visibility
            pass
        faces = {'top': (1, 3, 7, 5), 'bottom': (0, 2, 6, 4), 'right': (4, 5, 7, 6), 'left': (0, 1, 3, 2), 'front': (0, 1, 5, 4), 'back': (2, 3, 7, 6)}
        normals = {'top': (0, 0, 1), 'bottom': (0, 0, -1), 'right': (1, 0, 0), 'left': (-1, 0, 0), 'front': (0, -1, 0), 'back': (0, 1, 0)}
        tint = {'top': '#f1ead6', 'right': '#e3ecea', 'front': '#eaf0f4'}
        for name, ids in faces.items():
            if np.dot(normals[name], TOWARD_VIEWER) > 0:
                out += poly([P[i] for i in ids], 'none', 0, close=True, fill=tint.get(name, '#f3efe4'))
    for i, j in box_edges():
        if hidden in (i, j):
            out += seg(P[i], P[j], BLUE, 1.8, '6 5')
        else:
            out += seg(P[i], P[j], BLUE, 2.4)
    return out, P, hidden


# ---------------------------------------------------------------- 5. the panel as six planes
def panel_planes():
    hx, hy, hz = PX / 2, PY / 2, PZ / 2
    scale, origin = 0.40, (248, 232)
    body, P, hidden = draw_box(hx, hy, hz, scale, origin)
    b = text(300, 30, 'The drawer panel: six flat faces, each one a plane equation', 17, bold=True, anchor='middle') + body
    c = lambda p: view([p], scale, origin)[0][0]
    top, right, front = c((0, 0, hz)), c((hx, 0, 0)), c((0, -hy, 0))
    b += text(front[0], front[1] + 5, f'front:  y = {num(-hy)}', 14, INK, 'middle')
    b += seg(top, (top[0] - 14, top[1] - 44), MUTED, 1, '3 3') + text(top[0] - 14, top[1] - 50, f'top:  z = {num(hz)}', 14, INK, 'middle')
    b += seg(right, (right[0] + 40, right[1] + 34), MUTED, 1, '3 3') + text(right[0] + 44, right[1] + 40, f'right:  x = {num(hx)}', 14, INK)
    e1, e2 = c((hx, -hy, hz)), c((hx, hy, hz))
    b += seg(e1, e2, GOLD, 4.5)
    b += seg(((e1[0] + e2[0]) / 2, (e1[1] + e2[1]) / 2), (e2[0] + 26, e2[1] - 26), MUTED, 1, '3 3')
    b += text(e2[0] + 30, e2[1] - 30, f'edge:  z = {num(hz)} and x = {num(hx)}', 14, GOLD)
    b += dot(e1, 6.5, TEAL) + seg(e1, (e1[0] + 44, e1[1] + 2), MUTED, 1, '3 3')
    b += text(e1[0] + 48, e1[1] + 7, f'corner ({num(hx)}, {num(-hy)}, {num(hz)})', 14, TEAL)
    b += text(300, 356, f'Local coordinates in mm, centered on the panel: it reaches ±{num(hx)}, ±{num(hy)}, ±{num(hz)}.', 13, MUTED, 'middle')
    return save('panel-planes.svg', 'The drawer front panel as six planes, with one edge and one corner marked', b, 376), {'half_sizes_mm': [hx, hy, hz]}


# ---------------------------------------------------------------- 6. equation + where it stops
def trimming():
    b = ''
    # endless plane with one trimmed face
    cx, cy, s = 150, 128, 0.20
    hx, hy = PX / 2, PZ / 2          # show the top view proportions of a face lying in its plane
    sheet = lambda u, v: (cx + s * (u + 0.42 * v), cy - s * 0.62 * v)
    big = [sheet(-hx * 1.3, -hy * 1.75), sheet(hx * 1.3, -hy * 1.75), sheet(hx * 1.3, hy * 1.75), sheet(-hx * 1.3, hy * 1.75)]
    b += text(cx, 30, 'A plane has no end', 17, bold=True, anchor='middle')
    b += poly(big, LINE, 1.5, '4 6', close=True, fill='#f7f4ec')
    face = [sheet(-hx, -hy), sheet(hx, -hy), sheet(hx, hy), sheet(-hx, hy)]
    b += poly(face, GOLD, 3.5, close=True, fill='#efe3c4')
    for q in face:
        b += dot(q, 4.5, TEAL)
    b += text(cx, cy + 5, 'the face', 14, INK, 'middle')
    b += text(cx, 212, 'Face = the plane, cut off by 4 edges', 14, MUTED, 'middle')
    # endless cylinder with the grip cut out
    cx2, cy2, s2 = 450, 128, 0.32
    rr, half = R * s2, L * s2 / 2
    b += text(cx2, 30, 'A cylinder has no end either', 17, bold=True, anchor='middle')
    ext = 40
    for sign in (-1, 1):
        b += seg((cx2 - half - ext, cy2 + sign * rr), (cx2 + half + ext, cy2 + sign * rr), LINE, 1.5, '4 6')
    b += f'<rect x="{cx2 - half:.1f}" y="{cy2 - rr:.1f}" width="{2 * half:.1f}" height="{2 * rr:.1f}" fill="#e6efee" stroke="none"/>'
    b += seg((cx2 - half, cy2 - rr), (cx2 + half, cy2 - rr), BLUE, 2.4) + seg((cx2 - half, cy2 + rr), (cx2 + half, cy2 + rr), BLUE, 2.4)
    t = np.linspace(0, 2 * math.pi, 91)
    for x0 in (cx2 - half, cx2 + half):
        b += poly(np.column_stack([x0 + 0.32 * rr * np.cos(t), cy2 - rr * np.sin(t)]), GOLD, 3.2, fill='#efe3c4' if x0 > cx2 else 'none')
    b += text(cx2 - half, cy2 + rr + 24, 'v = 0', 14, GOLD, 'middle') + text(cx2 + half, cy2 + rr + 24, f'v = {num(L)}', 14, GOLD, 'middle')
    b += text(cx2, cy2 + 5, 'the grip side', 14, INK, 'middle')
    b += text(cx2, 212, 'Face = the cylinder, cut off by 2 circles', 14, MUTED, 'middle')
    b += seg((300, 50), (300, 218), LINE, 1)
    return save('trimming.svg', 'An endless plane and an endless cylinder, each trimmed by edges into one finite face', b, 232), {'grip_length_mm': L}


# ---------------------------------------------------------------- 7. counting pieces
def counting():
    b = ''
    hx, hy, hz = PX / 2, PY / 2, PZ / 2
    body, P, hidden = draw_box(hx, hy * 2.2, hz, 0.27, (150, 176))     # depth exaggerated 2.2x so the hidden edges can be seen
    b += text(150, 30, 'Drawer panel (a box)', 17, bold=True, anchor='middle') + body
    for i, q in enumerate(P):
        b += dot(q, 5, PAPER if i == hidden else TEAL, TEAL if i == hidden else 'none')
    b += text(150, 300, '6 faces · 12 edges · 8 corners', 15, INK, 'middle')
    b += text(150, 322, 'dashed: 3 hidden edges, 1 hidden corner', 13, MUTED, 'middle')

    # grip: axis along x; circle lies in the y-z plane
    scale, origin = 0.42, (345, 204)
    def ring(x0, t):
        return [(x0, R * math.cos(a), R * math.sin(a)) for a in t]
    t = np.linspace(0, 2 * math.pi, 241)
    side_visible = np.array([np.dot((0.0, math.cos(a), math.sin(a)), TOWARD_VIEWER) > 0 for a in t])
    b += text(450, 30, 'Handle grip (a cylinder)', 17, bold=True, anchor='middle')
    t0 = math.atan2(math.cos(AZ) * math.cos(EL), math.sin(EL))         # silhouette: side normal perpendicular to the view
    quad = [(0, R * math.cos(t0), R * math.sin(t0)), (L, R * math.cos(t0), R * math.sin(t0)), (L, -R * math.cos(t0), -R * math.sin(t0)), (0, -R * math.cos(t0), -R * math.sin(t0))]
    b += poly(view(quad, scale, origin)[0], 'none', 0, close=True, fill='#e6efee')
    b += poly(view(ring(L, t), scale, origin)[0], GOLD, 3.2, fill='#efe3c4')             # near end cap: fully visible
    far = view(ring(0, t), scale, origin)[0]
    start = 0
    for i in range(1, len(t) + 1):                                                         # far circle: solid where the side faces us
        if i == len(t) or side_visible[i] != side_visible[start]:
            b += poly(far[start:i + 1] if i < len(t) else far[start:], GOLD, 3.2 if side_visible[start] else 2.0, None if side_visible[start] else '6 5')
            start = i
    for sign in (1, -1):
        a, c = view([(0, sign * R * math.cos(t0), sign * R * math.sin(t0)), (L, sign * R * math.cos(t0), sign * R * math.sin(t0))], scale, origin)[0]
        b += seg(a, c, BLUE, 2.4)
    seam = view([(0, R, 0), (L, R, 0)], scale, origin)[0]                                  # where the kernel closes the surface
    b += seg(seam[0], seam[1], TEAL, 2, '3 4') + dot(seam[0], 4.5, PAPER, TEAL) + dot(seam[1], 4.5, PAPER, TEAL)
    b += text(450, 300, '3 faces · 2 circular edges · 0 corners', 15, INK, 'middle')
    b += text(450, 322, 'dotted: the seam line a CAD kernel adds', 13, TEAL, 'middle')
    b += seg((300, 50), (300, 330), LINE, 1)
    return save('counting.svg', 'Counting faces, edges, and corners on the drawer panel and the handle grip, including hidden ones', b, 342), {'box_depth_exaggeration': 2.2}


# ---------------------------------------------------------------- 8. what you see and what is stored
def seen_and_stored():
    """Four round solids, drawn twice: the edges a person counts, and the edges a kernel stores.

    The gray wireframes are sampled from the surface formulas. The gold and teal
    edges and the points are the kernel's own, read from examples.json.
    """
    examples = json.loads((OUT / 'examples.json').read_text())
    tau = 2 * math.pi
    k = FOOT_R / FOOT_H
    rows = [
        ('grip', 'Handle grip (cylinder)', lambda u, v: (v, R * math.cos(u), R * math.sin(u)), (0, tau), (0, L),
         np.linspace(0, tau, 13)[:-1], np.linspace(0, L, 6), []),
        ('knob', 'Ball', lambda u, v: (KNOB_R * math.cos(v) * math.cos(u), KNOB_R * math.cos(v) * math.sin(u), KNOB_R * math.sin(v)), (0, tau), (-math.pi / 2, math.pi / 2),
         np.linspace(0, tau, 13)[:-1], np.linspace(-math.pi / 2, math.pi / 2, 9)[1:-1], []),
        ('foot', 'Cone', lambda u, v: (k * v * math.cos(u), k * v * math.sin(u), v), (0, tau), (0, FOOT_H),
         np.linspace(0, tau, 13)[:-1], np.linspace(0, FOOT_H, 5)[1:], [(0.0, 0.0, 0.0)]),
        ('ring', 'Ring (torus)', lambda u, v: ((RING_R + RING_TUBE * math.cos(v)) * math.cos(u), (RING_R + RING_TUBE * math.cos(v)) * math.sin(u), RING_TUBE * math.sin(v)), (0, tau), (0, tau),
         np.linspace(0, tau, 25)[:-1], np.linspace(0, tau, 9)[:-1], []),
    ]
    top, row_h, box_w, box_h = 78, 178, 210, 104
    centers = (165, 445)
    b = text(centers[0], 30, 'What you see', 17, bold=True, anchor='middle') + text(centers[1], 30, 'What the kernel stores', 17, bold=True, anchor='middle')
    b += text(centers[0], 50, 'real edges and real corners', 13, MUTED, 'middle') + text(centers[1], 50, 'real edges + seams + seam end points', 13, MUTED, 'middle')
    counts = {}
    for i, (key, label, fn, u_range, v_range, u_values, v_values, real_corners) in enumerate(rows):
        y0 = top + i * row_h
        geometry, solid = examples['stored_geometry'][key], examples['solids'][key]
        cloud = np.array([fn(u, v) for u in np.linspace(*u_range, 25) for v in np.linspace(*v_range, 9)])
        flat, _ = view(cloud, 1.0, (0, 0))
        lo, hi = flat.min(axis=0), flat.max(axis=0)
        scale = min(box_w / (hi[0] - lo[0]), box_h / (hi[1] - lo[1]))
        b += seg((24, y0 - 14), (576, y0 - 14), LINE, 1) + text(24, y0 + 6, label, 15, INK, bold=True)
        for column, cx in enumerate(centers):
            origin = (cx - scale * (lo[0] + hi[0]) / 2, y0 + 76 - scale * (lo[1] + hi[1]) / 2)
            for u in u_values:
                b += poly(view([fn(u, v) for v in np.linspace(*v_range, 40)], scale, origin)[0], '#cfcdc4', 0.9)
            for v in v_values:
                b += poly(view([fn(u, v) for u in np.linspace(*u_range, 40)], scale, origin)[0], '#cfcdc4', 0.9)
            for edge in geometry['edges']:
                pts = view(edge['points'], scale, origin)[0]
                if edge['kind'] == 'boundary':
                    b += poly(pts, GOLD, 3.2)
                elif column == 1:
                    b += poly(pts, TEAL, 3.2, '7 5')
            if column == 0:
                for q in view(real_corners, scale, origin)[0] if real_corners else []:
                    b += dot(q, 5.5, GOLD)
            else:
                for q in view(geometry['points'], scale, origin)[0]:
                    b += dot(q, 5, PAPER, TEAL)
        seen_edges, seen_corners = solid['boundary_edges'], len(real_corners)
        plural = lambda n, word: f'{n} {word}' + ('' if n == 1 else 's')
        b += text(centers[0], y0 + 150, f"{plural(seen_edges, 'edge')} · {plural(seen_corners, 'corner')}", 14, INK, 'middle')
        b += text(centers[1], y0 + 150, f"{plural(solid['edges_stored'], 'edge')} ({solid['boundary_edges']} real + {plural(solid['seam_edges'], 'seam')}) · {plural(solid['vertices_stored'], 'point')}", 14, INK, 'middle')
        counts[key] = {'seen_edges': seen_edges, 'seen_corners': seen_corners, 'stored_edges': solid['edges_stored'], 'stored_points': solid['vertices_stored']}
    height = top + len(rows) * row_h + 26
    ly = height - 18
    b += seg((24, ly - 22), (576, ly - 22), LINE, 1)
    b += seg((40, ly - 5), (64, ly - 5), GOLD, 3.2) + text(72, ly, 'real edge', 13, MUTED)
    b += seg((160, ly - 5), (184, ly - 5), TEAL, 3.2, '7 5') + text(192, ly, 'seam', 13, MUTED)
    b += dot((258, ly - 5), 5.5, GOLD) + text(270, ly, 'real corner', 13, MUTED)
    b += dot((372, ly - 5), 5, PAPER, TEAL) + text(384, ly, 'stored point', 13, MUTED)
    b += seg((486, ly - 5), (510, ly - 5), '#cfcdc4', 1.2) + text(518, ly, 'surface', 13, MUTED)
    return save('seen-and-stored.svg', 'Four round solids drawn twice: the edges a person counts and the edges a CAD kernel stores', b, height), {'source': 'examples.json stored_geometry', 'counts': counts}


# ---------------------------------------------------------------- 9. free-form patch
def bernstein(t):
    s = 1 - t
    return np.array([s ** 3, 3 * t * s ** 2, 3 * t ** 2 * s, t ** 3])


def spline_patch():
    grid = np.array([[(-60 + 40 * i, -60 + 40 * j, 0.0) for j in range(4)] for i in range(4)])
    lift = np.array([[0, 6, 0, -8], [10, 46, 40, 0], [0, 38, 52, 14], [-10, 0, 10, 0]], float)
    grid[:, :, 2] = lift
    scale, origin = 2.05, (300, 232)
    surface = lambda u, v: np.einsum('i,j,ijk->k', bernstein(u), bernstein(v), grid)
    b = text(300, 30, 'A free-form face: 16 control points and one smooth surface', 17, bold=True, anchor='middle')
    for i in range(4):                                                    # control net
        b += poly(view(grid[i, :, :], scale, origin)[0], MUTED, 1.2, '5 4')
        b += poly(view(grid[:, i, :], scale, origin)[0], MUTED, 1.2, '5 4')
    n = np.linspace(0, 1, 41)
    for c in np.linspace(0, 1, 11):
        b += poly(view([surface(c, v) for v in n], scale, origin)[0], BLUE, 1.6, opacity=0.9)
        b += poly(view([surface(u, c) for u in n], scale, origin)[0], GOLD, 1.6, opacity=0.9)
    for q in view(grid.reshape(-1, 3), scale, origin)[0]:
        b += dot(q, 4.2, PAPER, MUTED)
    b += seg((52, 352), (74, 352), MUTED, 1.5, '5 4') + text(82, 357, 'control net (16 points)', 13, MUTED)
    b += seg((262, 352), (284, 352), GOLD, 2.5) + text(292, 357, 'u changes', 13, MUTED) + seg((390, 352), (412, 352), BLUE, 2.5) + text(420, 357, 'v changes', 13, MUTED)
    heights = [[float(z) for z in row] for row in lift]
    return save('spline-patch.svg', 'A bicubic surface patch pulled toward a four by four net of control points', b, 374), {'control_heights_mm': heights, 'grid_spacing_mm': 40}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    figures, parameters = [], {}
    for fn in (test_and_walk, curves, rectangle, surfaces, panel_planes, trimming, counting, seen_and_stored, spline_patch):
        result = fn()
        meta, extra = result if isinstance(result, tuple) else (result, {})
        figures.append(meta)
        parameters[meta['file']] = extra
    manifest = {'generator': 'scripts/draw_cad_equations.py',
                'note': 'Analytic teaching diagrams sampled from the formulas on the page. Grip and panel dimensions come from scripts/shared_cabinet.py; the knob, foot, and ring are teaching solids that the shared cabinet does not contain.',
                'grip': {'radius_mm': R, 'length_mm': L}, 'panel_mm': [PX, PY, PZ], 'figures': figures, 'parameters': parameters}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Wrote {len(figures)} figures to {OUT}')


if __name__ == '__main__':
    main()
