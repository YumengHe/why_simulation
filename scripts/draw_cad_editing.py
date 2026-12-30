#!/usr/bin/env python3
"""Worked pictures for Part 4 (papers about editing) and for the reference page of the CAD papers.

Imported by draw_cad_papers.py, which adds every function in FIGURES to its manifest. The parts shown here are small
stand-ins made up for these notes (a flange with eight holes, a plate with two holes, a block with a rib). They are
drawn from distance functions or from plain geometry, and every number in a label is computed below.
"""
import json
import math
from pathlib import Path
import numpy as np
from draw_cad_papers import (save, rect, arrow, wrap, text, poly, seg, dot, mono, halo, view, W, OUT, INK, MUTED, GOLD, BLUE, TEAL, LINE, PAPER, ROLE,
                             SOLIDS, solid_tile, fit_scale, sd_box, sd_post, draw_chain, pipeline, FACE_COLOURS, paint_plate)

RED, GREEN, SOFT, SKY = '#b5533c', '#5d8f5a', '#f1efe8', '#dfe8ef'


# ---------------------------------------------------------------- small drawing helpers
def circ(c, r, fill='none', stroke=INK, width=1.6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{max(r, 0):.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{d}/>'


def path(d, fill='none', stroke=INK, width=1.6, dash=None):
    dd = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"{dd}/>'


def lines(x, y, rows, size=13, color=INK, lead=None, anchor='start', bold=False):
    lead = lead or size + 4
    return ''.join(text(x, y + i * lead, row, size, color, anchor, bold) for i, row in enumerate(rows))


def para(x, y, s, limit, size=13, color=INK, anchor='start', bold=False):
    rows = wrap(s, limit)
    return lines(x, y, rows, size, color, None, anchor, bold), y + len(rows) * (size + 4)


def head(x, y, s, color=INK, size=14.5):
    return text(x, y, s, size, color, bold=True)


def mark(x, y, ok, size=16):
    return text(x, y, '✓' if ok else '✗', size, TEAL if ok else RED, 'middle', True)


def tile(key, x, y, w, h, margin=8, **style):
    image, place = solid_tile(key, x, y, w, h, fit_scale([key], w, h, margin), **style)
    return image, lambda q: tuple(float(v) for v in place(q)[0])


def slider(x, y, w, lo, hi, value, name, stop=None, digits=1):
    """A drawn slider: name and value above the track, the two ends of the range below, and an optional red stop."""
    at = lambda v: x + w * (v - lo) / (hi - lo)
    b = text(x, y - 11, name, 13, INK, bold=True) + text(x + w, y - 11, f'{value:.{digits}f}', 13, INK, 'end', True)
    b += f'<line x1="{x:.1f}" y1="{y}" x2="{x + w:.1f}" y2="{y}" stroke="{LINE}" stroke-width="6" stroke-linecap="round"/>'
    if stop is not None:
        b += f'<line x1="{at(stop):.1f}" y1="{y}" x2="{x + w:.1f}" y2="{y}" stroke="#e9c4b9" stroke-width="6" stroke-linecap="round"/>'
        b += seg((at(stop), y - 9), (at(stop), y + 9), RED, 2.2)
    b += f'<line x1="{x:.1f}" y1="{y}" x2="{at(value):.1f}" y2="{y}" stroke="{TEAL}" stroke-width="6" stroke-linecap="round"/>'
    b += circ((at(value), y), 7.5, PAPER, TEAL, 2.6)
    ends = min(digits, 1)
    return b + text(x, y + 22, f'{lo:.{ends}f}', 12.5, MUTED) + text(x + w, y + 22, f'{hi:.{ends}f}', 12.5, MUTED, 'end')


def dim(a, b, label, offset=12, color=GOLD, size=12.5, side=1):
    """A dimension line between two points, moved sideways by offset, with the value written at its middle."""
    (x1, y1), (x2, y2) = a, b
    length = math.hypot(x2 - x1, y2 - y1)
    nx, ny = -(y2 - y1) / length * offset * side, (x2 - x1) / length * offset * side
    p, q = (x1 + nx, y1 + ny), (x2 + nx, y2 + ny)
    out = seg(a, p, color, 0.9) + seg(b, q, color, 0.9) + arrow([q, p], color, 1.2, head=5) + arrow([p, q], color, 1.2, head=5)
    mx, my = (p[0] + q[0]) / 2 + nx / offset * 9, (p[1] + q[1]) / 2 + ny / offset * 9 + 4
    return out + halo(text(mx, my, label, size, color, 'middle', True))


# ---------------------------------------------------------------- stand-in solids, as distance functions
FLANGE = {'outer_radius': 30.0, 'bore_radius': 6.0, 'height': 10.0, 'holes': 8, 'circle_radius': 16.0, 'hole_radius': 5.0}


def sd_flange(p, hole=FLANGE['hole_radius'], cut=False):
    rho = np.hypot(p[..., 0], p[..., 1])
    d = np.maximum(sd_post(p, FLANGE['outer_radius'], 0, FLANGE['height']), FLANGE['bore_radius'] - rho)
    for k in range(FLANGE['holes']):
        a = 2 * math.pi * (k + 0.5) / FLANGE['holes']
        d = np.maximum(d, hole - np.hypot(p[..., 0] - FLANGE['circle_radius'] * math.cos(a), p[..., 1] - FLANGE['circle_radius'] * math.sin(a)))
    return np.maximum(d, -p[..., 1]) if cut else d


def sd_two_holes(p, radius=5.0, length=60.0):
    d = sd_box(p, (-length / 2, -20, 0), (length / 2, 20, 10))
    for cx in (-15.0, 15.0):
        d = np.maximum(d, radius - np.hypot(p[..., 0] - cx, p[..., 1]))
    return d


def sd_plate_hole(p, radius):
    return np.maximum(sd_box(p, (-30, -20, 0), (30, 20, 10)), radius - np.hypot(p[..., 0], p[..., 1]))


RIB = {'base': (100.0, 50.0, 20.0), 'x0': 20.0, 'length': 40.0, 'height': 30.0, 'depth': 10.0}


def sd_rib_part(p, base_height=RIB['base'][2], foot=RIB['base'][2], rib=True):
    d = sd_box(p, (0, -25, 0), (RIB['base'][0], 25, base_height))
    if rib:
        slope = ((p[..., 2] - foot) * RIB['length'] + (p[..., 0] - RIB['x0'] - RIB['length']) * RIB['height']) / math.hypot(RIB['length'], RIB['height'])
        wedge = np.maximum.reduce([foot - p[..., 2], RIB['x0'] - p[..., 0], slope, np.abs(p[..., 1] + 25 - RIB['depth'] / 2) - RIB['depth'] / 2])
        d = np.minimum(d, wedge)
    return d


def sd_helix(p, radius, pitch, wire, z0, turns):
    rho, theta = np.hypot(p[..., 0], p[..., 1]), np.arctan2(p[..., 1], p[..., 0])
    rise = p[..., 2] - z0 - pitch * theta / (2 * math.pi)
    turn = np.clip(np.round(rise / pitch), 0, turns - 1)
    lean = math.cos(math.atan(pitch / (2 * math.pi * radius)))
    return np.hypot(rho - radius, (rise - turn * pitch) * lean) - wire


BLOCK = lambda p: sd_box(p, (-25, -18, 0), (25, 18, 12))
POST = lambda p: sd_post(p, 11, 0, 30)
BOX_BLOCK, BOX_FLANGE, BOX_PLATE, BOX_RIB = ((-25, -18, 0), (25, 18, 30)), ((-30, -30, 0), (30, 30, 10)), ((-30, -20, 0), (30, 20, 10)), ((0, -25, 0), (100, 25, 50))
SOLIDS.update({
    'flange': (sd_flange, BOX_FLANGE, 0.8),
    'flange-cut': (lambda p: sd_flange(p, cut=True), BOX_FLANGE, 0.8),
    'two-holes-3': (lambda p: sd_two_holes(p, 3.0), BOX_PLATE, 0.9),
    'two-holes-5': (lambda p: sd_two_holes(p, 5.0), BOX_PLATE, 0.9),
    'two-holes-7': (lambda p: sd_two_holes(p, 7.0), BOX_PLATE, 0.9),
    'plate-hole5': (lambda p: sd_plate_hole(p, 5.0), BOX_PLATE, 0.9),
    'rib-part': (sd_rib_part, BOX_RIB, 0.8),
    'rib-base': (lambda p: sd_rib_part(p, rib=False), BOX_RIB, 0.9),
    'ex-join': (lambda p: np.minimum(BLOCK(p), POST(p)), BOX_BLOCK, 0.9),
    'ex-cut': (lambda p: np.maximum(BLOCK(p), -sd_post(p, 11, -2, 32)), BOX_BLOCK, 0.9),
    'ex-intersect': (lambda p: np.maximum(BLOCK(p), POST(p)), BOX_BLOCK, 0.9),
    'pocket': (lambda p: np.maximum(sd_box(p, (-25, -18, 0), (25, 18, 18)), -sd_box(p, (-13, -9, 8), (13, 9, 30))), ((-25, -18, 0), (25, 18, 18)), 0.9),
    'groove': (lambda p: np.maximum(sd_post(p, 16, 0, 44), -np.maximum(11 - np.hypot(p[..., 0], p[..., 1]), np.abs(p[..., 2] - 24) - 5)), ((-16, -16, 0), (16, 16, 44)), 0.8),
    'helix': (lambda p: sd_helix(p, 13, 11, 2.6, 4, 4), ((-16, -16, 0), (16, 16, 44)), 0.5),
    'thread': (lambda p: np.minimum(sd_post(p, 8, 0, 44), np.maximum(sd_helix(p, 8.4, 5, 1.5, 2, 6), p[..., 2] - 30)), ((-10, -10, 0), (10, 10, 44)), 0.5),
})


def paint_by(rule):
    """A paint function for shade_solid: face number 1 where rule(point, normal) holds, else 0."""
    return lambda point, normal: np.where(rule(point, normal), 1, 0)


TWO_TONE = [(214, 226, 236), (240, 214, 150)]
GREEN_TONE = [(214, 226, 236), (176, 214, 170)]


# ---------------------------------------------------------------- what a slider is, and where it must stop
def slider_facts():
    f = FLANGE
    today = f['hole_radius']
    limits = {'touch': f['circle_radius'] * math.sin(math.pi / f['holes']), 'bore': f['circle_radius'] - f['bore_radius'], 'rim': f['outer_radius'] - f['circle_radius']}
    return {'today': today, 'low': 0.6 * today, 'high': 1.4 * today, 'limits': limits, 'stop': min(limits.values())}


def flange_top(cx, cy, s, hole, stroke=BLUE):
    f = FLANGE
    b = circ((cx, cy), f['outer_radius'] * s, SKY, BLUE, 1.6) + circ((cx, cy), f['bore_radius'] * s, PAPER, BLUE, 1.6)
    for k in range(f['holes']):
        a = 2 * math.pi * (k + 0.5) / f['holes']
        b += circ((cx + f['circle_radius'] * s * math.cos(a), cy - f['circle_radius'] * s * math.sin(a)), hole * s, PAPER, stroke, 1.6)
    return b


def sliders():
    facts = slider_facts()
    f, s = FLANGE, 2.55
    b = head(16, 28, 'One slider: the radius of the eight holes')
    cases = [(facts['low'], 'the smallest value', BLUE), (facts['today'], 'today: the measured value', BLUE), (facts['stop'], 'the stop: the holes touch', RED)]
    for k, (value, words, stroke) in enumerate(cases):
        cx = 108 + 192 * k
        b += flange_top(cx, 122, s, value, stroke)
        b += slider(cx - 78, 240, 156, facts['low'], facts['high'], value, 'hole radius', facts['stop'], 2 if k == 2 else 1)
        b += text(cx, 284, words, 13, RED if k == 2 else MUTED, 'middle', k == 2)
    y = 318
    b += seg((16, y - 16), (W - 16, y - 16), LINE, 1)
    rows = [f"The slider opens at 60% to 140% of the measured value: {facts['low']:.1f} to {facts['high']:.1f}.",
            'The kernel then cuts the range where the part would break:']
    b += lines(16, y, rows, 13.5)
    y += 40
    listing = [(f"holes touch each other at  {f['circle_radius']:.0f} × sin(180° / {f['holes']}) = {facts['limits']['touch']:.2f}", True),
               (f"a hole reaches the bore at  {f['circle_radius']:.0f} − {f['bore_radius']:.0f} = {facts['limits']['bore']:.0f}", False),
               (f"a hole reaches the outer edge at  {f['outer_radius']:.0f} − {f['circle_radius']:.0f} = {facts['limits']['rim']:.0f}", False)]
    for words, smallest in listing:
        b += dot((26, y - 4.5), 3, RED if smallest else MUTED) + text(38, y, words, 13.5, INK, bold=smallest)
        if smallest:
            b += text(W - 16, y, 'the smallest limit wins', 13, RED, 'end', True)
        y += 21
    title = (f"A flange with eight holes, seen from above, at three positions of one slider: hole radius {facts['low']:.1f}, {facts['today']:.1f}, and {facts['stop']:.2f}. "
             f"The slider runs from {facts['low']:.1f} to {facts['high']:.1f}, and a red stop at {facts['stop']:.2f} marks where the holes would touch each other.")
    return save('sliders.svg', title, b, y + 2), facts


# ---------------------------------------------------------------- the three kinds of picture that are shown to the language model
WIDER_HOLE = 6.0                                                    # a second slider setting for the flange, below the stop
SOLIDS['flange-wider'] = (lambda p: sd_flange(p, hole=WIDER_HOLE), BOX_FLANGE, 0.8)


def static_in_out():
    """From Static Models to Editable CAD: a STEP file goes in, a definition comes out, and the definition gives a solid for every slider setting."""
    facts = slider_facts()
    today, low, high = facts['today'], facts['low'], facts['high']
    assert today < WIDER_HOLE < facts['stop'], 'the second setting must lie inside the range of the slider'
    b = ''
    for x, name in ((16, '1. In: a STEP file'), (196, '2. Out: a definition'), (404, '3. Run it: many solids')):
        b += text(x, 28, name, 14.5, INK, bold=True)
    b += tile('flange', 16, 52, 154, 120)[0] + lines(93, 204, ['One finished solid.', 'No sliders, no recipe.'], 13, MUTED, 17, 'middle')
    b += arrow([(172, 112), (192, 112)], MUTED)
    # the definition: a slider wired to a few boxes
    b += rect(196, 46, 192, 134, '#f7f5ef', LINE, 1, 6)
    b += slider(208, 104, 84, low, high, today, 'radius')
    for k, (label, role) in enumerate((('circle', 'check'), ('cut holes', 'check'), ('part', 'output'))):
        b += gh_box(312, 56 + 40 * k, 68, 28, label, None, role)
        if k:
            b += seg((346, 56 + 40 * k - 12), (346, 56 + 40 * k), MUTED, 1.6)
    b += wire((296, 104), (312, 70))
    b += lines(292, 204, ['The result of the paper:', 'boxes, wires, and sliders.'], 13, MUTED, 17, 'middle')
    b += arrow([(390, 112), (402, 112)], MUTED)
    # two settings of the slider, two solids
    for k, (key, value, words) in enumerate((('flange', today, ['the input', 'part again']), ('flange-wider', WIDER_HOLE, ['a variant:', 'wider holes']))):
        y = 36 + 78 * k
        b += tile(key, 405, y, 110, 80)[0] + text(518, y + 28, f'radius {value:.1f}', 13, TEAL, bold=True) + lines(518, y + 46, words, 13, MUTED, 16)
    b += lines(494, 204, ['Each solid can be', 'saved as a STEP file.'], 13, MUTED, 17, 'middle')
    b += seg((16, 234), (W - 16, 234), LINE, 1)
    b += lines(16, 258, ['A STEP file goes in. A definition comes out. STEP files come back only when the definition is run:',
                         'one for each setting of the sliders. At the measured setting, it is the input part again.'], 13, INK, 19)
    title = (f'What goes in and what comes out. In: a STEP file, one finished solid with no sliders and no recipe. Out: a Grasshopper definition, drawn as a slider named radius that is wired to the boxes circle, cut holes, and part. '
             f'Run it: with the radius at {today:.1f} the definition gives the input part again, and with the radius at {WIDER_HOLE:.1f} it gives a new variant with wider holes. Each of these solids can be saved as a STEP file.')
    return save('static-in-out.svg', title, b, 292), {'today': today, 'wider': WIDER_HOLE, 'stop': round(facts['stop'], 2)}


# A rocker drawn for these notes. The diameters and the distance between the two axes are the ones the paper lists for its rocker.
# Everything else (the body, the heights, and where each feature sits) is made up, so that the list can be seen on one part.
ROCKER = {'axis_distance': 180.0, 'hub': 60.0, 'fork_boss': 40.0, 'bore': 19.0, 'counterbore': 24.0, 'boss': 50.0, 'fork_hole': 15.0, 'small_hole': 6.5, 'pattern_circle': 60.2, 'pattern_count': 4,
          'made_up': {'plate': 24.0, 'gap': 8.0, 'end_radius': 42.0, 'fork_radius': 27.0, 'middle_radius': 36.0, 'bar_half_width': 20.0, 'slot_from': 148.0,
                      'boss_height': 8.0, 'hub_height': 10.0, 'fork_boss_height': 6.0, 'counterbore_depth': 4.0, 'blind_depth': 6.0, 'blind_offset': 18.0}}


def sd_rocker(p):
    r, m = ROCKER, ROCKER['made_up']
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    xa, xm, xb, t = 0.0, r['axis_distance'] / 2, r['axis_distance'], m['plate']
    ra, rm, rb = np.hypot(x - xa, y), np.hypot(x - xm, y), np.hypot(x - xb, y)
    post = lambda rho, radius, z0, z1: np.maximum(rho - radius, np.maximum(z0 - z, z - z1))
    bar = np.maximum(np.abs(y) - m['bar_half_width'], np.maximum(xa - x, x - xb))
    outline = np.minimum(np.minimum(ra - m['end_radius'], rb - m['fork_radius']), np.minimum(rm - m['middle_radius'], bar))
    d = np.maximum(outline, np.maximum(-z, z - t))
    slot = np.maximum(np.maximum((t - m['gap']) / 2 - z, z - (t + m['gap']) / 2), m['slot_from'] - x)          # the gap between the two arms of the fork
    d = np.maximum(d, -slot)
    for rho, radius, z0, z1 in ((ra, r['boss'] / 2, t, t + m['boss_height']), (ra, r['boss'] / 2, -m['boss_height'], 0), (rm, r['hub'] / 2, t, t + m['hub_height']),
                                (rb, r['fork_boss'] / 2, t, t + m['fork_boss_height']), (rb, r['fork_boss'] / 2, -m['fork_boss_height'], 0)):
        d = np.minimum(d, post(rho, radius, z0, z1))
    d = np.maximum(d, r['bore'] / 2 - ra)                                                                        # the through hole, and its wider ends
    d = np.maximum(d, -post(ra, r['counterbore'] / 2, t + m['boss_height'] - m['counterbore_depth'], t + m['boss_height'] + 5))
    d = np.maximum(d, -post(ra, r['counterbore'] / 2, -m['boss_height'] - 5, -m['boss_height'] + m['counterbore_depth']))
    d = np.maximum(d, r['fork_hole'] / 2 - rb)
    for k in range(r['pattern_count']):
        a = math.pi / 4 + 2 * math.pi * k / r['pattern_count']
        d = np.maximum(d, r['small_hole'] / 2 - np.hypot(x - xa - r['pattern_circle'] / 2 * math.cos(a), y - r['pattern_circle'] / 2 * math.sin(a)))
    for side in (-1, 1):
        d = np.maximum(d, -post(np.hypot(x - xm - side * m['blind_offset'], y), r['small_hole'] / 2, t + m['hub_height'] - m['blind_depth'], t + m['hub_height'] + 5))
    return d


SOLIDS['rocker'] = (sd_rocker, ((-ROCKER['made_up']['end_radius'], -ROCKER['made_up']['end_radius'], -ROCKER['made_up']['boss_height']),
                                (ROCKER['axis_distance'] + ROCKER['made_up']['fork_radius'], ROCKER['made_up']['end_radius'], ROCKER['made_up']['plate'] + ROCKER['made_up']['hub_height'])), 0.6)


def rocker_example():
    r, m = ROCKER, ROCKER['made_up']
    g = lambda v: f'{v:g}'
    xa, xm, xb, t = 0.0, r['axis_distance'] / 2, r['axis_distance'], m['plate']
    b = head(16, 28, "A rocker drawn for these notes, from the paper's list of round features")
    b += tile('rocker', 16, 34, 568, 220, 8)[0]
    # ---- from above
    s, x0, yc = 2.0, 135.0, 462.0
    at = lambda u, v: (x0 + u * s, yc - v * s)
    b += text(16, 280, 'From above', 13.5, INK, bold=True)
    shapes = [('c', xa, m['end_radius']), ('c', xm, m['middle_radius']), ('c', xb, m['fork_radius']), ('bar',)]
    for stroke in (True, False):                                    # outline first, then the fills again, so that only the outer line stays
        for shape in shapes:
            if shape[0] == 'c':
                b += circ(at(shape[1], 0), shape[2] * s, SKY, BLUE if stroke else 'none', 2.6 if stroke else 0)
            else:
                (xl, yt), (xr, yb) = at(xa, m['bar_half_width']), at(xb, -m['bar_half_width'])
                b += rect(xl, yt, xr - xl, yb - yt, SKY, BLUE if stroke else 'none', 2.6 if stroke else 0, 0)
    b += circ(at(xa, 0), r['boss'] / 2 * s, '#d3dfe9', BLUE, 1.6) + circ(at(xa, 0), r['counterbore'] / 2 * s, '#b9c9d6', BLUE, 1.2) + circ(at(xa, 0), r['bore'] / 2 * s, PAPER, BLUE, 1.6)
    b += circ(at(xa, 0), r['pattern_circle'] / 2 * s, 'none', GOLD, 1.2, '4 3')
    for k in range(r['pattern_count']):
        a = math.pi / 4 + 2 * math.pi * k / r['pattern_count']
        b += circ(at(xa + r['pattern_circle'] / 2 * math.cos(a), r['pattern_circle'] / 2 * math.sin(a)), r['small_hole'] / 2 * s, PAPER, GOLD, 1.8)
    b += circ(at(xm, 0), r['hub'] / 2 * s, '#d3dfe9', INK, 1.4)
    for side in (-1, 1):
        b += circ(at(xm + side * m['blind_offset'], 0), r['small_hole'] / 2 * s, '#8a97a3', INK, 1.2)
    b += circ(at(xb, 0), r['fork_boss'] / 2 * s, '#d3e6e2', TEAL, 1.6) + circ(at(xb, 0), r['fork_hole'] / 2 * s, PAPER, TEAL, 1.6)
    for u in (xa, xb):                                              # the two axes, seen from above as two points
        cx, cy = at(u, 0)
        b += seg((cx - 7, cy), (cx + 7, cy), RED, 1.2) + seg((cx, cy - 7), (cx, cy + 7), RED, 1.2)
    labels = [(16, 304, BLUE, [f'bosses Ø{g(r["boss"])}, on top and below', f'hole Ø{g(r["bore"])}, widened to Ø{g(r["counterbore"])}'], (196, 312), at(xa + 13, r['boss'] / 2 - 5)),
              (16, 344, GOLD, [f'{r["pattern_count"]} holes Ø{g(r["small_hole"])} on a', f'circle of Ø{g(r["pattern_circle"])}'], (64, 366), at(xa - r['pattern_circle'] / 2 * math.cos(math.pi / 4) + 1, r['pattern_circle'] / 2 * math.sin(math.pi / 4) + 3)),
              (236, 344, INK, [f'large boss Ø{g(r["hub"])}', f'two blind holes Ø{g(r["small_hole"])}'], (300, 366), at(xm - 6, r['hub'] / 2 - 1)),
              (424, 344, TEAL, [f'fork: two bosses Ø{g(r["fork_boss"])},', f'a hole Ø{g(r["fork_hole"])} through each'], (486, 366), at(xb - 4, r['fork_boss'] / 2 - 1))]
    for x, y, colour, rows, start, tip in labels:
        b += lines(x, y, rows, 13, colour, 17, 'start', True) + seg(start, tip, colour, 1.1)
    ya = yc + m['end_radius'] * s + 20
    b += seg((at(xa, 0)[0], at(xa, 0)[1] + 12), (at(xa, 0)[0], ya + 6), RED, 1, '3 3') + seg((at(xb, 0)[0], at(xb, 0)[1] + 12), (at(xb, 0)[0], ya + 6), RED, 1, '3 3')
    b += arrow([(at(xm, 0)[0] - 98, ya), (at(xa, 0)[0], ya)], RED, 1.4) + arrow([(at(xm, 0)[0] + 98, ya), (at(xb, 0)[0], ya)], RED, 1.4)
    b += text(at(xm, 0)[0], ya + 4.5, f'{g(r["axis_distance"])} between the two axes', 13.5, RED, 'middle', True)
    # ---- cut through the middle, seen from the side
    top = ya + 34
    b += text(16, top, 'Cut through the middle, seen from the side', 13.5, INK, bold=True)
    z0 = top + 22 + (t + m['hub_height']) * s
    sv = lambda u, w: (x0 + u * s, z0 - w * s)
    box = lambda u0, u1, w0, w1, fill, stroke=BLUE, width=1.4: rect(sv(u0, w1)[0], sv(u0, w1)[1], (u1 - u0) * s, (w1 - w0) * s, fill, stroke, width, 0)
    b += box(xa - m['end_radius'], xb + m['fork_radius'], 0, t, SKY)
    b += box(xa - r['boss'] / 2, xa + r['boss'] / 2, t, t + m['boss_height'], '#d3dfe9') + box(xa - r['boss'] / 2, xa + r['boss'] / 2, -m['boss_height'], 0, '#d3dfe9')
    b += box(xm - r['hub'] / 2, xm + r['hub'] / 2, t, t + m['hub_height'], '#d3dfe9', INK)
    b += box(xb - r['fork_boss'] / 2, xb + r['fork_boss'] / 2, t, t + m['fork_boss_height'], '#d3e6e2', TEAL) + box(xb - r['fork_boss'] / 2, xb + r['fork_boss'] / 2, -m['fork_boss_height'], 0, '#d3e6e2', TEAL)
    b += box(m['slot_from'], xb + m['fork_radius'] + 2, (t - m['gap']) / 2, (t + m['gap']) / 2, PAPER, 'none', 0)                              # the gap of the fork, open at the end
    b += poly([sv(xb + m['fork_radius'], (t + m['gap']) / 2), sv(m['slot_from'], (t + m['gap']) / 2), sv(m['slot_from'], (t - m['gap']) / 2), sv(xb + m['fork_radius'], (t - m['gap']) / 2)], BLUE, 1.4)
    b += box(xa - r['bore'] / 2, xa + r['bore'] / 2, -m['boss_height'], t + m['boss_height'], PAPER, BLUE)                                 # the stepped bore
    b += box(xa - r['counterbore'] / 2, xa + r['counterbore'] / 2, t + m['boss_height'] - m['counterbore_depth'], t + m['boss_height'], PAPER, BLUE)
    b += box(xa - r['counterbore'] / 2, xa + r['counterbore'] / 2, -m['boss_height'], -m['boss_height'] + m['counterbore_depth'], PAPER, BLUE)
    for side in (-1, 1):
        u = xm + side * m['blind_offset']
        b += box(u - r['small_hole'] / 2, u + r['small_hole'] / 2, t + m['hub_height'] - m['blind_depth'], t + m['hub_height'], PAPER, INK)
    for w0, w1 in ((-m['fork_boss_height'], (t - m['gap']) / 2), ((t + m['gap']) / 2, t + m['fork_boss_height'])):                       # one hole through each arm
        b += box(xb - r['fork_hole'] / 2, xb + r['fork_hole'] / 2, w0, w1, PAPER, TEAL)
    for u in (xa, xb):
        b += seg(sv(u, -m['boss_height'] - 6), sv(u, t + m['hub_height'] + 6), RED, 1.1, '9 3 2 3')
    low = z0 + m['boss_height'] * s + 26
    b += text(sv(xa, 0)[0], low, 'the stepped bore', 13, BLUE, 'middle', True) + text(sv(xm, 0)[0], low, 'the blind holes stop inside', 13, INK, 'middle', True)
    b += text(sv(xb, 0)[0] - 6, low, 'the gap of the fork', 13, TEAL, 'middle', True)
    b += seg((16, low + 16), (W - 16, low + 16), LINE, 1)
    b += lines(16, low + 40, ["The diameters and the distance of 180 between the two axes are the paper's.",
                              "The body, the heights, and the positions are made up, so the real rocker looks different."], 13, INK, 19)
    title = (f'A rocker drawn for these notes from the list of round features that the paper gives for its rocker. It is a flat lever. At one end sit two bosses of diameter {g(r["boss"])}, one on top and one below, '
             f'with a hole of diameter {g(r["bore"])} through them that is widened to diameter {g(r["counterbore"])} at both ends, and {r["pattern_count"]} holes of diameter {g(r["small_hole"])} on a circle of diameter {g(r["pattern_circle"])} around it. '
             f'In the middle sits a large boss of diameter {g(r["hub"])} with two blind holes of diameter {g(r["small_hole"])}. The other end is a fork with two arms, a boss of diameter {g(r["fork_boss"])} on each arm, '
             f'and a hole of diameter {g(r["fork_hole"])} through each. The two axes are {g(r["axis_distance"])} apart. The body, the heights, and the positions are made up, so the real rocker looks different.')
    return save('rocker-example.svg', title, b, low + 76), {k: v for k, v in r.items() if k != 'made_up'}


def equal_rule():
    """From Static Models to Editable CAD: why "equal today, so link them" cannot be a fixed rule."""
    today, dragged = 5.0, 7.0
    assert f'two-holes-{today:g}' in SOLIDS and f'two-holes-{dragged:g}' in SOLIDS
    b = head(16, 28, 'Why not one fixed rule: "equal today, so link them"?')
    b += text(16, 86, 'The solid today', 13.5, INK, bold=True) + tile(f'two-holes-{today:g}', 16, 94, 172, 100)[0]
    b += lines(16, 214, [f'Two holes, both radius {today:g}.', 'The rule links them.'], 13, MUTED, 18)
    cases = [('Case A: two bolt holes of one pattern', f'Drag the radius to {dragged:g}.', f'The rule gives {dragged:g} and {dragged:g}.', 'Right: both must match.', TEAL, False),
             ('Case B: a bolt hole and a cable hole', f'Drag the bolt hole to {dragged:g}.', f'The rule gives {dragged:g} and {dragged:g}.', f'Wrong: wanted {dragged:g} and {today:g}.', RED, True)]
    for k, (name, ask, gives, verdict, colour, mark) in enumerate(cases):
        y = 44 + 116 * k
        b += arrow([(190, 136 + 16 * k), (214, y + 62)], MUTED)
        b += text(220, y + 14, name, 13.5, INK, bold=True)
        image, place = tile(f'two-holes-{dragged:g}', 220, y + 22, 136, 78)
        b += image
        if mark:                                                    # the hole that should not have changed
            b += poly([place((15 + dragged * math.cos(t), dragged * math.sin(t), 10)) for t in np.linspace(0, 2 * math.pi, 49)], RED, 2.6)
        b += lines(368, y + 46, [ask, gives], 13, MUTED, 18) + text(368, y + 86, verdict, 13.5, colour, bold=True)
    b += seg((16, 270), (W - 16, 270), LINE, 1)
    b += lines(16, 294, ['Today both cases are the same solid, so a fixed rule must answer the same for both.', 'Whatever it answers, one case comes out wrong.', 'To tell them apart, something must guess what the holes are for.'], 13, INK, 19)
    title = (f'Why "equal today, so link them" cannot be a fixed rule. The solid today is a plate with two holes, both of radius {today:g}, and the rule links them. '
             f'Case A: the two holes are bolt holes of one pattern. The radius is dragged to {dragged:g}, the rule gives {dragged:g} and {dragged:g}, and that is right, because both must match. '
             f'Case B: one is a bolt hole and the other is a cable hole. The bolt hole is dragged to {dragged:g}, the rule again gives {dragged:g} and {dragged:g}, and that is wrong: {dragged:g} and {today:g} were wanted. '
             'Today both cases are the same solid, so a fixed rule must answer the same for both.')
    return save('equal-rule.svg', title, b, 350), {'today': today, 'dragged': dragged}


def three_pictures():
    b, w, h = '', 182, 150
    words = [('Shaded', ['what the part looks like']), ('Cut open', ['what is inside:', 'how deep each hole goes']), ('Flat outline', ['one side as plain lines'])]
    cut_paint = paint_by(lambda point, normal: normal[..., 1] < -0.9)
    for k, (name, sub) in enumerate(words):
        x = 16 + k * 193
        b += rect(x, 14, w, h, PAPER, LINE, 1, 6)
        if k == 0:
            b += tile('flange', x + 4, 18, w - 8, h - 8)[0]
        elif k == 1:
            b += tile('flange-cut', x + 4, 18, w - 8, h - 8, paint=cut_paint, palette=TWO_TONE)[0]
        else:
            b += flange_top(x + w / 2, 14 + h / 2, 2.2, FLANGE['hole_radius']).replace(f'fill="{SKY}"', f'fill="{PAPER}"')
        b += text(x + w / 2, h + 38, name, 14.5, INK, 'middle', True) + lines(x + w / 2, h + 57, sub, 13, MUTED, None, 'middle')
    return save('three-pictures.svg', 'The same flange drawn three ways: a shaded picture, a picture with the front half cut away so that the holes show their depth, and a flat outline seen from above.', b, h + 86)


# ---------------------------------------------------------------- From Static Models to Editable CAD, on one stand-in part
STATIC_LABELS = [('hole 1 radius', '5', 'OPENED', 'a bolt hole: a likely thing to change'),
                 ('hole 2 radius', '5', 'MIRROR(hole 1)', 'same bolts, so the same size'),
                 ('plate length', '60', 'OPENED', 'an overall size'),
                 ('plate width', '40', 'FIXED', 'fits its neighbor part'),
                 ('thickness', '10', 'FIXED', 'the thickness of the sheet')]
LABEL_COLOUR = {'OPENED': TEAL, 'FIXED': MUTED, 'MIRROR': GOLD}


def plate_top(cx, cy, s, radius=5.0, length=60.0, fill=SKY):
    b = rect(cx - length / 2 * s, cy - 20 * s, length * s, 40 * s, fill, BLUE, 1.6, 2)
    return b + circ((cx - 15 * s, cy), radius * s, PAPER, BLUE, 1.6) + circ((cx + 15 * s, cy), radius * s, PAPER, BLUE, 1.6)


def gh_box(x, y, w, h, label, sub=None, role='check'):
    fill, stroke, _ = ROLE[role]
    b = rect(x, y, w, h, fill, stroke, 1.4, 5)
    if sub:
        return b + text(x + w / 2, y + h / 2 - 2, label, 13, INK, 'middle', True) + text(x + w / 2, y + h / 2 + 14, sub, 12.5, MUTED, 'middle')
    return b + text(x + w / 2, y + h / 2 + 4.5, label, 13, INK, 'middle', True)


def wire(a, b_, color=MUTED):
    (x1, y1), (x2, y2) = a, b_
    mid = (x1 + x2) / 2
    return path(f'M{x1:.1f},{y1:.1f} C{mid:.1f},{y1:.1f} {mid:.1f},{y2:.1f} {x2:.1f},{y2:.1f}', 'none', color, 1.6)


def static_walkthrough():
    b, y = '', 14
    step = lambda s: head(16, y + 14, s)
    # 1. the dead solid
    b += step('What you have: a finished solid')
    b += tile('two-holes-5', 16, y + 22, 200, 112)[0]
    b += lines(236, y + 56, ['A STEP file: faces, edges, and corners.', 'No recipe. No number that you can change.', 'For wider holes you would model it again.'], 13.5, INK, 21)
    y += 146
    b += seg((16, y), (W - 16, y), LINE, 1)
    y += 12
    # 2. the kernel measures
    b += step('Stage 1. The CAD kernel measures it')
    cx, cy, s = 116, y + 84, 2.5
    b += plate_top(cx, cy, s)
    b += dim((cx - 75, cy + 50), (cx + 75, cy + 50), '60', 12) + dim((cx - 75, cy + 50), (cx - 75, cy - 50), '40', 12)
    b += halo(text(cx - 37.5, cy - 17, 'r 5', 12.5, GOLD, 'middle', True)) + halo(text(cx + 37.5, cy - 17, 'r 5', 12.5, GOLD, 'middle', True))
    table = [('plate', '60 × 40, thickness 10'), ('hole 1', 'radius 5, through, at x = −15'), ('hole 2', 'radius 5, through, at x = +15'), ('relation', 'the two holes have parallel axes'), ('relation', 'the two radii are equal')]
    for k, (name, value) in enumerate(table):
        b += text(250, y + 46 + 21 * k, name, 13, MUTED) + text(318, y + 46 + 21 * k, value, 13.5, INK)
    b += text(250, y + 46 + 21 * len(table) + 4, 'Exact numbers. Nothing here is a guess.', 13, TEAL, bold=True)
    y += 172
    b += seg((16, y), (W - 16, y), LINE, 1)
    y += 12
    # 3. the language model labels
    b += step('Stage 2a. The language model gives every dimension a label')
    y += 30
    for x, name in ((16, 'dimension'), (150, 'today'), (206, 'label'), (346, 'its reason, in words')):
        b += text(x, y + 10, name, 12.5, MUTED, bold=True)
    y += 18
    for name, value, label, reason in STATIC_LABELS:
        colour = LABEL_COLOUR[label.split('(')[0]]
        b += seg((16, y), (W - 16, y), LINE, 0.8)
        b += text(16, y + 17, name, 13.5, INK) + text(150, y + 17, value, 13.5, INK) + text(206, y + 17, label, 13, colour, bold=True) + text(346, y + 17, reason, 13, MUTED)
        y += 25
    b += seg((16, y), (W - 16, y), LINE, 0.8)
    b += lines(16, y + 20, ['The labels are a guess about what the designer meant. The solid cannot confirm them.',
                            'One check is possible: hole 2 really measures 5, like hole 1, so the MIRROR is kept.'], 13, INK, 19)
    y += 56
    b += seg((16, y), (W - 16, y), LINE, 1)
    y += 12
    # 4. the definition
    b += step('Stage 2b. Rules write the definition: sliders on the left, the part on the right')
    y += 30
    b += rect(16, y, 176, 56, PAPER, TEAL, 1.6, 6) + slider(28, y + 30, 152, 3.0, 7.0, 5.0, 'hole radius')
    b += rect(16, y + 70, 176, 56, PAPER, TEAL, 1.6, 6) + slider(28, y + 100, 152, 36.0, 84.0, 60.0, 'plate length', None, 0)
    b += gh_box(226, y - 2, 104, 30, 'circle', None) + gh_box(226, y + 34, 104, 30, 'circle', None)
    b += gh_box(226, y + 80, 104, 44, 'outline', 'length × 40')
    b += gh_box(362, y + 16, 92, 30, 'cylinders') + gh_box(362, y + 86, 92, 30, 'extrude 10')
    b += gh_box(484, y + 46, 100, 40, 'subtract', None, 'output')
    b += wire((192, y + 28), (226, y + 13), GOLD) + wire((192, y + 28), (226, y + 49), GOLD)
    b += wire((192, y + 98), (226, y + 102)) + wire((330, y + 13), (362, y + 31)) + wire((330, y + 49), (362, y + 31))
    b += wire((330, y + 102), (362, y + 101)) + wire((454, y + 31), (484, y + 66)) + wire((454, y + 101), (484, y + 66))
    b += lines(226, y + 150, ['One gold wire goes to both circles. That wire is the MIRROR:', 'hole 2 has no slider, it follows hole 1. The fixed numbers', '(40 and 10) are typed into their boxes.'], 13, INK, 18)
    y += 204
    b += seg((16, y), (W - 16, y), LINE, 1)
    y += 12
    # 5. rebuild and test
    b += step('Stage 3. Rebuild and test: run the definition at many slider values')
    y += 26
    for k, (key, value, words) in enumerate((('two-holes-3', '3.0', 'builds, one solid'), ('two-holes-5', '5.0', 'must match the original'), ('two-holes-7', '7.0', 'builds, one solid'))):
        x = 16 + 193 * k
        b += tile(key, x, y, 182, 100)[0]
        b += text(x + 91, y + 116, f'hole radius {value}', 13.5, INK, 'middle', True) + mark(x + 20, y + 136, True) + text(x + 32, y + 136, words, 13, MUTED)
    title = ('From Static Models to Editable CAD on a plate with two holes, in five steps. The solid has no recipe. The CAD kernel measures the plate and the two holes. '
             'The language model labels each dimension: hole 1 radius OPENED, hole 2 radius MIRROR of hole 1, plate length OPENED, width and thickness FIXED. '
             'Rules write a definition in which one slider for the hole radius is wired to both circles and one slider sets the plate length. '
             'The definition is then run at hole radius 3, 5, and 7, and each result must build.')
    return save('static-walkthrough.svg', title, b, y + 150), {'labels': [list(row) for row in STATIC_LABELS]}


# ---------------------------------------------------------------- PR-CAD: three turns on one part
PR_TURNS = [('Turn 1', 'make a part', '"A plate 60 by 40, 10 thick."', 'plate-solid', ['+ rectangle 60 × 40', '+ extrude 10']),
            ('Turn 2', 'loose request', '"Add a round hole through the middle."', 'plate', ['+ circle, radius 8', '+ cut through', 'the model chose 8']),
            ('Turn 3', 'exact request', '"Make the hole radius 3 mm smaller."', 'plate-hole5', ['circle radius 8 → 5', 'nothing else changes'])]


def pr_cad_turns():
    b, w = '', 182
    for k, (turn, kind, sentence, key, change) in enumerate(PR_TURNS):
        x = 16 + 193 * k
        b += text(x, 28, turn, 14.5, INK, bold=True) + text(x + w, 28, kind, 13, GOLD, 'end', True)
        said, y = para(x, 50, sentence, 26, 13.5)
        b += said + tile(key, x, 92, w, 108)[0]
        b += rect(x, 208, w, 20 + 18 * len(change), SOFT, LINE, 1, 5)
        for i, row in enumerate(change):
            b += text(x + 10, 228 + 18 * i, row, 13, MUTED if i == len(change) - 1 and len(change) == 3 or (k == 2 and i == 1) else INK, bold=False)
        if k:
            b += arrow([(x - 10, 146), (x - 1, 146)], MUTED)
    b += text(16, 306, 'The grey box is what changes in the recipe. The whole recipe is written again at every turn.', 13, MUTED)
    return save('pr-cad-turns.svg', 'Three turns with PR-CAD on one part. Turn 1 makes a plate 60 by 40 by 10. Turn 2 adds a round hole of radius 8 through the middle. Turn 3 makes the hole radius 3 smaller, so it becomes 5.', b, 320)


# ---------------------------------------------------------------- LLM4CAD-Editor: the part that its example script builds
EXAMPLES = json.loads((OUT / 'examples.json').read_text())                        # what the CAD kernel computed (export_cad_papers_examples.py)
SCRIPT = EXAMPLES['script_example']                                               # the kernel's state after each line of scripts/cad_script_example.py
S_R, S_H, S_F = float(SCRIPT['revolve']['radius']), float(SCRIPT['revolve']['height']), float(SCRIPT['fillet']['radius'])
ROUND_TONE = [(214, 226, 236), (240, 214, 150), (232, 160, 140)]
TOP_TONE, STRIP_TONE = [ROUND_TONE[0], ROUND_TONE[1], ROUND_TONE[0]], [ROUND_TONE[0], ROUND_TONE[0], ROUND_TONE[2]]      # gold top; red rounded strip


def sd_round_can(p, radius, height, fillet):
    """A can whose top rim is rounded with the given radius."""
    a, c = np.hypot(p[..., 0], p[..., 1]) - (radius - fillet), p[..., 2] - (height - fillet)
    top = np.where((a > 0) & (c > 0), np.hypot(a, c), np.maximum(a, c)) - fillet
    return np.maximum(top, -p[..., 2])


SOLIDS.update({'script-can': (lambda p: sd_post(p, S_R, 0, S_H), ((-S_R, -S_R, 0), (S_R, S_R, S_H)), 0.9),
               'script-can-round': (lambda p: sd_round_can(p, S_R, S_H, S_F), ((-S_R, -S_R, 0), (S_R, S_R, S_H)), 0.7)})


def paint_can(point, normal):
    """Face numbers for the script's part: 1 the flat top, 2 the rounded strip (if there is one), 0 everything else."""
    up = normal[..., 2]
    return np.where(up > 0.995, 1, np.where((up > 0.03) & (point[..., 2] > S_H - S_F - 0.3), 2, 0))


def split_code(code, limit=36):
    """A long line of the script on two lines, cut between two points of its list."""
    if len(code) <= limit:
        return [code]
    cut = code.find('), (', len(code) // 2 - 8) + 2
    return [code[:cut], ' ' * (code.index('(') + 2) + code[cut:].strip()]


def corner_profile(x, y, zoom, rounded):
    """The top corner of the part seen from the side: sharp, or rounded by the fillet."""
    at = lambda r, z: (x + (r - (S_R - 12)) * zoom, y + (S_H + 2 - z) * zoom)
    left, low = S_R - 12, S_H - 13
    arc = [at(S_R - S_F + S_F * math.sin(t), S_H - S_F + S_F * math.cos(t)) for t in np.linspace(0, math.pi / 2, 19)]
    skin = arc if rounded else [at(S_R, S_H)]
    b = poly([at(left, low), at(left, S_H)] + skin + [at(S_R, low)], 'none', 0, None, True, SKY)
    b += poly([at(left, S_H)] + skin + [at(S_R, low)], BLUE, 2.0)
    if rounded:
        b += poly([at(S_R - S_F, S_H), at(S_R, S_H), at(S_R, S_H - S_F)], MUTED, 1.4, '4 3') + poly(arc, RED, 3.4)
        middle = at(S_R - S_F + S_F * math.sin(math.pi / 4), S_H - S_F + S_F * math.cos(math.pi / 4))
        b += seg(at(S_R - S_F, S_H - S_F), middle, RED, 1.4) + dot(at(S_R - S_F, S_H - S_F), 2.4, RED)
    else:
        b += dot(at(S_R, S_H), 4.5, RED)
    return b, at


# ---------------------------------------------------------------- LLM4CAD-Editor: a general CAD script, one picture per line
def script_steps():
    plane, outline, spin, pick, fillet = (SCRIPT[k] for k in ('plane', 'outline', 'revolve', 'pick', 'fillet'))
    world = lambda u, v: np.array(plane['origin']) + u * np.array(plane['x_dir']) + v * np.array(plane['y_dir'])
    says = [f'A drawing needs a flat sheet to lie on. "{plane["name"]}" is the upright sheet that holds the X axis and the Z axis. Nothing is drawn yet.',
            f'polyline joins the {len(outline["points"])} points with {outline["lines_drawn"]} lines (blue). close() adds the last line, back to the start (gold dashes). '
            f'The outline is a rectangle, {S_R:g} wide and {S_H:g} high.',
            f'Spin the outline one full turn ({spin["angle"]}) around an axis. The two points give the axis: the left side of the outline. Result: a cylinder with {spin["faces"]} faces.',
            f'Nothing is built here. faces("{pick["selector"]}") picks the face that lies highest: the flat top (gold). edges() takes its border: {pick["edges_picked"]} circle (red). The next move works on it.',
            f'A fillet rounds off a sharp edge. The corner between the top and the side wall becomes a curved strip of radius {S_F:g} (red). The part now has {fillet["faces"]} faces.']
    row, px, pw, ph = 166, 312, 124, 156
    b = ''
    for k, line in enumerate(SCRIPT['lines']):
        top = 10 + k * row
        if k:
            b += seg((16, top - 6), (W - 16, top - 6), LINE, 1)
        y = top + 20
        for part in wrap(line['note'], 34):
            b += text(16, y, part, 14.5, INK, bold=True)
            y += 19
        y += 3
        for part in split_code(line['code']):
            b += mono(16, y, part, 13, BLUE, True, 7.7)
            y += 18
        y += 4
        b += para(16, y, says[k], 42, 13, INK)[0]
        # the picture: the same view in every row
        key = 'script-can-round' if k == 4 else 'script-can'
        style = {0: None, 1: None, 2: {}, 3: {'paint': paint_can, 'palette': TOP_TONE}, 4: {'paint': paint_can, 'palette': STRIP_TONE}}[k]
        scale = fit_scale([key], pw, ph, 17)
        place = lambda q, top=top, scale=scale: tuple(float(v) for v in view(np.asarray(q, float) - np.array([0, 0, S_H / 2]), scale, (px + pw / 2, top + ph / 2))[0][0])
        sheet = [place(world(u, v)) for u, v in ((-10, -5), (S_R + 10, -5), (S_R + 10, S_H + 5), (-10, S_H + 5))]
        corners = [place(q) for q in outline['world']]
        if k < 2:
            b += poly(sheet, GOLD, 1.3, None, True, '#f8f0dc')
            o, x_end, z_end = place(world(0, 0)), place(world(S_R + 6, 0)), place(world(0, S_H + 2))
            if k == 0:
                b += arrow([o, x_end], MUTED, 1.6) + arrow([o, z_end], MUTED, 1.6) + dot(o, 3.2, INK)
                b += text(x_end[0] - 8, x_end[1] - 9, 'X', 13.5, MUTED, 'middle', True) + text(z_end[0] + 11, z_end[1] + 12, 'Z', 13.5, MUTED, 'middle', True)
                b += text(sheet[2][0] + 14, sheet[2][1] + 34, f'the {plane["name"]} plane:', 13.5, GOLD, bold=True) + lines(sheet[2][0] + 14, sheet[2][1] + 53, ['an upright sheet,', 'still empty'], 13, MUTED, 17)
            else:
                b += poly(corners, BLUE, 2.6) + seg(corners[-1], corners[0], GOLD, 2.6, '5 4')
                for (u, v), q in zip(outline['points'], corners):
                    right = u > 0
                    b += dot(q, 3.6, INK) + text(sheet[1][0] + 8 if right else sheet[0][0] - 8, q[1] + 4.5, f'({u:g}, {v:g})', 13, INK, 'start' if right else 'end')
        else:
            b += solid_tile(key, px, top, pw, ph, scale, **style)[0]
        if k == 2:
            b += poly(corners, GOLD, 1.6, '5 4', True)
            b += seg(place((0, 0, -7)), place((0, 0, 0)), MUTED, 1.4, '9 3 2 3') + seg(place((0, 0, S_H)), place((0, 0, S_H + 17)), MUTED, 1.4, '9 3 2 3')
            ring = [place((9 * math.cos(t), 9 * math.sin(t), S_H + 9)) for t in np.linspace(math.radians(-60), math.radians(250), 40)]
            b += poly(ring, MUTED, 1.6) + arrow(ring[-2:], MUTED, 1.6)
            tip = place((S_R, 0, S_H * 0.55))
            b += seg((tip[0] + 2, tip[1]), (px + pw + 10, tip[1]), GOLD, 1.2) + lines(px + pw + 14, tip[1] - 4, ['the outline,', 'now inside'], 13, GOLD, 17)
            axis = place((0, 0, S_H + 15))
            b += text(px + pw + 14, axis[1] + 6, 'the axis', 13, MUTED) + seg((axis[0] + 4, axis[1] + 2), (px + pw + 10, axis[1] + 2), MUTED, 1.2)
        if k == 3:
            rim = [place((S_R * math.cos(t), S_R * math.sin(t), S_H)) for t in np.linspace(0, 2 * math.pi, 73)]
            b += poly(rim, RED, 3.2)
            cap, edge = place((6, 0, S_H)), place((S_R, 0, S_H))
            b += seg(cap, (px + pw + 10, cap[1] - 12), '#7a5510', 1.2) + dot(cap, 2.6, '#7a5510') + mono(px + pw + 14, cap[1] - 8, f'faces("{pick["selector"]}")', 13, '#7a5510', True, 7.7)
            b += seg((edge[0] + 2, edge[1]), (px + pw + 10, edge[1] + 22), RED, 1.2) + mono(px + pw + 14, edge[1] + 26, '.edges()', 13, RED, True, 7.7)
        if k == 4:
            zoom, zx, zy = 5.0, px + pw + 26, top + 36
            profile, at = corner_profile(zx, zy, zoom, True)
            b += text(zx, top + 24, 'From the side:', 13, INK, bold=True) + profile
            b += halo(text(at(S_R - S_F, S_H - S_F)[0] - 6, at(S_R - S_F, S_H - S_F)[1] + 18, f'radius {S_F:g}', 13, RED, 'middle', True))
            b += text(zx, zy + 15 * zoom + 18, 'dashes: before', 13, MUTED) + text(zx, zy + 15 * zoom + 36, 'red: after', 13, RED, bold=True)
    title = ('The script, one picture per line. ' + ' '.join(f'{line["code"]}: {say}' for line, say in zip(SCRIPT['lines'], says)))
    facts = {'lines': [line['code'] for line in SCRIPT['lines']], 'radius': S_R, 'height': S_H, 'fillet': S_F, 'faces_after_revolve': spin['faces'], 'faces_after_fillet': fillet['faces'],
             'edges_picked': pick['edges_picked'], 'selector': pick['selector']}
    return save('script-steps.svg', title, b, 10 + len(SCRIPT['lines']) * row), facts


# ---------------------------------------------------------------- LLM4CAD-Editor: faces named by the step that made them, and what a fillet does
def named_faces():
    b = ''
    for x, name in ((16, '1. The step: revolve_1'), (212, '2. The faces it leaves'), (408, '3. "Fillet which edge?"')):
        b += text(x, 28, name, 14.5, INK, bold=True)
    # the sketch and its axis
    ax, base, s = 60, 196, 2.6
    b += seg((ax, base + 14), (ax, 44), MUTED, 1.4, '9 3 2 3') + text(ax - 8, base - 20, 'axis', 13, MUTED, 'end')
    b += rect(ax, base - S_H * s, S_R * s, S_H * s, '#f6ecd3', GOLD, 1.8, 0)
    b += text(ax + S_R * s / 2, base - S_H * s / 2 + 4, 'sketch', 13, GOLD, 'middle', True)
    b += path(f'M{ax - 30},{base - 142} a 30 8 0 0 1 60 0', 'none', MUTED, 1.2, '4 3') + path(f'M{ax + 30},{base - 142} a 30 8 0 0 1 -60 0', 'none', MUTED, 1.6)
    b += arrow([(ax - 29.4, base - 138.5), (ax - 30, base - 143.5)], MUTED, 1.6)
    b += lines(16, 228, ['Spin this flat sketch', 'around the axis.'], 13, MUTED)
    # the solid, top cap in gold
    image, place = tile('script-can', 212, 40, 176, 166, paint=paint_can, palette=TOP_TONE)
    b += image
    cap, side = place((0, 0, S_H)), place((16, -12, S_H * 0.44))
    b += halo(text(cap[0], cap[1] + 4, 'top cap', 13, '#7a5510', 'middle', True)) + mono(214, 240, 'revolve_1.top_cap()', 13, GOLD, True) + text(214, 258, 'the flat top face, in gold', 13, MUTED)
    b += halo(text(side[0], side[1], 'side wall', 13, MUTED, 'middle'))
    # the rim
    image, place = tile('script-can', 408, 40, 176, 166)
    rim = [place((S_R * math.cos(t), S_R * math.sin(t), S_H)) for t in np.linspace(0, 2 * math.pi, 73)]
    b += image + poly(rim, RED, 3.2)
    b += lines(410, 240, ['The rim of the top cap.', 'A name can say that.'], 13, RED, 18, 'start', True)
    # what the fillet then does
    y = 278
    b += seg((16, y), (W - 16, y), LINE, 1) + text(16, y + 26, '4. Then the fillet runs: it makes that sharp edge round', 14.5, INK, bold=True)
    s2, ground = 2.2, y + 66 + S_H * 2.2
    b += tile('script-can-round', 420, y + 40, 164, 150, paint=paint_can, palette=STRIP_TONE)[0]
    for cx, rounded in ((108, False), (304, True)):
        f = S_F * s2 if rounded else 0
        left, right, top = cx - S_R * s2, cx + S_R * s2, ground - S_H * s2
        b += seg((cx - 70, ground), (cx + 70, ground), LINE, 1.4)
        b += path(f'M{left},{ground} L{left},{top + f} ' + (f'A{f},{f} 0 0 1 {left + f},{top} L{right - f},{top} A{f},{f} 0 0 1 {right},{top + f} ' if rounded else f'L{left},{top} L{right},{top} ') + f'L{right},{ground} Z', SKY, BLUE, 1.8)
        if rounded:
            b += path(f'M{left},{top + f} A{f},{f} 0 0 1 {left + f},{top}', 'none', RED, 3.6) + path(f'M{right - f},{top} A{f},{f} 0 0 1 {right},{top + f}', 'none', RED, 3.6)
            b += seg((right - f * 0.29, top + f * 0.29), (right + 20, top - 12), RED, 1.2) + text(right + 24, top - 8, f'radius {S_F:g}', 13, RED, bold=True)
        else:
            b += dot((left, top), 4.6, RED) + dot((right, top), 4.6, RED)
            b += seg((right + 4, top - 3), (right + 20, top - 12), RED, 1.2) + text(right + 24, top - 8, 'the rim', 13, RED, bold=True)
    b += arrow([(166, ground - 62), (238, ground - 62)], MUTED) + text(202, ground - 70, 'fillet', 13.5, INK, 'middle', True)
    b += lines(108, ground + 24, ['Before, seen from the side:', 'the rim is a sharp corner.'], 13, MUTED, 17, 'middle')
    b += lines(304, ground + 24, ['After: a quarter circle', 'takes the place of the corner.'], 13, MUTED, 17, 'middle')
    b += lines(502, ground + 24, ['In 3D: the red strip is a', 'new, curved face.'], 13, MUTED, 17, 'middle')
    title = (f'A cylinder made by one revolve step. The flat sketch is spun around an axis. The flat top face it leaves is named revolve_1.top_cap(). The edge to fillet is the rim of that top cap. '
             f'Then the fillet runs. Before, seen from the side, the rim is a sharp corner. After, a quarter circle of radius {S_F:g} takes the place of the corner. In 3D the rounded strip is a new, curved face.')
    return save('named-faces.svg', title, b, ground + 54), {'radius': S_R, 'height': S_H, 'fillet': S_F}


def name_vs_coordinate():
    b, s, ground = '', 2.0, {0: 196, 1: 372}
    for x, name in ((250, 'Before: height 50'), (470, 'After the edit: height 30')):
        b += text(x, 28, name, 14.5, INK, 'middle', True)
    rows = [('By coordinates', ['"the face at', 'height 50"']), ('By name', ['"the top cap', 'of revolve 1"'])]
    for r, (name, said) in enumerate(rows):
        g = ground[r]
        b += text(16, g - 84, name, 14.5, INK, bold=True) + lines(16, g - 64, said, 13, MUTED)
        for c, (cx, height) in enumerate(((250, 50), (470, 30))):
            b += seg((cx - 86, g), (cx + 86, g), LINE, 1.4)
            b += rect(cx - 50, g - height * s, 100, height * s, SKY, BLUE, 1.6, 0)
            ref = g - 50 * s if r == 0 else g - height * s
            hit = (r == 1) or c == 0
            b += seg((cx - 50, ref), (cx + 50, ref), GOLD, 4.5, None if hit else '7 5')
            if c == 1:
                b += mark(cx + 72, ref + 6, hit)
                words = ['still the top face'] if hit else ['nothing is at', 'height 50 now']
                b += lines(cx, g + 20, words, 13, TEAL if hit else RED, 17, 'middle', True)
        b += arrow([(332, g - 50), (386, g - 50)], MUTED)
        if r == 0:
            b += seg((16, g + 52), (W - 16, g + 52), LINE, 1)
    return save('name-vs-coordinate.svg', 'A cylinder seen from the side, before and after its height changes from 50 to 30. A reference by coordinates, the face at height 50, points at empty space after the edit. A reference by name, the top cap of revolve 1, still points at the top face.', b, 406)


# ---------------------------------------------------------------- LLM4CAD-Editor: how one test is scored, and the three levels
LEVELS = [('Parameter', 'one number', 96.3, 0.935, 0.176), ('Operation', 'one move', 93.3, 0.871, 0.579), ('Functional', 'what the part should do', 90.9, 0.708, 2.859)]


def llm4cad_experiments():
    b = head(16, 28, 'How one test request is scored')
    stages = [{'label': 'Request + old script', 'sub': 'one of 3,000 test cases', 'role': 'input'},
              {'label': 'The tuned model', 'sub': 'writes a new script', 'role': 'model'},
              {'label': 'Does it build?', 'sub': 'run it in the CAD kernel', 'role': 'check'},
              {'label': 'Compare with the reference', 'sub': 'solids: overlap. moves: edit distance', 'role': 'output'}]
    chain, y, _, _ = draw_chain(stages, 42)
    b += chain
    y += 34
    b += head(16, y, 'The result, for each level of request')
    y += 16
    left, right, top, height = 150, W - 30, y + 14, 150
    for value in (0, 50, 100):
        gy = top + height * (1 - value / 100)
        b += seg((left, gy), (right, gy), LINE, 1) + text(left - 8, gy + 4.5, f'{value}%', 12.5, MUTED, 'end')
    group = (right - left) / 3
    for k, (name, about, builds, overlap, distance) in enumerate(LEVELS):
        x = left + group * k + group / 2
        for dx, value, colour, label in ((-34, builds, TEAL, f'{builds}%'), (34, overlap * 100, BLUE, f'{overlap:.3f}')):
            bar = height * value / 100
            b += rect(x + dx - 26, top + height - bar, 52, bar, colour, colour, 0, 3) + text(x + dx, top + height - bar - 6, label, 13, INK, 'middle', True)
        b += text(x, top + height + 22, name, 14, INK, 'middle', True) + text(x, top + height + 40, about, 12.5, MUTED, 'middle')
        b += text(x, top + height + 60, f'edit distance {distance}', 12.5, MUTED, 'middle')
    b += rect(16, top + 30, 14, 12, TEAL, TEAL, 0, 3) + lines(36, top + 41, ['the script', 'builds'], 12.5, MUTED, 15)
    b += rect(16, top + 76, 14, 12, BLUE, BLUE, 0, 3) + lines(36, top + 87, ['overlap with', 'the reference', '(1 = same solid)'], 12.5, MUTED, 15)
    title = ('How LLM4CAD-Editor is tested. A request and an old script go to the tuned model, which writes a new script. The script is run in a CAD kernel. '
             'If it builds, the solid is compared with a reference solid. ' + ' '.join(f'{name} requests: {builds}% build, overlap {overlap}, edit distance {distance}.' for name, _, builds, overlap, distance in LEVELS))
    return save('llm4cad-experiments.svg', title, b, top + height + 76), {'levels': [list(row) for row in LEVELS]}


# ---------------------------------------------------------------- CAD-Refiner: the tree, the networks, the output table, and three ways to fail
def tree_node(x, y, label, kind='plain', w=None):
    w = w or 16 + 7.4 * len(label)
    fill, stroke = {'plain': (PAPER, MUTED), 'sketch': ('#fbf3df', GOLD), 'move': ('#e6f0ee', TEAL), 'curve': (SKY, BLUE)}[kind]
    return rect(x - w / 2, y - 14, w, 28, fill, stroke, 1.4, 6) + text(x, y + 4.5, label, 13, INK, 'middle', True)


def cad_refiner_tree():
    b = tile('plate', 16, 60, 170, 110)[0] + lines(101, 190, ['The part: a plate', 'with one hole'], 13, MUTED, 17, 'middle')
    nodes = {'model': (400, 30, 'CAD model', 'plain'), 'pair': (400, 84, 'sketch-extrude 1', 'plain'), 'sketch': (330, 138, 'sketch', 'sketch'), 'extrude': (510, 138, 'extrude', 'move'),
             'face': (330, 192, 'face 1', 'sketch'), 'loop1': (270, 246, 'loop 1: the outline', 'sketch'), 'loop2': (470, 246, 'loop 2: the hole', 'sketch')}
    links = [('model', 'pair'), ('pair', 'sketch'), ('pair', 'extrude'), ('sketch', 'face'), ('face', 'loop1'), ('face', 'loop2')]
    curves = [(204 + 44 * k, 300, 'line', 'loop1') for k in range(4)] + [(470, 300, 'circle', 'loop2')]
    for a, c in links:
        b += seg((nodes[a][0], nodes[a][1] + 14), (nodes[c][0], nodes[c][1] - 14), MUTED, 1.3)
    for x, y, label, parent in curves:
        b += seg((nodes[parent][0], nodes[parent][1] + 14), (x, y - 14), MUTED, 1.3) + tree_node(x, y, label, 'curve', 40 if label == 'line' else 56)
    for x, y, label, kind in nodes.values():
        b += tree_node(x, y, label, kind)
    b += text(204, 340, 'The tree says what the part is made of and how the pieces hang together. It holds no sizes.', 13, MUTED, 'start').replace('x="204.0"', 'x="16.0"')
    return save('cad-refiner-tree.svg', 'The tree that CAD Insighter would write for a plate with one hole. CAD model, then sketch-extrude 1, which has a sketch and an extrude. The sketch has face 1. Face 1 has loop 1, the outline, made of four lines, and loop 2, the hole, made of one circle.', b, 356)


def cad_refiner_inside():
    b = text(16, 28, 'what comes in', 13, MUTED, bold=True) + text(196, 28, 'four separate networks', 13, MUTED, bold=True) + text(424, 28, 'one decoder', 13, MUTED, bold=True)
    rows = [('the tree', 'GraphGPS', 'a graph network'), ('the words', 'DistilBERT', 'a small text model'), ('the kind of request', 'one small layer', None), ('the old recipe', 'recipe encoder', 'edits only')]
    for k, (source, name, sub) in enumerate(rows):
        y = 40 + 58 * k
        fill, stroke, _ = ROLE['input']
        b += rect(16, y, 150, 44, fill, stroke, 1.4) + text(91, y + 27, source, 13.5, INK, 'middle', True)
        b += gh_box(196, y, 180, 44, name, sub, 'model') + arrow([(169, y + 22), (193, y + 22)], MUTED) + arrow([(379, y + 22), (421, 86 + 34 * k)], MUTED)
    for k in range(4):
        fill, stroke, _ = ROLE['model']
        b += rect(424, 70 + 34 * k, 160, 30, fill, stroke, 1.4, 5) + text(504, 90 + 34 * k, f'layer {k + 1}', 13, INK, 'middle', True)
    b += arrow([(504, 208), (504, 232)], MUTED) + gh_box(424, 234, 160, 40, 'the recipe', 'commands + numbers', 'output')
    b += lines(16, 292, ['Each layer does the same two things: it looks at the vectors from the four networks,', 'and it mixes what it has so far. Four rounds of that, then the recipe is read off.'], 13, MUTED, 18)
    return save('cad-refiner-inside.svg', 'Inside CAD-Refiner. Four separate networks read the tree, the words, the kind of request, and the old recipe: GraphGPS, DistilBERT, one small layer, and a recipe encoder. Their outputs go to one decoder with four layers, which writes the recipe as commands and numbers.', b, 322)


P_L, P_W, P_T, P_R = (EXAMPLES['plate']['dimensions'][k] for k in ('length', 'width', 'thickness', 'hole_radius'))       # the plate with a hole, in millimetres
RECIPE_ROWS = [('SOL', 'start a loop', ''), ('Line', 'to', f'x {P_L:g}, y 0'), ('Line', 'to', f'x {P_L:g}, y {P_W:g}'), ('Line', 'to', f'x 0, y {P_W:g}'), ('Line', 'to', 'x 0, y 0'),
               ('SOL', 'start a loop', ''), ('Circle', 'center, radius', f'x {P_L / 2:g}, y {P_W / 2:g}, r {P_R:g}'), ('Extrude', 'plane, depth, kind', f'ground, {P_T:g}, new body'), ('EOS', 'the end', '')]


def recipe_table():
    b = head(16, 28, 'The output of CAD-Refiner: a table, one command per row')
    y = 44
    for x, name in ((16, 'row'), (56, 'command'), (136, 'what its numbers say'), (274, 'the numbers')):
        b += text(x, y + 10, name, 12.5, MUTED, bold=True)
    y += 18
    for k, (command, about, numbers) in enumerate(RECIPE_ROWS):
        colour = {'SOL': GOLD, 'EOS': MUTED, 'Extrude': TEAL}.get(command, BLUE)
        if command == 'Circle':
            b += rect(12, y + 1, 392, 22, '#fbf3dc', 'none', 0, 3)
        b += seg((16, y), (404, y), LINE, 0.8) + text(16, y + 17, str(k + 1), 13, MUTED) + text(56, y + 17, command, 13.5, colour, bold=True)
        b += text(136, y + 17, about, 13, MUTED) + text(274, y + 17, numbers, 13, INK)
        y += 24
    b += seg((16, y), (404, y), LINE, 0.8)
    # what the numbers mean: the same sketch, drawn flat, measured from the corner (0, 0)
    b += text(420, 56, 'What the numbers mean', 13.5, INK, bold=True)
    s, ox, oy = 2.0, 448, 178
    at = lambda u, v: (ox + u * s, oy - v * s)
    centre, edge = at(P_L / 2, P_W / 2), at(P_L / 2 + P_R, P_W / 2)
    b += poly([at(0, 0), at(P_L, 0), at(P_L, P_W), at(0, P_W)], BLUE, 2.2, None, True, '#eef3f7') + circ(centre, P_R * s, PAPER, BLUE, 2.2)
    b += arrow([at(0, 0), (ox + P_L * s + 16, oy)], MUTED, 1.3) + arrow([at(0, 0), (ox, oy - P_W * s - 18)], MUTED, 1.3)
    b += text(ox + P_L * s + 14, oy + 16, 'x', 13, MUTED, 'middle', True) + text(ox - 10, oy - P_W * s - 10, 'y', 13, MUTED, 'middle', True)
    b += seg(at(P_L / 2, 0), centre, GOLD, 1.4, '4 3') + seg(at(0, P_W / 2), centre, GOLD, 1.4, '4 3') + seg(centre, edge, RED, 2.2) + dot(centre, 3, INK)
    b += text(ox - 4, oy + 16, '0', 13, MUTED, 'middle') + text(at(P_L / 2, 0)[0], oy + 16, f'{P_L / 2:g}', 13, GOLD, 'middle', True) + text(at(P_L, 0)[0] - 4, oy + 16, f'{P_L:g}', 13, MUTED, 'middle')
    b += text(ox - 7, centre[1] + 4.5, f'{P_W / 2:g}', 13, GOLD, 'end', True) + text(ox - 7, at(0, P_W)[1] + 4.5, f'{P_W:g}', 13, MUTED, 'end')
    b += halo(text(edge[0] + 6, edge[1] - 6, f'r {P_R:g}', 13, RED, bold=True))
    b += lines(420, 222, [f'x {P_L / 2:g}, y {P_W / 2:g}: the center sits', f'{P_L / 2:g} to the right and {P_W / 2:g}', 'up from the corner (0, 0).', f'r {P_R:g}: the radius, from the', 'center to the edge.'], 13, INK, 17)
    # the table is run by a kernel
    b += lines(16, y + 30, ['Six kinds of command: SOL, Line, Arc, Circle, Extrude, EOS.', 'Every row has 16 number slots and uses the ones it needs.', 'Every number is stored as one of 256 levels.',
                            'The table is the recipe. It is not the solid.', 'The CAD kernel runs it to get the solid.'], 13, INK, 19)
    b += arrow([(300, y + 102), (440, y + 102)], MUTED) + text(370, y + 94, 'CAD kernel', 12.5, MUTED, 'middle')
    b += tile('plate', 446, y + 42, 140, 104)[0] + text(516, y + 160, 'the solid (a B-rep)', 13, MUTED, 'middle')
    circle = RECIPE_ROWS[6][2]
    title = (f'The recipe of a plate with a hole as a table in the DeepCAD format, one command per row: start a loop, four lines, start a loop, one circle, one extrude, and the end. '
             f'A small drawing shows what the numbers mean. The plate is {P_L:g} by {P_W:g}, measured from the corner (0, 0). In the Circle row, {circle}, the center of the circle is {P_L / 2:g} to the right and {P_W / 2:g} up, '
             f'and the radius is {P_R:g}. A CAD kernel runs the table and gives the solid.')
    return save('recipe-table.svg', title, b, y + 176), {'rows': [list(row) for row in RECIPE_ROWS], 'circle': circle, 'plate': [P_L, P_W, P_T], 'hole_across': 2 * P_R}


def cad_refiner_fails():
    b = ''
    names = [('A piece in the wrong place', 'shown by the authors'), ('A loop that does not close', 'a fault the checker looks for'), ('A loop that crosses itself', 'a fault the checker looks for')]
    for k, (name, source) in enumerate(names):
        x = 16 + 193 * k
        b += rect(x, 14, 182, 170, PAPER, LINE, 1, 6) + text(x + 91, 206, name, 13.5, INK, 'middle', True) + text(x + 91, 224, source, 12.5, MUTED, 'middle')
    x = 16                                                          # side view: a post that should stand on a plate
    b += text(x + 46, 40, 'wanted', 12.5, MUTED, 'middle') + rect(x + 14, 120, 64, 12, SKY, BLUE, 1.4, 0) + rect(x + 34, 92, 24, 28, SKY, BLUE, 1.4, 0)
    b += text(x + 136, 40, 'got', 12.5, RED, 'middle', True) + rect(x + 104, 120, 64, 12, SKY, BLUE, 1.4, 0) + rect(x + 140, 58, 24, 28, '#f3d9d1', RED, 1.6, 0)
    b += seg((x + 152, 88), (x + 152, 118), RED, 1.4, '4 3') + text(x + 146, 108, 'gap', 12.5, RED, 'end', True)
    b += text(x + 91, 164, 'the post floats above the plate', 12.5, MUTED, 'middle')
    x = 16 + 193                                                    # an open loop
    b += poly([(x + 46, 140), (x + 136, 140), (x + 136, 50), (x + 46, 50), (x + 46, 116)], BLUE, 2.2) + circ((x + 46, 128), 14, 'none', RED, 1.8, '4 3') + text(x + 66, 132, 'gap', 12.5, RED, bold=True)
    b += text(x + 91, 168, 'no closed outline, so no face', 12.5, MUTED, 'middle')
    x = 16 + 386                                                    # a bow tie
    b += poly([(x + 44, 150), (x + 138, 56), (x + 138, 150), (x + 44, 56)], BLUE, 2.2, close=True, fill='#eef3f7') + circ((x + 91, 103), 12, 'none', RED, 1.8, '4 3')
    b += text(x + 91, 174, 'inside and outside are unclear', 12.5, MUTED, 'middle')
    return save('cad-refiner-fails.svg', 'Three ways a recipe from CAD-Refiner can fail. A piece lands in the wrong place: a post that should stand on a plate floats above it and to one side. A loop does not close, so there is no face to extrude. A loop crosses itself, so inside and outside are unclear.', b, 238)


# ---------------------------------------------------------------- BrepCoder: one token per face, and how the tokens reach the language model
PLATE_FACES = ['Top', 'Bottom', 'Front', 'Right', 'Back', 'Left', 'Hole']
PLATE_LINKS = [('Top', s) for s in ('Front', 'Right', 'Back', 'Left', 'Hole')] + [('Bottom', s) for s in ('Front', 'Right', 'Back', 'Left', 'Hole')] + [('Front', 'Right'), ('Right', 'Back'), ('Back', 'Left'), ('Left', 'Front')]


def brep_tokens():
    b = text(16, 28, '1. Each face becomes a grid', 14.5, INK, bold=True) + text(310, 28, '2. Faces that share an edge are joined', 14.5, INK, bold=True)
    image, place = tile('plate', 16, 40, 270, 150, paint=paint_plate, palette=[FACE_COLOURS[0], FACE_COLOURS[1], FACE_COLOURS[2], FACE_COLOURS[3]])
    b += image
    on_face = 0
    for gx in np.linspace(-27, 27, 10):
        for gy in np.linspace(-18, 18, 10):
            inside = math.hypot(gx, gy) > 8
            on_face += inside
            b += circ(place((gx, gy, 10)), 2.1, INK if inside else PAPER, INK, 0.9)
    b += lines(16, 212, ['The top face: 10 × 10 points.', f'{on_face} lie on the face (black).', f'{100 - on_face} fall in the hole (white).'], 13, MUTED, 17)
    spots = {'Top': (447, 62), 'Bottom': (447, 218), 'Front': (330, 140), 'Right': (564, 140), 'Back': (400, 140), 'Left': (494, 140), 'Hole': (447, 140)}
    spots.update({'Front': (336, 168), 'Back': (336, 112), 'Left': (558, 112), 'Right': (558, 168)})
    for a, c in PLATE_LINKS:
        b += seg(spots[a], spots[c], MUTED, 1.2)
    for name, (x, y) in spots.items():
        b += rect(x - 31, y - 13, 62, 26, '#e6f0ee', TEAL, 1.4, 13) + text(x, y + 4.5, name, 13, INK, 'middle', True)
    y = 268
    b += seg((16, y), (W - 16, y), LINE, 1) + text(16, y + 26, f'3. One token per face: {len(PLATE_FACES)} faces, {len(PLATE_FACES)} tokens', 14.5, INK, bold=True)
    for k, name in enumerate(PLATE_FACES):
        x = 16 + 82 * k
        b += rect(x, y + 40, 74, 44, '#e6f0ee', TEAL, 1.4, 5) + text(x + 37, y + 58, name, 13, INK, 'middle', True) + text(x + 37, y + 75, '256 numbers', 12, MUTED, 'middle')
    b += text(16, y + 108, 'A token is a list of numbers that sums up one face: its shape, its size, and what its neighbors are.', 13, MUTED)
    title = (f'How BrepCoder reads a plate with one hole. Each face becomes a grid of 10 by 10 points. On the top face {on_face} points lie on the face and {100 - on_face} fall in the hole. '
             f'The {len(PLATE_FACES)} faces form a graph with {len(PLATE_LINKS)} links, one for every pair of faces that share an edge. The result is {len(PLATE_FACES)} tokens of 256 numbers, one per face.')
    return save('brep-tokens.svg', title, b, y + 122), {'faces': PLATE_FACES, 'links': len(PLATE_LINKS), 'grid_points_on_top_face': int(on_face)}


def writing_task():
    """BrepCoder, phase 1: the writing task is a game of guessing the next piece of the right code."""
    faces = EXAMPLES['plate']['faces']
    circle_line, answer = f'loop1.Circle(center=({P_L / 2:g}, {P_W / 2:g}), radius=', f'{P_R:g}'
    rounds = [('1. An easy piece', ['sketch0 = Sketch()', 'loop0 = '], [('Loop()', 92), ('Line', 5), ('Arc', 3)], 'Loop()', True, ['Good guess:', 'the code so', 'far is enough.']),
              ('2. A number, early in training', ['loop1 = Loop()', circle_line], [('5', 31), ('12', 27), (answer, 14)], answer, False, ['Bad guess:', 'the code does', f'not say {answer}.']),
              ('3. The same number, late in training', ['loop1 = Loop()', circle_line], [(answer, 88), (f'{P_R - 1:g}', 7), (f'{P_R + 1:g}', 5)], answer, True, ['Good guess:', 'the face tokens', 'carry the size.'])]
    b = head(16, 28, 'The writing task: guess the next piece of the code')
    b += tile('plate', 16, 38, 112, 80)[0] + text(140, 62, f'The model always sees the part, as {faces} face tokens:', 13, INK)
    for k in range(faces):
        b += rect(140 + 24 * k, 72, 18, 18, SKY, BLUE, 1.3, 3)
    b += text(140, 112, 'The full right code is known, so the right next piece is known too.', 13, MUTED)
    y = 136
    for x, name in ((16, 'the right code, shown so far'), (348, "the model's guess"), (478, 'the right piece')):
        b += text(x, y, name, 12.5, MUTED, bold=True)
    for k, (name, shown, guesses, right, good, verdict) in enumerate(rounds):
        y0 = 146 + 112 * k
        b += seg((16, y0), (W - 16, y0), LINE, 1) + text(16, y0 + 23, name, 14, INK, bold=True)
        b += rect(16, y0 + 34, 320, 56, '#f7f5ef', LINE, 1, 4) + mono(26, y0 + 55, shown[0], 12.5, MUTED, False, 7.5) + mono(26, y0 + 76, shown[1], 12.5, INK, True, 7.5)
        gap = 26 + len(shown[1]) * 7.5 + 3
        b += rect(gap, y0 + 62, 24, 19, '#fbf3dc', GOLD, 1.5, 3) + text(gap + 12, y0 + 76.5, '?', 13.5, GOLD, 'middle', True)
        for j, (label, chance) in enumerate(guesses):
            yy, colour = y0 + 50 + 19 * j, (TEAL if label == right else MUTED)
            b += mono(348, yy, label, 12.5, colour, label == right, 7.5) + rect(398, yy - 10, chance * 0.4, 11, colour, 'none', 0, 2) + text(398 + chance * 0.4 + 5, yy, f'{chance}%', 12.5, colour)
        b += mono(478, y0 + 50, right, 13.5, TEAL, True, 8) + lines(478, y0 + 70, verdict, 13, TEAL if good else RED, 16, 'start', True)
    y = 146 + 112 * len(rounds)
    b += seg((16, y), (W - 16, y), LINE, 1)
    b += lines(16, y + 24, ['After a bad guess the weights are changed a little, so the right piece gets a higher', 'chance next time. Green marks the right piece. The chances are made up for this picture.'], 13, INK, 19)
    title = (f'The writing task of BrepCoder as a guessing game, on the plate with a hole. The model always sees the part as {faces} face tokens, and the start of the right code. It must guess the next piece. '
             f'First, an easy piece: after "loop0 =" the right piece is Loop(), and the code so far is enough to guess it. Second, a number, early in training: after "{circle_line}" the right piece is {answer}, '
             f'but the model gives it a low chance, because the code so far does not say {answer}. Third, the same number late in training: the model gives {answer} a high chance, because the face tokens now carry the size of the hole. '
             'The chances are made up for this picture.')
    return save('writing-task.svg', title, b, y + 58), {'line': circle_line, 'answer': answer, 'face_tokens': faces, 'easy': ['loop0 =', 'Loop()'], 'chances_are_made_up': True}


def brepcoder_phase2():
    b = text(16, 28, 'The projector changes the size of every face token', 14.5, INK, bold=True)
    for k in range(3):
        b += rect(16 + 5 * k, 44 + 5 * k, 96, 40, '#e6f0ee', TEAL, 1.4, 5)
    b += text(74, 76, '7 face tokens', 13, INK, 'middle', True) + text(74, 112, '256 numbers each', 12.5, MUTED, 'middle')
    for k, sizes in enumerate(('256 → 640', '640 → 1,024', '1,024 → 1,536')):
        x = 158 + 104 * k
        b += gh_box(x, 50, 92, 40, f'layer {k + 1}', sizes, 'model') + arrow([(x - 14 if k else 130, 70), (x - 2, 70)], MUTED)
    b += arrow([(458, 70), (474, 70)], MUTED)
    for k in range(3):
        b += rect(476 + 5 * k, 44 + 5 * k, 98, 40, '#fbf3df', GOLD, 1.4, 5)
    b += text(535, 76, '7 vectors', 13, INK, 'middle', True) + text(535, 112, '1,536 numbers each', 12.5, MUTED, 'middle')
    b += text(16, 138, 'A word inside Qwen2.5 is also a list of 1,536 numbers. Now a face has the same size as a word.', 13, MUTED)
    y = 160
    b += seg((16, y), (W - 16, y), LINE, 1) + text(16, y + 26, 'What the language model reads: faces first, then the task in words', 14.5, INK, bold=True)
    x = 16
    for k in range(7):
        b += rect(x, y + 42, 31, 30, '#fbf3df', GOLD, 1.4, 5) + text(x + 15.5, y + 62, f'f{k + 1}', 13, INK, 'middle', True)
        x += 35
    for word in ('Write', 'the', 'CAD', 'code', 'of', 'this', 'solid.'):
        w = 12 + 7.6 * len(word)
        b += rect(x, y + 42, w, 30, PAPER, MUTED, 1.2, 5) + text(x + w / 2, y + 62, word, 13, INK, 'middle')
        x += w + 4
    b += text(16 + 121, y + 90, '7 faces', 12.5, GOLD, 'middle', True) + text(418, y + 90, 'the task prompt', 12.5, MUTED, 'middle', True)
    b += arrow([(300, y + 98), (300, y + 118)], MUTED) + gh_box(210, y + 120, 180, 36, 'Qwen2.5, 1.5 billion weights', None, 'model') + arrow([(300, y + 158), (300, y + 178)], MUTED)
    b += gh_box(150, y + 180, 300, 40, 'the code, one token after another', 'or, for a question, the letter of the answer', 'output')
    return save('brepcoder-phase2.svg', 'Phase 2 of BrepCoder. A projector with three layers changes each of the 7 face tokens from 256 numbers to 640, then 1,024, then 1,536 numbers, the size of a word inside Qwen2.5. The language model reads the 7 face vectors first and then the task prompt in words, and writes the code one token after another.', b, y + 234)


# ---------------------------------------------------------------- the three layers of a recipe: shapes, rules, move
def sketch_plain(cx, cy, s, width=60.0, colour=BLUE, hole=(0.0, 0.0), radius=8.0, corners=None):
    corners = corners or [(-width / 2, -20), (width / 2, -20), (width / 2, 20), (-width / 2, 20)]
    pts = [(cx + x * s, cy - y * s) for x, y in corners]
    return poly(pts, colour, 2.0, close=True) + circ((cx + hole[0] * s, cy - hole[1] * s), radius * s, 'none', colour, 2.0), pts


def rule_marks(cx, cy, s, width=60.0):
    half = width / 2 * s
    b = dim((cx - half, cy + 20 * s), (cx + half, cy + 20 * s), f'{width:g}', 13) + dim((cx - half, cy + 20 * s), (cx - half, cy - 20 * s), '40', 13)
    b += seg((cx - half - 6, cy), (cx + half + 6, cy), GOLD, 1.0, '7 3 2 3') + seg((cx, cy - 20 * s - 6), (cx, cy + 20 * s + 6), GOLD, 1.0, '7 3 2 3')
    for x, y, letter in ((cx + half * 0.55, cy - 20 * s - 7, 'H'), (cx + half + 9, cy - 20 * s * 0.5, 'V')):
        b += text(x, y + 4, letter, 12.5, GOLD, 'middle', True)
    return b + halo(text(cx + 8 * s + 4, cy - 8 * s - 2, 'r 8', 12.5, GOLD, 'start', True))


def sketch_layers():
    b, s, cy = '', 2.2, 116
    for x, name in ((16, '1. Shapes'), (212, '2. Rules'), (408, '3. Move')):
        b += text(x, 28, name, 14.5, INK, bold=True)
    drawing, pts = sketch_plain(100, cy, s)
    b += drawing + text(pts[0][0] - 2, pts[0][1] + 16, '(0, 0)', 12.5, MUTED) + text(pts[2][0] + 2, pts[2][1] - 7, '(60, 40)', 12.5, MUTED, 'end')
    b += lines(16, 206, ['4 lines and 1 circle,', 'each with its coordinates.'], 13, MUTED, 17)
    b += sketch_plain(304, cy, s)[0] + rule_marks(304, cy, s)
    b += lines(212, 206, ['Relations: flat (H), upright (V),', 'the circle sits in the middle.', 'Sizes: 60, 40, r 8.'], 13, MUTED, 17)
    b += tile('plate', 408, 54, 176, 120)[0] + lines(408, 206, ['Extrude 10: pull the', 'drawing into a solid.'], 13, MUTED, 17)
    y = 284
    b += seg((16, y - 16), (W - 16, y - 16), LINE, 1)
    b += lines(16, y, ['"Rules" in these notes means layer 2 only: the relations and the sizes inside a sketch.', 'Layers 1 and 3 alone build the same solid today.', 'Layer 2 decides what happens when a number changes.'], 13, INK, 19)
    y += 19
    return save('sketch-layers.svg', 'The three layers of one recipe step. Layer 1, shapes: four lines and one circle with their coordinates. Layer 2, rules: the sides are flat or upright, the circle sits in the middle, and the sizes are 60, 40, and radius 8. Layer 3, the move: extrude 10 pulls the drawing into a solid.', b, y + 32)


# ---------------------------------------------------------------- HistCAD: the same edit on the same shape, with all rules and with almost none
def histcad_edit():
    b, s = '', 1.75
    wide = 78.0
    cols = [(160, 'All true rules'), (446, 'Only "ends are joined"')]
    for cx, name in cols:
        b += text(cx, 28, name, 14.5, INK, 'middle', True)
    b += text(16, 52, 'Before', 13, MUTED, bold=True)
    for k, (cx, _) in enumerate(cols):
        drawing, pts = sketch_plain(cx, 104, s)
        b += drawing
        if k == 0:
            b += rule_marks(cx, 104, s)
        else:
            b += ''.join(dot(p, 4, GOLD) for p in pts) + dim((pts[0][0], pts[0][1]), (pts[1][0], pts[1][1]), '60', 13)
    b += text(W / 2, 176, 'the same drawing, the same solid', 13, MUTED, 'middle')
    y = 200
    b += seg((16, y), (W - 16, y), LINE, 1) + text(W / 2, y + 22, f'The edit: width 60 → {wide:g}', 14.5, GOLD, 'middle', True) + text(16, y + 46, 'After', 13, MUTED, bold=True)
    cy = y + 100
    b += sketch_plain(cols[0][0], cy, s, wide)[0] + rule_marks(cols[0][0], cy, s, wide)
    grow = wide - 60
    bent = [(-30, -20), (30 + grow, -20), (30, 20), (-30, 20)]
    drawing, pts = sketch_plain(cols[1][0] - grow / 2 * s, cy, s, 60, BLUE, corners=bent)
    b += drawing + ''.join(dot(p, 4, GOLD) for p in pts) + dim((pts[0][0], pts[0][1]), (pts[1][0], pts[1][1]), f'{wide:g}', 13)
    b += seg(pts[1], pts[2], RED, 2.6)
    y = cy + 66
    verdicts = [('the width is 78', True, True), ('the part still builds', True, True), ('the other relations are kept', True, False)]
    for i, (words, left, right) in enumerate(verdicts):
        b += text(W / 2, y + 20 * i, words, 13, MUTED, 'middle')
        b += mark(cols[0][0] - 86, y + 20 * i + 1, left) + mark(cols[1][0] + 86, y + 20 * i + 1, right)
    b += lines(16, y + 72, ['Right: the side leans, and the hole is no longer in the middle. Nothing told them to follow.', 'This is one way the solver can answer. With so few rules there are many.'], 13, INK, 19)
    return save('histcad-edit.svg', 'One sketch, a rectangle 60 by 40 with a hole in the middle, edited in two versions. With all true rules, widening it to 78 gives a wider rectangle with the hole still in the middle. With only the rule that ends are joined, one side leans and the hole is no longer in the middle. Both reach the width 78 and both still build, but only the first keeps the other relations.', b, y + 104), {'width_before': 60, 'width_after': wide}


# ---------------------------------------------------------------- picture dictionary: sketch shapes, sketch rules, dimensions
def icon_line(a, b_, colour=BLUE, width=2.2):
    return seg(a, b_, colour, width)


RULE_ICONS = {}


def icon(name):
    def keep(fn):
        RULE_ICONS[name] = fn
        return fn
    return keep


@icon('line')
def _(x, y): return icon_line((x + 26, y + 42), (x + 86, y + 12))
@icon('circle')
def _(x, y): return circ((x + 56, y + 27), 17, 'none', BLUE, 2.2)
@icon('arc')
def _(x, y): return path(f'M{x + 28},{y + 42} A 30 30 0 0 1 {x + 84},{y + 42}', 'none', BLUE, 2.2)
@icon('ellipse')
def _(x, y): return f'<ellipse cx="{x + 56}" cy="{y + 27}" rx="30" ry="15" fill="none" stroke="{BLUE}" stroke-width="2.2"/>'
@icon('free curve')
def _(x, y): return path(f'M{x + 22},{y + 40} C{x + 40},{y - 4} {x + 62},{y + 62} {x + 90},{y + 14}', 'none', BLUE, 2.2)
@icon('horizontal')
def _(x, y): return icon_line((x + 24, y + 28), (x + 88, y + 28)) + text(x + 56, y + 20, 'H', 12.5, GOLD, 'middle', True)
@icon('vertical')
def _(x, y): return icon_line((x + 50, y + 6), (x + 50, y + 46)) + text(x + 62, y + 30, 'V', 12.5, GOLD, 'middle', True)
@icon('parallel')
def _(x, y): return icon_line((x + 24, y + 40), (x + 70, y + 10)) + icon_line((x + 44, y + 44), (x + 90, y + 14))
@icon('perpendicular')
def _(x, y): return icon_line((x + 26, y + 42), (x + 88, y + 42)) + icon_line((x + 46, y + 42), (x + 46, y + 6)) + poly([(x + 46, y + 32), (x + 56, y + 32), (x + 56, y + 42)], GOLD, 1.6)
@icon('equal')
def _(x, y):
    ticks = ''.join(seg((cx - 3, cy + 5), (cx + 3, cy - 5), GOLD, 1.8) for cx, cy in ((x + 40, y + 14), (x + 72, y + 40)))
    return icon_line((x + 18, y + 14), (x + 62, y + 14)) + icon_line((x + 50, y + 40), (x + 94, y + 40)) + ticks
@icon('tangent')
def _(x, y): return circ((x + 46, y + 30), 16, 'none', BLUE, 2.2) + icon_line((x + 20, y + 14), (x + 96, y + 14)) + dot((x + 46, y + 14), 3.2, GOLD)
@icon('normal')
def _(x, y): return circ((x + 40, y + 28), 17, 'none', BLUE, 2.2) + icon_line((x + 57, y + 28), (x + 96, y + 28)) + poly([(x + 57, y + 20), (x + 65, y + 20), (x + 65, y + 28)], GOLD, 1.6) + seg((x + 57, y + 8), (x + 57, y + 48), MUTED, 1, '3 3')
@icon('coincident')
def _(x, y): return icon_line((x + 20, y + 42), (x + 56, y + 20)) + icon_line((x + 56, y + 20), (x + 94, y + 38)) + dot((x + 56, y + 20), 4, GOLD)
@icon('concentric')
def _(x, y): return circ((x + 56, y + 27), 20, 'none', BLUE, 2.2) + circ((x + 56, y + 27), 10, 'none', BLUE, 2.2) + dot((x + 56, y + 27), 3, GOLD)
@icon('fixed')
def _(x, y):
    pin = poly([(x + 56, y + 22), (x + 46, y + 38), (x + 66, y + 38)], GOLD, 1.8, close=True, fill='#f6ecd3')
    return pin + seg((x + 40, y + 42), (x + 72, y + 42), GOLD, 1.8) + ''.join(seg((x + 44 + 7 * k, y + 42), (x + 40 + 7 * k, y + 48), GOLD, 1.2) for k in range(5)) + dot((x + 56, y + 22), 4, BLUE)
@icon('distance')
def _(x, y): return dot((x + 24, y + 38), 3.2, BLUE) + dot((x + 88, y + 38), 3.2, BLUE) + dim((x + 24, y + 38), (x + 88, y + 38), '40', -16)
@icon('angle')
def _(x, y): return icon_line((x + 24, y + 42), (x + 92, y + 42)) + icon_line((x + 24, y + 42), (x + 82, y + 10)) + path(f'M{x + 60},{y + 42} A 36 36 0 0 0 {x + 55.5},{y + 24.6}', 'none', GOLD, 1.6) + text(x + 74, y + 34, '30°', 12.5, GOLD, 'middle', True)
@icon('radius')
def _(x, y): return circ((x + 50, y + 27), 19, 'none', BLUE, 2.2) + arrow([(x + 50, y + 27), (x + 66, y + 17)], GOLD, 1.4, head=5) + text(x + 86, y + 18, 'R 8', 12.5, GOLD, 'middle', True)
@icon('diameter')
def _(x, y): return circ((x + 50, y + 27), 19, 'none', BLUE, 2.2) + arrow([(x + 34, y + 37), (x + 66, y + 17)], GOLD, 1.4, head=5) + arrow([(x + 66, y + 17), (x + 34, y + 37)], GOLD, 1.4, head=5) + text(x + 88, y + 18, 'Ø 16', 12.5, GOLD, 'middle', True)


RULE_WORDS = [('Shapes you draw', [('line', 'a straight piece'), ('circle', 'a full round'), ('arc', 'a piece of a circle'), ('ellipse', 'a stretched circle'), ('free curve', 'a smooth bend')]),
              ('Relations between shapes', [('horizontal', 'lies flat'), ('vertical', 'stands upright'), ('parallel', 'same direction'), ('perpendicular', 'at a right angle'), ('equal', 'same size'),
                                            ('tangent', 'just touches'), ('normal', 'at 90° to a curve'), ('coincident', 'two points are one'), ('concentric', 'same center'), ('fixed', 'cannot move')]),
              ('Sizes (dimensions)', [('distance', 'how far apart'), ('angle', 'how far turned'), ('radius', 'center to rim'), ('diameter', 'rim to rim')])]


def rules_dictionary():
    b, y, w = '', 14, 113.6
    for group, items in RULE_WORDS:
        b += head(16, y + 14, group)
        y += 26
        for k, (name, meaning) in enumerate(items):
            x, row = 16 + (k % 5) * w, y + (k // 5) * 104
            b += rect(x + 3, row, w - 6, 96, PAPER, LINE, 1, 6) + RULE_ICONS[name](x, row + 4)
            b += text(x + w / 2, row + 72, name, 13.5, INK, 'middle', True) + text(x + w / 2, row + 88, meaning, 12, MUTED, 'middle')
        y += 104 * math.ceil(len(items) / 5) + 8
    names = '; '.join(f"{group}: " + ', '.join(f'{name} ({meaning})' for name, meaning in items) for group, items in RULE_WORDS)
    return save('rules-dictionary.svg', 'A picture dictionary of sketch words, one small drawing per word. ' + names + '.', b, y - 4), {'words': {group: [name for name, _ in items] for group, items in RULE_WORDS}}


# ---------------------------------------------------------------- picture dictionary: the moves that the first page of moves does not show
MORE_MOVES = [('new body', 'ex-join', ['The new piece stays', 'a separate solid.'], 'two'), ('join', 'ex-join', ['The new piece is glued', 'onto the old solid.'], None),
              ('cut', 'ex-cut', ['The new piece is taken', 'out of the old solid.'], None), ('intersect', 'ex-intersect', ['Only what lies inside', 'both pieces is kept.'], None),
              ('pocket', 'pocket', ['A cut that stops', 'inside the solid.'], None), ('groove', 'groove', ['A revolve that cuts:', 'a ring is taken out.'], None),
              ('helical sweep', 'helix', ['Drag a sketch along', 'a screw line: a spring.'], None), ('thread', 'thread', ['A screw line on a rod', 'or inside a hole.'], None)]


def more_moves():
    b, w = '', 142
    post_paint = paint_by(lambda point, normal: (point[..., 2] > 12.3) | ((np.hypot(point[..., 0], point[..., 1]) < 11.3) & (point[..., 2] > 11.7)))
    b += head(16, 28, 'What an extrude does with the solid that is already there')
    for k, (name, key, words, paint) in enumerate(MORE_MOVES):
        x, y = 16 + (k % 4) * w, 40 + (k // 4) * 212
        if k == 4:
            b += head(16, y + 8, 'Four more moves')
        y += 0 if k < 4 else 20
        style = {'paint': post_paint, 'palette': TWO_TONE} if paint else {}
        b += rect(x + 3, y, w - 6, 176, PAPER, LINE, 1, 6) + tile(key, x + 8, y + 4, w - 16, 104, **style)[0]
        b += text(x + w / 2, y + 128, name, 14, INK, 'middle', True) + lines(x + w / 2, y + 146, words, 12.5, MUTED, 15, 'middle')
    return save('more-moves.svg', 'Eight more words for moves, each with a small solid. ' + ' '.join(f"{name}: {' '.join(words)}" for name, _, words, _ in MORE_MOVES), b, 40 + 212 + 20 + 176 + 12), {'words': [name for name, *_ in MORE_MOVES]}


# ---------------------------------------------------------------- the reference page: names that CAD programs give to the same moves
THICK = lambda p: sd_box(p, (-25, -18, 0), (25, 18, 16))
OPEN_FRONT = lambda d, p: np.maximum(d, -p[..., 1])                                        # cut the solid open: keep only the back half
ring = lambda p, cx, radius, z0, z1: np.maximum(np.hypot(p[..., 0] - cx, p[..., 1]) - radius, np.maximum(z0 - p[..., 2], p[..., 2] - z1))
SOLIDS.update({
    'name-boss': (lambda p: np.minimum.reduce([BLOCK(p), ring(p, -11, 9, 0, 24), sd_box(p, (5, -8, 0), (21, 8, 19))]), BOX_BLOCK, 0.8),
    'name-shaft': (lambda p: np.minimum.reduce([sd_post(p, 13, 0, 12), sd_post(p, 8, 0, 34), sd_post(p, 5, 0, 44)]), ((-13, -13, 0), (13, 13, 44)), 0.8),
    'name-holes': (lambda p: OPEN_FRONT(np.maximum.reduce([THICK(p), -ring(p, -11, 5, -2, 18), -ring(p, 11, 5, 7, 18)]), p), ((-25, 0, 0), (25, 18, 16)), 0.7),
    'name-counterbore': (lambda p: OPEN_FRONT(np.maximum.reduce([THICK(p), -ring(p, 0, 4, -2, 18), -ring(p, 0, 9, 10, 18)]), p), ((-25, 0, 0), (25, 18, 16)), 0.7),
})
MOVE_NAMES = [('pocket', 'pocket', ['An extrude that cuts', 'and stops inside.'], None),
              ('groove', 'groove', ['A revolve that cuts:', 'a ring is taken out.'], None),
              ('pad, boss', 'name-boss', ['An extrude that adds.', 'A boss is often round.'], 'added'),
              ('shaft', 'name-shaft', ['A revolve that adds:', 'a round, stepped bar.'], None),
              ('through hole, blind hole', 'name-holes', ['Round cuts, also called bores.', 'One goes through, one stops.'], 'cut'),
              ('counterbore', 'name-counterbore', ['A wider, shallow hole on top', 'of a hole, for a bolt head.'], 'cut')]


def move_names():
    b, w = head(16, 28, 'The same moves under other names'), 189
    added = paint_by(lambda point, normal: point[..., 2] > 12.3)
    cut_face = paint_by(lambda point, normal: (normal[..., 1] < -0.9) & (np.abs(point[..., 1]) < 0.4))
    for k, (name, key, words, kind) in enumerate(MOVE_NAMES):
        x, y = 16 + (k % 3) * w, 40 + (k // 3) * 206
        style = {'paint': added, 'palette': TWO_TONE} if kind == 'added' else {'paint': cut_face, 'palette': [(214, 226, 236), (244, 234, 208)]} if kind == 'cut' else {}
        image, place = tile(key, x + 8, y + 4, w - 16, 112, **style)
        b += rect(x + 3, y, w - 6, 194, PAPER, LINE, 1, 6) + image
        if key == 'name-holes':
            for cx, label in ((-11, 'through'), (11, 'blind')):
                q = place((cx, 0, 16))
                b += halo(text(q[0], q[1] - 12, label, 13, INK, 'middle', True))
        if key == 'name-boss':
            for q3, label in (((-11, 0, 24), 'boss'), ((13, 0, 19), 'pad')):
                q = place(q3)
                b += halo(text(q[0], q[1] - 14, label, 13, INK, 'middle', True))
        if kind == 'cut':
            b += text(x + w - 12, y + 18, 'cut open', 12.5, MUTED, 'end')
        b += text(x + w / 2, y + 138, name, 14, INK, 'middle', True) + lines(x + w / 2, y + 158, words, 13, MUTED, 16, 'middle')
    title = 'Six names that CAD programs use for moves, each with a small solid. ' + ' '.join(f"{name}: {' '.join(words)}" for name, _, words, _ in MOVE_NAMES)
    return save('move-names.svg', title, b, 40 + 206 + 194 + 12), {'words': [name for name, *_ in MOVE_NAMES]}


def kernel_layers():
    """The reference page: CadQuery and FreeCAD are ways to tell a kernel what to do. OpenCASCADE is the kernel."""
    b = head(16, 28, 'Which one is the kernel?')
    b += text(16, 54, 'Ways to say what to build. None of these is a kernel.', 13, MUTED)
    tops = [(16, 'CadQuery', 'a recipe as Python code'), (212, 'FreeCAD', 'windows and buttons'), (408, "a paper's own program", 'for example, to measure')]
    for x, label, sub in tops:
        b += gh_box(x, 64, 176, 52, label, sub, 'input') + arrow([(x + 88, 118), (x + 88, 148)], MUTED)
    b += rect(16, 150, 568, 62, ROLE['check'][0], TEAL, 1.8, 6)
    b += text(300, 176, 'OpenCASCADE: the CAD kernel', 14.5, INK, 'middle', True) + text(300, 197, 'It does the geometry: builds faces, cuts, rounds, and checks that the solid is closed.', 13, MUTED, 'middle')
    b += arrow([(300, 214), (300, 242)], MUTED) + gh_box(196, 244, 208, 50, 'the solid', 'a B-rep, saved as a STEP file', 'output')
    b += lines(16, 320, ['CadQuery and FreeCAD cannot build a solid alone. They pass every geometry job down', 'to the kernel. Other CAD programs, such as Fusion 360, have a different kernel inside.'], 13, INK, 19)
    title = ('Which one is the kernel? CadQuery, FreeCAD, and a paper\'s own program are ways to say what to build. None of them is a kernel. '
             'All three pass their geometry jobs down to OpenCASCADE, the CAD kernel, which builds faces, cuts, rounds, and checks that the solid is closed. The result is the solid, a B-rep, saved as a STEP file.')
    return save('kernel-layers.svg', title, b, 356), {'kernel': 'OpenCASCADE', 'not_kernels': ['CadQuery', 'FreeCAD']}


# ---------------------------------------------------------------- the page on unsolved problems: nine problems in four groups
def open_problems_map():
    """All open problems at once, in their four groups. The names come from scripts/cad_papers.json, the same list that fills the tables."""
    problems = json.loads((Path(__file__).resolve().parent / 'cad_papers.json').read_text())['open_problems']
    first_upper = lambda words: words[0].upper() + words[1:]
    tints = [('#eef3f7', BLUE), ('#e6f0ee', TEAL), ('#fbf3dc', GOLD), ('#f1f0ec', MUTED)]
    plain = lambda html: html.replace('&amp;', '&')
    word = lambda n: ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'][n]
    b = head(16, 28, f'{first_upper(word(sum(len(g["rows"]) for g in problems["groups"])))} open problems in {word(len(problems["groups"]))} groups')
    y, names = 42, []
    for pair in (problems['groups'][:2], problems['groups'][2:]):
        tall = 0
        cells = []
        for g in pair:
            rows = [(r['number'], wrap(f'{r["number"]}. {plain(r["name"])}', 36)) for r in g['rows']]
            cells.append((g, rows))
            tall = max(tall, 34 + 18 * sum(len(lines_) for _, lines_ in rows) + 6 * len(rows) + 4)
        for k, (g, rows) in enumerate(cells):
            x = 16 + 290 * k
            fill, colour = tints[problems['groups'].index(g)]
            b += rect(x, y, 278, tall, fill, colour, 1.4, 6) + text(x + 12, y + 22, plain(g['short']), 14, colour if colour != MUTED else INK, bold=True)
            yy = y + 44
            for number, lines_ in rows:
                if number in problems['meet']:
                    b += circ((x + 14, yy - 4.5), 3.6, RED, 'none', 0)
                b += lines(x + 24, yy, lines_, 13, INK, 18)
                yy += 18 * len(lines_) + 6
                names.append(' '.join(lines_))
        y += tall + 12
    meet = problems['meet']
    b += rect(16, y, 568, 58, PAPER, RED, 1.6, 6) + circ((30, y + 19.5), 3.6, RED, 'none', 0)
    b += text(42, y + 24, f'Where problems {meet[0]}, {meet[1]}, and {meet[2]} meet:', 13.5, RED, bold=True)
    b += text(42, y + 44, first_upper(problems['meet_text']) + '.', 13, INK)
    title = ('The open problems of the CAD papers in their groups. ' + ' '.join(f'{plain(g["short"])}: ' + '; '.join(f'{r["number"]}. {plain(r["name"])}' for r in g['rows']) + '.' for g in problems['groups'])
             + f' Problems {meet[0]}, {meet[1]}, and {meet[2]} meet in one place: {problems["meet_text"]}.')
    return save('open-problems-map.svg', title, b, y + 70), {'names': [r['name'] for g in problems['groups'] for r in g['rows']], 'groups': [g['id'] for g in problems['groups']], 'meet': meet}


# ---------------------------------------------------------------- ReliCAD: move the pivot pin, with and without rules
def lever(cx, cy, s, pin=(0.0, 0.0), boss=(0.0, 0.0), colour=BLUE):
    """Outline of a lever: a big round end (boss) and a small round end, joined by two straight sides that touch both."""
    (ax, ay), ra, (bx, by), rb = boss, 14.0, (70.0, 0.0), 8.0
    phi, length = math.atan2(by - ay, bx - ax), math.hypot(bx - ax, by - ay)
    alpha = math.acos((ra - rb) / length)
    pts = [(ax + ra * math.cos(t), ay + ra * math.sin(t)) for t in np.linspace(phi + alpha, phi + 2 * math.pi - alpha, 40)]
    pts += [(bx + rb * math.cos(t), by + rb * math.sin(t)) for t in np.linspace(phi - alpha, phi + alpha, 24)]
    put = lambda q: (cx + q[0] * s, cy - q[1] * s)
    b = poly([put(q) for q in pts], colour, 1.8, close=True, fill=SKY)
    b += circ(put((bx, by)), 3 * s, PAPER, colour, 1.6)
    return b, put


def relicad_pin():
    b, s, up = '', 1.65, 10.0
    panels = [('Before', (0, 0), (0, 0), None), ('After, with rules', (0, up), (0, up), True), ('After, without rules', (0, up), (0, 0), False)]
    for k, (name, pin, boss, ok) in enumerate(panels):
        x = 16 + 193 * k
        cx, cy = x + 44, 118
        b += text(x, 28, name, 14.5, INK, bold=True)
        outline, put = lever(cx, cy, s, pin, boss)
        b += seg((x + 8, cy), (x + 176, cy), LINE, 1, '4 4') + outline
        b += circ(put(pin), 6 * s, PAPER if ok is not False else '#f3d9d1', RED if ok is False else BLUE, 1.8) + dot(put(pin), 2.4, GOLD)
        if ok is not None:
            b += arrow([(cx - 34, cy), (cx - 34, cy - up * s)], GOLD, 1.6, head=5) + text(cx - 38, cy - up * s / 2 + 22, '10', 12.5, GOLD, 'end', True)
            b += mark(x + 166, 60, ok)
        words = {None: ['The round end is drawn around', 'the pin. The two sides touch it.'], True: ['The round end follows the pin', '(same center). The sides still', 'touch it (tangent).'],
                 False: ['Only the pin hole moves.', 'It breaks out of the round end.']}[ok]
        b += lines(x, 186, words, 13, MUTED if ok is not False else RED, 17)
    b += lines(16, 252, ['The edit: "Move the pivot pin up by 10 mm."', 'A lever drawn for these notes. The paper shows this edit on its own part.'], 13, MUTED, 18)
    return save('relicad-pin.svg', 'A lever with a pivot pin, before and after the pin is moved up by 10. With rules, the round end keeps the same center as the pin and the two sides stay tangent to it, so the whole end follows. Without rules, only the pin hole moves, and it breaks out of the round end.', b, 284), {'moved_up': up, 'boss_radius': 14.0, 'pin_radius': 6.0, 'breaks_out': bool(up + 6.0 > 14.0)}


# ---------------------------------------------------------------- DIP-CAD: a rib that is tied, a rib that is typed, and the order of the rules
def rib_side(cx, ground, s, base, foot, colour=BLUE, rib_colour=None):
    put = lambda x, z: (cx + (x - 50) * s, ground - z * s)
    b = poly([put(0, 0), put(100, 0), put(100, base), put(0, base)], colour, 1.8, close=True, fill=SKY)
    tri = [put(RIB['x0'], foot), put(RIB['x0'] + RIB['length'], foot), put(RIB['x0'], foot + RIB['height'])]
    return b + poly(tri, rib_colour or colour, 1.8, close=True, fill='#f3d9d1' if rib_colour == RED else SKY), put


def dip_rib():
    b, s, new = '', 1.35, 12.0
    for cx, name in ((240, 'Today: base height 20'), (460, f'After the edit: base height {new:g}')):
        b += text(cx, 28, name, 14.5, INK, 'middle', True)
    rows = [('Tied', ['the foot of the rib', 'lies on the top edge', 'of the base'], True), ('Typed', ['the foot of the rib', 'is drawn at', 'height 20'], False)]
    for r, (name, words, tied) in enumerate(rows):
        ground = 150 + 168 * r
        b += text(16, ground - 78, name, 14.5, GOLD if tied else RED, bold=True) + lines(16, ground - 58, words, 13, MUTED, 17)
        for c, (cx, base) in enumerate(((240, 20.0), (460, new))):
            foot = base if tied else 20.0
            broken = (not tied) and c == 1
            drawing, put = rib_side(cx, ground, s, base, foot, BLUE, RED if broken else None)
            b += seg((cx - 86, ground), (cx + 86, ground), LINE, 1.4) + drawing
            if tied:
                b += seg(put(RIB['x0'], foot), put(RIB['x0'] + RIB['length'], foot), GOLD, 4)
            else:
                b += dim(put(100, 0), put(100, 20), '20', -14, GOLD if not broken else RED)
            if c == 1:
                b += mark(cx + 74, ground - 70, tied)
                b += text(cx, ground + 22, 'the rib follows the base' if tied else f'the rib hangs in the air: a gap of {20 - new:g}', 13, TEAL if tied else RED, 'middle', True)
        b += arrow([(338, ground - 30), (366, ground - 30)], MUTED)
        if r == 0:
            b += seg((16, ground + 40), (W - 16, ground + 40), LINE, 1)
    return save('dip-rib.svg', f'A block with a rib, seen from the side, in two versions that look the same today. When the base is made lower, from 20 to {new:g}, the tied rib follows the base. The typed rib stays at height 20 and hangs in the air, with a gap of {20 - new:g}.', b, 150 + 168 + 40), {'base_before': 20, 'base_after': new, 'gap': 20 - new}


def dip_rule_order():
    b, w = '', 142
    steps = [('The rough drawing', ['what the model drew:', 'close, but not exact'], 0), ('1. Tie to what is there', ['the foot lies along', 'the old top edge'], 1),
             ('2. Inside the sketch', ['ends meet, the short', 'side is upright'], 2), ('3. Sizes for the rest', ['height 30, length 40:', 'the only typed numbers'], 3)]
    for k, (name, words, stage) in enumerate(steps):
        x, ground, s = 16 + k * w, 150, 1.9
        put = lambda px, pz: (x + 18 + px * s, ground - pz * s)
        b += text(x, 28, name, 13.5, INK, bold=True)
        b += poly([put(0, 0), put(56, 0), put(56, -14), put(0, -14)], BLUE, 0, close=True, fill=SKY) + seg(put(0, 0), put(56, 0), BLUE, 3.4)
        rough = [(6, 3.5), (45, -1.5), (9, 33)]
        exact = [(6, 0), (46, 0), (6, 30)]
        pts = rough if stage == 0 else [(6, 0), (45, 0), (9, 33)] if stage == 1 else exact
        b += poly([put(*q) for q in pts], MUTED if stage == 0 else INK, 2.0, close=True)
        if stage >= 1:
            b += seg(put(pts[0][0], 0), put(pts[1][0], 0), GOLD, 4.4)
        if stage >= 2:
            b += ''.join(dot(put(*q), 3.4, GOLD) for q in pts) + text(put(6, 15)[0] + 10, put(6, 15)[1] + 4, 'V', 12.5, GOLD, 'middle', True)
        if stage == 3:
            b += dim(put(6, 0), put(6, 30), '30', 16, GOLD, 12.5, -1) + dim(put(6, 0), put(46, 0), '40', 20)
        b += lines(x, ground + 58, words, 12.5, MUTED, 16)
        if k:
            b += arrow([(x - 12, 100), (x - 2, 100)], MUTED)
    b += seg((16, 248), (W - 16, 248), LINE, 1)
    b += lines(16, 270, ['The blue bar is the top edge of the base, which already exists. The gold marks are the rules.', 'If the height of the foot were typed first, the tie in step 1 would say the same thing a second time,',
                         'and the solver would refuse it. Then nothing would make the rib follow the base.'], 13, INK, 19)
    return save('dip-rule-order.svg', 'The sketch of a rib gets its rules in a fixed order. First the rough drawing. Step 1 ties its foot to the top edge of the base, which already exists. Step 2 adds rules inside the sketch: ends meet and the short side is upright. Step 3 types sizes only for what is still loose: height 30 and length 40.', b, 324)


def dip_walkthrough():
    b, w, h = '', 186, 128
    rib_green = paint_by(lambda point, normal: point[..., 2] > 20.2)
    names = ['The target picture', 'The model so far', 'Stage 1: the next command', 'Stage 2: the sketch', 'The rules, in order', 'Stage 3: the preview']
    cells = [(16 + (k % 3) * 193, 14 + (k // 3) * 196) for k in range(6)]
    for (x, y), name in zip(cells, names):
        b += text(x, y + 14, name, 13, INK, bold=True) + rect(x, y + 24, w, h, PAPER, LINE, 1, 6)
    (x, y) = cells[0]
    b += tile('rib-part', x + 4, y + 28, w - 8, h - 8)[0]
    (x, y) = cells[1]
    image, place = tile('rib-base', x + 4, y + 28, w - 8, h - 8)
    b += image
    L, D, H = RIB['base'][0], 25.0, RIB['base'][2]
    edges = [((L / 2, -D, H), 1), ((L, 0, H), 2), ((L / 2, D, H), 3), ((0, 0, H), 4), ((0, -D, H / 2), 5), ((L, -D, H / 2), 6), ((L / 2, -D, 0), 7), ((L, D, H / 2), 8), ((L, 0, 0), 9)]
    for point, number in edges:
        px, py = place(point)
        b += circ((px, py), 8.5, '#fffdf6' if number != 1 else '#f6e3b0', GOLD if number == 1 else MUTED, 1.4) + text(px, py + 4.3, str(number), 12, INK, 'middle', True)
    (x, y) = cells[2]
    form = [('TYPE', 'extrude (add)'), ('SKETCH', 'yes'), ('PLANE', 'the front face'), ('REFERS TO', 'edge 1'), ('SIZE HINT', 'about 30 high'), ('DEPTH HINT', 'about 10')]
    for i, (key, value) in enumerate(form):
        b += text(x + 10, y + 46 + 18 * i, key, 12, MUTED, bold=True) + text(x + 98, y + 46 + 18 * i, value, 13, GOLD if key == 'REFERS TO' else INK, bold=key == 'REFERS TO')
    (x, y) = cells[3]
    image, place = tile('rib-base', x + 4, y + 28, w - 8, h - 8)
    foot = RIB['base'][2]
    tri = [place((RIB['x0'], -25, foot)), place((RIB['x0'] + RIB['length'], -25, foot)), place((RIB['x0'], -25, foot + RIB['height']))]
    b += image + poly(tri, GOLD, 2.6, close=True, fill='#f6e3b0', opacity=0.85)
    (x, y) = cells[4]
    rules = [('1', 'to what is there', 'the foot lies along edge 1'), ('2', 'inside the sketch', 'ends meet, one side upright'), ('3', 'sizes', 'height 30, length 40')]
    for i, (number, kind, words) in enumerate(rules):
        b += circ((x + 18, y + 46 + 33 * i), 9, '#f6e3b0', GOLD, 1.4) + text(x + 18, y + 50.5 + 33 * i, number, 12.5, INK, 'middle', True)
        b += text(x + 34, y + 44 + 33 * i, kind, 13, INK, bold=True) + text(x + 34, y + 60 + 33 * i, words, 12, MUTED)
    (x, y) = cells[5]
    b += tile('rib-part', x + 4, y + 28, w - 8, h - 8, paint=rib_green, palette=GREEN_TONE)[0] + mark(x + 20, y + h + 12, True) + text(x + 34, y + h + 12, 'ACCEPT', 13, TEAL, bold=True)
    yb = cells[3][1] + 24 + h + 30
    b += lines(16, yb, ['One step of DIP-CAD on a block with a rib. Every visible edge has a number. The new rib is green.', 'The example is made up for these notes and follows the stages of the paper.'], 13, MUTED, 18)
    yb += 18
    return save('dip-walkthrough.svg', 'One step of DIP-CAD, on a block that needs a rib. The target picture shows the block with the rib. The model so far is the block alone, with its nine visible edges numbered. In stage 1 the model answers: add by extrude, with a sketch on the front face that refers to edge 1. In stage 2 it draws a triangle on the picture. Rules are added in order: the foot lies along edge 1, then ends meet and the short side is upright, then height 30 and length 40. In stage 3 the preview shows the new rib in green and the model accepts it.', b, yb + 14)


DIP_TEST = {'id': 'dip-cad-test', 'name': 'The edit test of DIP-CAD', 'pipeline': {
    'alt': 'Three rows. The model that DIP-CAD built: every extrude depth in its recipe is multiplied by 1.1 and FreeCAD rebuilds it, which gives the edited model or a failure. The true part: every extrude depth in its recipe is multiplied by 1.1, and this edited true part is stored in the dataset. The score: did the model rebuild, and how much do the two edited solids overlap.',
    'caption': 'No model and no person makes the edit. The same fixed change is applied to both recipes, and the two results are compared.',
    'rows': [
        {'title': 'The model that DIP-CAD built', 'stages': [{'label': 'Its recipe', 'sub': 'a FreeCAD file', 'role': 'input'}, {'label': 'Every extrude depth × 1.1', 'role': 'check'},
                                                           {'label': 'FreeCAD rebuilds', 'role': 'check'}, {'label': 'Edited model', 'sub': 'or it fails to build', 'role': 'data'}]},
        {'title': 'The true part, from the dataset', 'stages': [{'label': "The true part's recipe", 'role': 'input'}, {'label': 'Every extrude depth × 1.1', 'role': 'check'},
                                                               {'label': 'Edited true part', 'sub': 'stored in the dataset as a second file', 'role': 'data'}]},
        {'title': 'The score', 'stages': [{'label': 'The two edited solids', 'role': 'data'}, {'label': 'Did the model rebuild?', 'sub': 'the share of models that do', 'role': 'output'},
                                          {'label': 'How much do the two overlap?', 'sub': 'overlap and distance', 'role': 'output'}]}]}}


def dip_edit_test():
    return pipeline(DIP_TEST)


# ---------------------------------------------------------------- the general shape of a recipe and of a B-rep, as two trees with one example
def schema_rows(rows, y, note_x, columns, row_height=31):
    """An indented tree. Each row: level, word, what it is, and one example value per column."""
    b, last_at = '', {}
    for level, word, note, values in rows:
        x = 16 + 20 * level
        width = 18 + 7.6 * len(word)
        if level:
            px, py = last_at[level - 1]
            b += poly([(px, py), (px, y + 14), (x - 2, y + 14)], MUTED, 1.2)
        fill, stroke = (('#fbf3df', GOLD) if word in ('sketch', 'plane', 'shapes', 'rules') else ('#e6f0ee', TEAL) if word in ('move', 'kind', 'numbers', 'acts on') else (PAPER, MUTED))
        b += rect(x, y, width, 27, fill, stroke, 1.4, 6) + text(x + width / 2, y + 18, word, 13.5, INK, 'middle', True)
        b += text(note_x, y + 18, note, 12.5, MUTED)
        for cx, value in zip(columns, values):
            b += text(cx, y + 18, value, 13, INK, bold=level == 1 and value.startswith('Step'))
        last_at[level] = (x + 10, y + 27)
        y += row_height
    return b, y


def general_recipe():
    rows = [(0, 'recipe', 'a list of steps, in order', ['', '']), (1, 'step', 'as many as the part needs', ['Step 1', 'Step 2']),
            (2, 'sketch', 'a flat drawing', ['', '']), (3, 'plane', 'where it is drawn', ['the ground', 'the top face']),
            (3, 'shapes', 'loops of lines, arcs, circles', ['rectangle 60 × 40', 'circle, radius 8']), (3, 'rules', 'optional: relations and sizes', ['none', 'none']),
            (2, 'move', 'what happens to the drawing', ['', '']), (3, 'kind', 'extrude, revolve, fillet, ...', ['extrude', 'cut']),
            (3, 'numbers', 'depth, angle, radius', ['10', 'through']), (3, 'acts on', 'a sketch, or faces and edges', ['the rectangle', 'the circle'])]
    b = text(16, 26, 'The general shape', 14.5, INK, bold=True) + text(368, 26, 'One example: a plate with a hole', 14.5, INK, bold=True)
    tree, y = schema_rows(rows, 40, 172, (368, 482))
    b += tree + seg((358, 34), (358, y), LINE, 1)
    b += tile('plate-solid', 362, y + 6, 108, 70)[0] + tile('plate', 476, y + 6, 108, 70)[0]
    b += text(416, y + 92, 'after step 1', 12.5, MUTED, 'middle') + text(530, y + 92, 'after step 2', 12.5, MUTED, 'middle')
    b += lines(16, y + 28, ['A recipe is a list of instructions.', 'It is not a solid. A CAD kernel must', 'run it to get the solid.'], 13, INK, 18)
    title = 'The general shape of a recipe, as a tree. ' + ' '.join(f'{word}: {note}.' for _, word, note, _ in rows) + ' Example, a plate with a hole. Step 1: on the ground, a rectangle 60 by 40, extrude 10. Step 2: on the top face, a circle of radius 8, cut through.'
    return save('general-recipe.svg', title, b, y + 104), {'rows': [[level, word, note] for level, word, note, _ in rows]}


def general_brep():
    import json
    counts = json.loads((OUT / 'examples.json').read_text())['plate_brep']['counts']
    faces, edges, corners = counts['faces'], counts['edges'], counts['corners']
    rows = [(0, 'solid', 'one closed skin', [f'{faces} faces, {edges} edges, {corners} corners']), (1, 'face', 'one smooth piece of the skin', ['the top face (gold)']),
            (2, 'surface', 'the endless sheet it lies on', ['the plane z = 10']), (2, 'loop', 'a ring of edges where it stops', ['2: the outline, the hole rim']),
            (3, 'edge', 'shared with one neighbor face', ['front edge: also on the front face']), (4, 'curve', 'the endless line it lies on', ['a straight line along x']),
            (4, 'corners', 'its two end points', ['(−30, −20, 10), (30, −20, 10)'])]
    b = text(16, 26, 'The general shape', 14.5, INK, bold=True) + text(376, 26, 'One example: the same plate', 14.5, INK, bold=True)
    tree, y = schema_rows(rows, 40, 186, (376,))
    b += tree + seg((366, 34), (366, y), LINE, 1)
    top = paint_by(lambda point, normal: normal[..., 2] > 0.9)
    image, place = tile('plate', 376, y + 4, 208, 110, paint=top, palette=TWO_TONE)
    front = [place((-30, -20, 10)), place((30, -20, 10))]
    b += image + seg(front[0], front[1], RED, 3.4) + ''.join(dot(q, 4, RED) for q in front)
    b += lines(16, y + 30, ['A B-rep is the finished solid itself:', 'every face, every edge, every corner,', 'each with its exact equation.', 'It has no steps and no history.'], 13, INK, 18)
    b += text(480, y + 126, 'red: one edge and its two corners', 12.5, RED, 'middle')
    title = 'The general shape of a B-rep, as a tree. ' + ' '.join(f'{word}: {note}.' for _, word, note, _ in rows) + f' Example, the plate with a hole: {faces} faces, {edges} edges, {corners} corners. Its top face lies on the plane z = 10 and has two loops, the outline and the rim of the hole.'
    return save('general-brep.svg', title, b, y + 138), {'faces': faces, 'edges': edges, 'corners': corners}


# ---------------------------------------------------------------- a slider that can be dragged on the page
def slider_demo():
    """An HTML figure with a real slider and the flange drawn in 3D. Written next to the pictures and placed on the page by the assembler.

    The flange is drawn from the same viewpoint as the shaded solids. A flat circle turns into an ellipse, so the page only has to
    change the two radii of each hole when the knob moves. Everything else is worked out here."""
    facts, f, s = slider_facts(), FLANGE, 4.0
    stop = math.floor(facts['stop'] * 10) / 10
    ring = lambda radius, z: view(np.array([[radius * math.cos(t), radius * math.sin(t), z] for t in np.linspace(0, 2 * math.pi, 721)]), s, (0, 0))[0]
    unit = ring(1.0, 0.0)
    squash = float((unit[:, 1].max() - unit[:, 1].min()) / (unit[:, 0].max() - unit[:, 0].min()))        # height of the ellipse of a flat circle, over its width
    drop = float(view(np.array([[0.0, 0.0, 0.0]]), s, (0, 0))[0][0, 1] - view(np.array([[0.0, 0.0, f['height']]]), s, (0, 0))[0][0, 1])   # how far down the bottom face sits on the page
    rx, ry = f['outer_radius'] * s, f['outer_radius'] * s * squash
    width, height = 2 * rx + 20, 2 * ry + drop + 20
    cx, top = width / 2, 10 + ry
    spot = lambda x, y: tuple(float(v) for v in view(np.array([[x, y, f['height']]]), s, (cx, top))[0][0] - view(np.array([[0.0, 0.0, f['height']]]), s, (0, 0))[0][0])
    side, wall = 'url(#cad-slider-side)', 'url(#cad-slider-wall)'
    shades = ('<defs><linearGradient id="cad-slider-side" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#c6d4df"/><stop offset="1" stop-color="#8fa5b9"/></linearGradient>'
              '<linearGradient id="cad-slider-wall" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#5f778e"/><stop offset="1" stop-color="#b4c5d3"/></linearGradient></defs>')
    body = (f'<ellipse cx="{cx:.1f}" cy="{top + drop:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{side}"/><rect x="{cx - rx:.1f}" y="{top:.1f}" width="{2 * rx:.1f}" height="{drop:.1f}" fill="{side}"/>'
            f'<path d="M{cx - rx:.1f},{top:.1f} V{top + drop:.1f} A{rx:.1f} {ry:.1f} 0 0 0 {cx + rx:.1f},{top + drop:.1f} V{top:.1f}" fill="none" stroke="{BLUE}" stroke-width="2"/>'
            f'<ellipse cx="{cx:.1f}" cy="{top:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{SKY}" stroke="{BLUE}" stroke-width="2"/>')

    def hole(name, x, y, radius, mark):
        px, py = spot(x, y)
        a, b_ = radius * s, radius * s * squash
        return (f'<clipPath id="cad-slider-{name}"><ellipse {mark} cx="{px:.2f}" cy="{py:.2f}" rx="{a:.2f}" ry="{b_:.2f}"/></clipPath>'
                f'<ellipse {mark} data-o="1" cx="{px:.2f}" cy="{py:.2f}" rx="{a:.2f}" ry="{b_:.2f}" fill="{wall}" stroke="{BLUE}" stroke-width="2"/>'
                f'<ellipse {mark} cx="{px:.2f}" cy="{py + drop:.2f}" rx="{a:.2f}" ry="{b_:.2f}" fill="{PAPER}" clip-path="url(#cad-slider-{name})"/>')

    centres = [(f['circle_radius'] * math.cos(2 * math.pi * (k + 0.5) / f['holes']), f['circle_radius'] * math.sin(2 * math.pi * (k + 0.5) / f['holes'])) for k in range(f['holes'])]
    centres.sort(key=lambda c: -spot(*c)[1])                       # the hole nearest to the viewer is number 0: it is the one that moves alone
    holes = hole('bore', 0.0, 0.0, f['bore_radius'], '') + ''.join(hole(str(k), x, y, f['hole_radius'], f'data-h="{k}"') for k, (x, y) in enumerate(centres))
    notes = {'stop': f"Stopped at {stop:.1f}. At {facts['stop']:.2f} the holes would touch each other, so the kernel cuts the range there.",
             'linked': 'Linked: one number drives all eight holes.', 'free': f"Not linked: only one hole follows the slider. The other seven keep their own {facts['today']:.1f}."}
    handler = ("var f=this,k=f.querySelector('[type=checkbox]').checked,v=+f.querySelector('[type=range]').value,r=k?Math.min(v," + f'{stop}' + "):v;"
               "f.querySelectorAll('[data-h]').forEach(function(e){var q=(k||e.getAttribute('data-h')=='0')?r:" + f"{facts['today']}" + ";"
               "e.setAttribute('rx',(q*" + f'{s}' + ").toFixed(2));e.setAttribute('ry',(q*" + f'{s * squash:.5f}' + ").toFixed(2));"
               "if(e.hasAttribute('data-o'))e.setAttribute('stroke',(k?r!=v:false)?'" + RED + "':'" + BLUE + "')});"
               "f.querySelector('output').textContent=r.toFixed(1);"
               "f.querySelector('.cad-slider-note').textContent=k?(r!=v?'" + notes['stop'] + "':'" + notes['linked'] + "'):'" + notes['free'] + "';")
    assert '<' not in handler and '>' not in handler and '"' not in handler
    html = f'''<figure class="equation-figure cad-slider-demo">
    <div class="cad-slider-stage" oninput="{handler}">
      <svg viewBox="0 0 {width:.0f} {height:.0f}" width="{width:.0f}" height="{height:.0f}" role="img" aria-label="A round flange with eight holes, drawn in 3D. The radius of the holes follows the slider next to it.">
        {shades}{body}{holes}
      </svg>
      <div class="cad-slider-controls">
        <label class="cad-slider-row"><span>Hole radius: <output>{facts['today']:.1f}</output> mm</span>
          <input type="range" min="{facts['low']:.1f}" max="{facts['high']:.1f}" step="0.1" value="{facts['today']:.1f}" aria-label="Hole radius, from {facts['low']:.1f} to {facts['high']:.1f}"></label>
        <label class="cad-slider-check"><input type="checkbox" checked> <span>All eight holes follow this one slider (they are linked)</span></label>
        <p class="cad-slider-note no-autolink" aria-live="polite">Drag the knob. The part is drawn again at every value.</p>
      </div>
    </div>
    <figcaption>Try it. The knob is connected to one size of the part, the radius of the holes. Untick the box to see what a missing link does.</figcaption>
  </figure>
'''
    (OUT / 'slider-demo.html').write_text(html)
    return {'file': 'slider-demo.html', 'stop': stop, 'drawn_in_3d': True, 'holes': f['holes']}


FIGURES = [sliders, static_in_out, rocker_example, equal_rule, three_pictures, static_walkthrough, pr_cad_turns, script_steps, named_faces, name_vs_coordinate, llm4cad_experiments, cad_refiner_tree, cad_refiner_inside, recipe_table, cad_refiner_fails,
           brep_tokens, writing_task, brepcoder_phase2, sketch_layers, histcad_edit, rules_dictionary, more_moves, move_names, kernel_layers, open_problems_map, relicad_pin, dip_rib, dip_rule_order, dip_walkthrough, dip_edit_test, general_recipe, general_brep]
