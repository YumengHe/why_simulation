#!/usr/bin/env python3
"""Build the worked examples for the CAD papers page with a real CAD kernel.

Requires CadQuery (pip install cadquery). Everything here is a small teaching
solid, not a part of the shared cabinet:

- the plate with one hole that the page uses as its running example, built
  from the same three CadQuery lines the page prints;
- "who touches whom" tables for a cube and a can (how many edges two faces share);
- one plate with two holes built from a linked recipe and from a typed recipe,
  before and after one number is changed;
- the same plate with a hole built as one cut and as forty stacked slices;
- that plate saved as a STEP file, and the lines of the file that hold the wall of its hole;
- the plate after each step of its recipe;
- three solids built with sketch and extrude only, and four that need another move,
  plus a chamfered block and a hollow box for the figure that names every move;
- the short script of the LLM4CAD-Editor section (scripts/cad_script_example.py), run one line at a time;
- the plate written the way each recipe paper writes it: as dense text on a 64-step grid
  (and read back from that text), as plain code, with a word-pointer (a sentence that
  means the two rims of the hole, which are then rounded), and one move per round.

The numbers and edge samples are written to book/assets/cad-papers/examples.json.
draw_cad_papers.py (NumPy only) reads that file to draw the figures.
"""
from pathlib import Path
import json, re
from collections import Counter
import cadquery as cq
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.TopoDS import TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE

OUT = Path(__file__).resolve().parents[1] / 'book/assets/cad-papers'

# The running example: a plate with one hole.
PLATE = {'length': 60.0, 'width': 40.0, 'thickness': 10.0, 'hole_radius': 8.0}
PLATE_RECIPE = [
    'r = cq.Workplane("XY").rect(60, 40).extrude(10)',
    'r = r.faces(">Z").workplane().circle(8).cutThruAll()',
]
# A plate with two holes, for the linked and the typed recipe.
TWO_HOLES = {'length': 80.0, 'width': 40.0, 'thickness': 8.0, 'hole_x': 20.0, 'radius_before': 4.0, 'radius_after': 6.0}
SLICES = 10        # the clumsy recipe: the same plate stacked from this many ring-shaped slices
# Solids for the "sketch-and-extrude only" figure. Each one is built by running exactly these lines.
MOVE_EXAMPLES = [
    {'id': 'plate', 'name': 'Plate with a hole', 'group': 'can', 'move': 'sketch + extrude', 'code': PLATE_RECIPE},
    {'id': 'bracket', 'name': 'L-shaped bracket', 'group': 'can', 'move': 'sketch + extrude',
     'code': ['r = cq.Workplane("XZ").polyline([(0, 0), (50, 0), (50, 10), (10, 10), (10, 40), (0, 40)]).close().extrude(30)']},
    {'id': 'boss', 'name': 'Block with a round post', 'group': 'can', 'move': 'sketch + extrude',
     'code': ['r = cq.Workplane("XY").rect(50, 50).extrude(10)', 'r = r.faces(">Z").workplane().circle(15).extrude(25)']},
    {'id': 'ball', 'name': 'Ball', 'group': 'cannot', 'move': 'revolve',
     'code': ['r = cq.Workplane("XZ").moveTo(0, -22).threePointArc((22, 0), (0, 22)).close().revolve(360, (0, 0, 0), (0, 1, 0))']},
    {'id': 'rounded', 'name': 'Rounded edges', 'group': 'cannot', 'move': 'fillet',
     'code': ['r = cq.Workplane("XY").rect(50, 36).extrude(24).edges().fillet(6)']},
    {'id': 'pipe', 'name': 'Bent pipe', 'group': 'cannot', 'move': 'sweep',
     'code': ['path = cq.Workplane("XZ").moveTo(0, 0).threePointArc((11.716, 28.284), (40, 40))', 'r = cq.Workplane("XY").circle(8).sweep(path)']},
    {'id': 'loft', 'name': 'Free curved skin', 'group': 'cannot', 'move': 'loft',
     'code': ['r = cq.Workplane("XY").rect(44, 44).workplane(offset=40).circle(14).loft()']},
    # two more moves, used only in the figure that shows every move by name
    {'id': 'chamfer', 'name': 'Slanted edges', 'group': 'named', 'move': 'chamfer',
     'code': ['r = cq.Workplane("XY").rect(50, 36).extrude(24).edges(">Z").chamfer(6)']},
    {'id': 'shell', 'name': 'Hollow box', 'group': 'named', 'move': 'shell',
     'code': ['r = cq.Workplane("XY").rect(50, 36).extrude(24).faces(">Z").shell(-4)']},
]


def r3(values):
    return [round(float(v), 3) + 0.0 for v in values]


def is_seam(edge, shape):
    explorer = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
    while explorer.More():
        if BRep_Tool.IsClosed_s(edge.wrapped, TopoDS.Face_s(explorer.Current())):
            return True
        explorer.Next()
    return False


def stored_geometry(shape, samples=40):
    edges = []
    for e in shape.Edges():
        if BRep_Tool.Degenerated_s(e.wrapped):
            continue
        points = [e.positionAt(i / samples) for i in range(samples + 1)]
        edges.append({'kind': 'seam' if is_seam(e, shape) else 'boundary', 'type': e.geomType(),
                      'points': [r3([q.x, q.y, q.z]) for q in points]})
    return edges


def face_types(shape):
    counts = {}
    for f in shape.Faces():
        counts[f.geomType()] = counts.get(f.geomType(), 0) + 1
    return counts


def summary(shape):
    edges = [e for e in shape.Edges() if not BRep_Tool.Degenerated_s(e.wrapped)]
    seams = [e for e in edges if is_seam(e, shape)]
    return {'faces': len(shape.Faces()), 'face_types': face_types(shape), 'edges_stored': len(edges), 'seam_edges': len(seams),
            'real_edges': len(edges) - len(seams), 'points_stored': len(shape.Vertices()),
            'volume_mm3': round(shape.Volume(), 3), 'is_valid': bool(shape.isValid())}


def touching_table(shape, names):
    """names maps each face (by index) to a label. Entry [i][j] = number of edges faces i and j share."""
    faces = shape.Faces()
    labels = [names(f) for f in faces]
    table = [[0] * len(faces) for _ in faces]
    for i, a in enumerate(faces):
        for j, b in enumerate(faces):
            if i >= j:
                continue
            shared = sum(1 for ea in a.Edges() for eb in b.Edges() if ea.isSame(eb) and not BRep_Tool.Degenerated_s(ea.wrapped))
            table[i][j] = table[j][i] = shared
    return labels, table


def cube_name(face):
    n = face.normalAt()
    for axis, plus, minus in ((n.z, 'Top', 'Bottom'), (n.y, 'Back', 'Front'), (n.x, 'Right', 'Left')):
        if abs(axis) > 0.5:
            return plus if axis > 0 else minus


def can_name(face):
    if face.geomType() == 'CYLINDER':
        return 'Wall'
    return 'Top lid' if face.Center().z > 1 else 'Bottom lid'


def ordered(labels, table, order):
    index = [labels.index(name) for name in order]
    return {'faces': order, 'shared_edges': [[table[i][j] for j in index] for i in index]}


def two_hole_plate(r_left, r_right):
    p = TWO_HOLES
    plate = cq.Workplane('XY').rect(p['length'], p['width']).extrude(p['thickness'])
    plate = plate.faces('>Z').workplane().pushPoints([(-p['hole_x'], 0)]).circle(r_left).cutThruAll()
    plate = plate.faces('>Z').workplane().pushPoints([(p['hole_x'], 0)]).circle(r_right).cutThruAll()
    return plate.val()


def hole_radii(shape):
    """Radius of every cylinder face, read back from the kernel, ordered left to right."""
    holes = []
    for f in shape.Faces():
        if f.geomType() == 'CYLINDER':
            cyl = BRepAdaptor_Surface(f.wrapped).Cylinder()
            holes.append((round(cyl.Location().X(), 3), round(cyl.Radius(), 3)))
    return [radius for _, radius in sorted(set(holes))]


# ---- the plate written as dense text (FlexCAD, CADFusion, CAD-Editor) ----
# Those papers keep 6 bits per number: every number is a step from 0 to 63.
GRID_BITS = 6
GRID_MAX = 2 ** GRID_BITS - 1
RANGE = {'sketch': (-1.0, 1.0), 'height': (-1.0, 1.0), 'origin': (-1.0, 1.0), 'scale': (0.0, 1.4), 'centre': (-0.9, 0.9)}
END_WORD = {'FlexCAD': '<extrusion_end>', 'CADFusion': '<extrude_end>', 'CAD-Editor': '<extrude_end>'}
# ---- the plate with a word-pointer (FutureCAD) ----
POINTER_SENTENCE = 'All circular holes on the surface.'      # the sentence of the example in the FutureCAD paper
RIM_FILLET = 3.0


def to_grid(value, kind):
    """Put a number on the grid the way the papers' data code does: stretch the range to 0..63, then cut off the fraction."""
    low, high = RANGE[kind]
    return int(min(max((value - low) * GRID_MAX / (high - low), 0.0), GRID_MAX) + 1e-9)


def from_grid(step, kind):
    low, high = RANGE[kind]
    return step * (high - low) / GRID_MAX + low


def dense_sketch(points):
    """Centre the sketch, shrink it until half of its box diagonal is 1, and put its points on the grid."""
    xs, ys = [q[0] for q in points], [q[1] for q in points]
    centre = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2]
    scale = 0.5 * ((max(xs) - min(xs)) ** 2 + (max(ys) - min(ys)) ** 2) ** 0.5
    grid = [[to_grid((q[k] - centre[k]) / scale, 'sketch') for k in (0, 1)] for q in points]
    return grid, scale, centre


def dense_extrude(operation, bottom, top, scale, centre):
    """The 17 numbers after a sketch: two heights, the plane's origin, the plane's three axes, the sketch size, the sketch centre."""
    fields = [
        {'name': 'heights', 'numbers': [to_grid(bottom, 'height'), to_grid(top, 'height')]},
        {'name': 'origin', 'numbers': [to_grid(0.0, 'origin')] * 3},
        {'name': 'axes', 'numbers': [1, 0, 0, 0, 1, 0, 0, 0, 1]},
        {'name': 'scale', 'numbers': [to_grid(scale, 'scale')]},
        {'name': 'centre', 'numbers': [to_grid(c, 'centre') for c in centre]},
    ]
    numbers = [n for field in fields for n in field['numbers']]
    return {'operation': operation, 'fields': fields, 'text': operation + ',' + ','.join(str(n) for n in numbers) + ' <extrude_end>'}


def read_dense(text, unit):
    """Read the sizes back out of the dense text alone, with the papers' own formulas."""
    out = {}
    for sketch, operation, numbers in re.findall(r'(.*?)<sketch_end> (add|cut),([-0-9,]+) <extrude_end>', text):
        n = [int(v) for v in numbers.split(',')]
        scale = from_grid(n[14], 'scale')
        height = (from_grid(n[1], 'height') - from_grid(n[0], 'height')) * unit
        circle = re.search(r'circle,([0-9,]+)', sketch)
        if circle:
            c = [from_grid(int(v), 'sketch') for v in circle.group(1).split(',')]
            top, bottom, right, left = (c[0], c[1]), (c[2], c[3]), (c[4], c[5]), (c[6], c[7])
            radius = (abs(top[1] - bottom[1]) + abs(right[0] - left[0])) / 4
            out['hole_radius'] = radius * scale * unit
        else:
            corners = [[from_grid(int(v), 'sketch') for v in pair] for pair in re.findall(r'line,(\d+),(\d+)', sketch)]
            out['length'] = (max(c[0] for c in corners) - min(c[0] for c in corners)) * scale * unit
            out['width'] = (max(c[1] for c in corners) - min(c[1] for c in corners)) * scale * unit
            out['thickness'] = height
    return out


def recipe_formats(plate):
    p = PLATE
    unit = max(p['length'], p['width'], p['thickness']) / 2          # the part is shrunk until its longest side is 2 units
    half_l, half_w, radius = p['length'] / 2 / unit, p['width'] / 2 / unit, p['hole_radius'] / unit
    corners = [(-half_l, -half_w), (half_l, -half_w), (half_l, half_w), (-half_l, half_w)]
    circle = [(0.0, radius), (0.0, -radius), (radius, 0.0), (-radius, 0.0)]            # top, bottom, right, left
    rect_grid, rect_scale, rect_centre = dense_sketch(corners)
    circle_grid, circle_scale, circle_centre = dense_sketch(circle)
    closing = ' <loop_end> <face_end> <sketch_end>'
    sketch_1 = ' '.join(f'line,{x},{y} <curve_end>' for x, y in rect_grid) + closing
    sketch_2 = 'circle,' + ','.join(f'{x},{y}' for x, y in circle_grid) + ' <curve_end>' + closing
    extrude_1 = dense_extrude('add', 0.0, p['thickness'] / unit, rect_scale, rect_centre)
    extrude_2 = dense_extrude('cut', 0.0, p['thickness'] / unit, circle_scale, circle_centre)
    text = ' '.join([sketch_1, extrude_1['text'], sketch_2, extrude_2['text']])
    back = read_dense(text, unit)
    rebuilt = (cq.Workplane('XY').rect(back['length'], back['width']).extrude(back['thickness'])
               .faces('>Z').workplane().circle(back['hole_radius']).cutThruAll().val())

    # The word-pointer: CadQuery cannot run a sentence, so this script picks the edges the sentence means.
    # A hole meets a flat face in a circle-shaped edge, its rim. Those rims are the edges the sentence means.
    rims = [e for e in plate.Edges() if e.geomType() == 'CIRCLE']
    rounded = plate.fillet(RIM_FILLET, rims)
    pointer_line = f'r = r.filletQ(cq.Query("{POINTER_SENTENCE}"), radius={RIM_FILLET:g})'

    steps = recipe_steps()
    return {
        'unit_mm': unit, 'grid_steps': GRID_MAX + 1,
        'dense': {
            'text': text,
            'parts': [
                {'kind': 'sketch', 'what': 'the rectangle', 'text': sketch_1, 'points': rect_grid},
                {'kind': 'extrude', 'what': 'pull it up', **extrude_1},
                {'kind': 'sketch', 'what': 'the circle', 'text': sketch_2, 'points': circle_grid},
                {'kind': 'extrude', 'what': 'cut it out', **extrude_2},
            ],
            'end_word': END_WORD,
            'numbers': len(re.findall(r'-?\d+', text)), 'end_markers': len(re.findall(r'<[a-z_]+>', text)),
            'true_mm': {'length': p['length'], 'width': p['width'], 'thickness': p['thickness'], 'hole_radius': p['hole_radius']},
            'read_back_mm': {k: round(v, 4) for k, v in back.items()},
            'read_back_volume_mm3': round(rebuilt.Volume(), 3),
        },
        'code': {'lines': PLATE_RECIPE},
        'pointer': {
            'lines': PLATE_RECIPE + [pointer_line], 'sentence': POINTER_SENTENCE, 'radius': RIM_FILLET,
            'edges_in_solid': summary(plate)['real_edges'], 'edges_picked': len(rims),
            'picked': sorted(({'kind': e.geomType(), 'height': round(e.Center().z, 3), 'radius': round(e.radius(), 3)} for e in rims), key=lambda r: r['height']),
            'faces_before': len(plate.Faces()), 'faces_after': len(rounded.Faces()), 'face_types': face_types(rounded),
            'volume_mm3': round(rounded.Volume(), 3), 'is_valid': bool(rounded.isValid()),
        },
        'rounds': [{'round': k + 1, 'line': line, 'faces': steps[2 * k + 1]['solid']['faces']} for k, line in enumerate(PLATE_RECIPE)],
    }


def run(lines):
    scope = {'cq': cq}
    for line in lines:
        exec(line, scope)
    return scope['r'].val()


def move_examples():
    out = []
    for item in MOVE_EXAMPLES:
        solid = run(item['code'])
        box = solid.BoundingBox()
        out.append({**item, 'face_types': face_types(solid), 'faces': len(solid.Faces()), 'volume_mm3': round(solid.Volume(), 3), 'is_valid': bool(solid.isValid()),
                    'bounding_box': [r3([box.xmin, box.ymin, box.zmin]), r3([box.xmax, box.ymax, box.zmax])]})
    return out


def recipe_steps():
    """The plate after each line of its recipe: a sketch adds no solid, an extrude or a cut changes it."""
    after_extrude = run([PLATE_RECIPE[0]])
    after_cut = run(PLATE_RECIPE)
    describe = lambda s: {'faces': len(s.Faces()), 'face_types': face_types(s), 'volume_mm3': round(s.Volume(), 3)}
    return [
        {'step': 'sketch', 'friendly': f"rectangle {PLATE['length']:g} × {PLATE['width']:g}", 'call': f".rect({PLATE['length']:g}, {PLATE['width']:g})", 'solid': None},
        {'step': 'extrude', 'friendly': f"up {PLATE['thickness']:g}", 'call': f".extrude({PLATE['thickness']:g})", 'solid': describe(after_extrude)},
        {'step': 'sketch', 'friendly': f"circle, radius {PLATE['hole_radius']:g}", 'call': f".circle({PLATE['hole_radius']:g})", 'solid': describe(after_extrude)},
        {'step': 'extrude', 'friendly': 'cut through', 'call': '.cutThruAll()', 'solid': describe(after_cut)},
    ]


def step_summary(path):
    """Read a STEP file back as text: how many numbered lines it has, and the chain of lines that holds the hole wall."""
    body = path.read_text().split('DATA;', 1)[1]
    entries = {int(m.group(1)): ' '.join(m.group(2).split()) for m in re.finditer(r'#(\d+)\s*=\s*(.*?);', body, re.S)}
    refs = lambda k: [int(n) for n in re.findall(r'#(\d+)', entries[k])]
    surface = next(k for k, v in sorted(entries.items()) if v.startswith('CYLINDRICAL_SURFACE'))
    face = next(k for k, v in sorted(entries.items()) if v.startswith('ADVANCED_FACE') and surface in refs(k))
    placement = refs(surface)[0]
    point, axis = refs(placement)[:2]
    kinds = {}
    for v in entries.values():
        match = re.match(r'[A-Z_0-9]+', v)
        name = match.group() if match else 'COMPLEX_ENTITY'      # a few lines combine several entities in brackets
        kinds[name] = kinds.get(name, 0) + 1
    chain = (('face', face), ('surface', surface), ('placement', placement), ('point', point), ('axis', axis))
    return {'file': path.name, 'entity_count': len(entries),
            'entity_kinds': {k: kinds.get(k, 0) for k in ('ADVANCED_FACE', 'PLANE', 'CYLINDRICAL_SURFACE', 'EDGE_CURVE', 'VERTEX_POINT')},
            'hole_wall': [{'role': role, 'number': n, 'line': f'#{n} = {entries[n]};'} for role, n in chain]}


# ---- the general shape of a recipe: three parts, each as a short list of steps ----
RECIPE_SHAPES = [   # each step is a sketch (a flat drawing) or a move (what to do with it); the numbers must be the ones in the code
    {'id': 'plate', 'name': 'Plate with a hole', 'steps': [
        ('sketch', 'rectangle 60 × 40, on the ground'), ('move', 'extrude: pull it up 10'),
        ('sketch', 'circle, radius 8, on the top face'), ('move', 'extrude: cut it through')]},
    {'id': 'ball', 'name': 'Ball', 'steps': [
        ('sketch', 'half circle, radius 22, on a wall plane'), ('move', 'revolve: spin it 360° around its flat side')]},
    {'id': 'rounded', 'name': 'Block with round edges', 'steps': [
        ('sketch', 'rectangle 50 × 36, on the ground'), ('move', 'extrude: pull it up 24'), ('move', 'fillet: round all edges, radius 6')]},
]


def recipe_shapes():
    codes = {item['id']: ' '.join(item['code']) for item in MOVE_EXAMPLES}
    out = []
    for part in RECIPE_SHAPES:
        solid = run(next(item['code'] for item in MOVE_EXAMPLES if item['id'] == part['id']))
        numbers = [n for _, text in part['steps'] for n in re.findall(r'\d+', text)]
        for n in numbers:                                       # every number in the friendly steps is in the code that built the solid
            assert re.search(rf'(?<![\d.]){n}(?![\d.])', codes[part['id']]), (part['id'], n)
        out.append({'id': part['id'], 'name': part['name'], 'steps': [{'kind': kind, 'text': text} for kind, text in part['steps']],
                    'numbers': len(numbers), 'faces': len(solid.Faces()), 'volume_mm3': round(solid.Volume(), 3)})
    return out


# ---- the general shape of a B-rep: the plate as three lists that point at each other ----
def plate_face_name(face):
    if face.geomType() == 'CYLINDER':
        return 'hole wall'
    n = face.normalAt()
    for axis, plus, minus in ((n.z, 'top', 'bottom'), (n.y, 'back', 'front'), (n.x, 'right', 'left')):
        if abs(axis) > 0.5:
            return plus if axis > 0 else minus


def plate_brep(plate):
    p = PLATE
    faces = []
    for face in plate.Faces():
        name = plate_face_name(face)
        real = [e for e in face.Edges() if not (face.geomType() == 'CYLINDER' and e.geomType() == 'LINE')]      # leave out the seam of the hole wall
        if face.geomType() == 'CYLINDER':
            says = f"radius {p['hole_radius']:g}, axis straight up through the middle"
        else:
            c = face.Center()
            axis, value = {'top': ('z', c.z), 'bottom': ('z', c.z), 'front': ('y', c.y), 'back': ('y', c.y), 'left': ('x', c.x), 'right': ('x', c.x)}[name]
            says = f'{axis} = {value:g}'
        faces.append({'name': name, 'kind': face.geomType(), 'says': says, 'border_edges': len(real),
                      'border_kinds': dict(Counter(e.geomType() for e in real))})
    order = ['top', 'front', 'right', 'hole wall', 'bottom', 'back', 'left']
    faces.sort(key=lambda f: order.index(f['name']))
    edges = []
    for edge in plate.Edges():
        owners = sorted((plate_face_name(f) for f in plate.Faces() if any(edge.isSame(e) for e in f.Edges())), key=order.index)
        if len(set(owners)) < 2:
            continue                                            # the seam: it lies inside one face and is not a border between two
        record = {'kind': edge.geomType(), 'faces': owners}
        if edge.geomType() == 'CIRCLE':
            record.update({'radius': round(edge.radius(), 3), 'height': round(edge.Center().z, 3)})
        else:
            record.update({'from': r3(edge.startPoint().toTuple()), 'to': r3(edge.endPoint().toTuple())})
        edges.append(record)
    corners = sorted({tuple(r3(v.toTuple())) for e in plate.Edges() if e.geomType() == 'LINE' for v in e.Vertices()
                      if abs(abs(v.X) - p['length'] / 2) < 1e-6 and abs(abs(v.Y) - p['width'] / 2) < 1e-6})
    meet = {c: sum(1 for e in edges if e['kind'] == 'LINE' and (tuple(e['from']) == c or tuple(e['to']) == c)) for c in corners}
    return {'faces': faces, 'edges': edges, 'corners': [{'at': list(c), 'edges_ending_here': meet[c]} for c in corners],
            'every_edge_joins_two_faces': all(len(e['faces']) == 2 for e in edges),
            'counts': {'faces': len(faces), 'edges': len(edges), 'corners': len(corners)}}


# ---- a pyramid, built face by face: a shape that is easy as a B-rep and awkward as sketch-and-extrude ----
PYRAMID = {'base': 44.0, 'height': 36.0}


def pyramid_example():
    half, top = PYRAMID['base'] / 2, PYRAMID['height']
    base = [(-half, -half, 0), (half, -half, 0), (half, half, 0), (-half, half, 0)]
    apex = (0, 0, top)
    loops = [base[::-1]] + [[base[k], base[(k + 1) % 4], apex] for k in range(4)]
    faces = [cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*q) for q in loop], close=True)) for loop in loops]
    solid = cq.Solid.makeSolid(cq.Shell.makeShell(faces))
    box = solid.BoundingBox()
    return {'id': 'pyramid', 'name': 'Pyramid', 'group': 'shape', 'move': 'built face by face',
            'code': ['five flat faces: a square base 44 × 44 and four leaning triangles that meet at height 36'],
            'face_types': face_types(solid), 'faces': len(solid.Faces()), 'volume_mm3': round(abs(solid.Volume()), 3), 'is_valid': bool(solid.isValid()),
            'bounding_box': [r3([box.xmin, box.ymin, box.zmin]), r3([box.xmax, box.ymax, box.zmax])]}


# ---- the order in which AutoBrep writes a cube: in ripples outward from the bottom face ----
def autobrep_order(cube, given=()):
    faces = cube.Faces()
    names = [cube_name(f) for f in faces]
    boxes = {}
    for name, face in zip(names, faces):
        b = face.BoundingBox()
        boxes[name] = r3([b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax])
    touches = {a: [b for b, fb in zip(names, faces) if b != a and any(ea.isSame(eb) for ea in fa.Edges() for eb in fb.Edges())] for a, fa in zip(names, faces)}
    start = min(names, key=lambda n: (boxes[n][2] + boxes[n][5], boxes[n]))          # the lowest face: the bottom
    first = list(given) or [start]                                                   # faces given by the user are written first, as ripple 0
    level, seen, order, frontier = {name: 0 for name in first}, list(first), [], list(first)
    while frontier:
        nxt = []
        for name in frontier:
            for other in touches[name]:
                if other not in level:
                    level[other] = level[name] + 1
                    nxt.append(other)
        frontier = sorted(set(nxt), key=lambda n: boxes[n])                          # inside one ripple: sorted by where the face's box is
        seen += frontier
    for name in seen:                                                                # an edge is written once, right after the second of its two faces
        earlier = [other for other in seen[:seen.index(name)] if other in touches[name]]
        order.append({'face': name, 'ripple': level[name], 'box': boxes[name], 'edges_to': earlier, 'given': name in given,
                      'open_edges': len([other for other in touches[name] if other not in given]) if name in given else 0})
    tokens = {'face': 10, 'edge': 9}
    return {'start': start, 'order': order, 'ripples': max(level.values()) + 1, 'edges_written': sum(len(o['edges_to']) for o in order),
            'tokens_per_face': tokens['face'], 'tokens_per_edge': tokens['edge'],
            'tokens_total': tokens['face'] * len(order) + tokens['edge'] * sum(len(o['edges_to']) for o in order)}


def script_example():
    """The script that the LLM4CAD-Editor section prints (scripts/cad_script_example.py), run one line at a time.

    Every entry is what the kernel holds after that line, so the figure of the script shows states that were really computed."""
    import ast
    source = (Path(__file__).resolve().parent / 'cad_script_example.py').read_text()
    lines, note = [], ''
    for raw in source.split('part = (')[1].split('\n)')[0].splitlines():
        if raw.strip().startswith('#'):
            note = raw.strip()[1:].strip()
        elif raw.strip():
            lines.append({'code': raw.strip(), 'note': note})
    chain = [line['code'] for line in lines]
    calls = {node.func.attr: [ast.literal_eval(arg) for arg in node.args]
             for node in ast.walk(ast.parse(''.join(chain), mode='eval')) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)}
    run = lambda count, more='': eval(''.join(chain[:count]) + more, {'cq': cq})
    box = lambda shape: r3([getattr(shape.BoundingBox(), k) for k in ('xmin', 'ymin', 'zmin', 'xmax', 'ymax', 'zmax')])
    plane = run(1).plane
    to_world = lambda q: r3(plane.toWorldCoords(tuple(q)).toTuple())
    points = [list(q) for q in calls['polyline'][0]]
    wire = run(2).ctx.pendingWires[0]
    wire_corners = sorted(r3(v.toTuple()) for v in wire.Vertices())
    spun = run(3).val()
    pick_faces = chain[3][:chain[3].index('.edges()')]
    top_faces, rim = run(3, pick_faces).vals(), run(4).vals()
    done = run(5).val()
    top_after = max((f for f in done.Faces() if f.geomType() == 'PLANE'), key=lambda f: f.Center().z)
    wall_after = next(f for f in done.Faces() if f.geomType() == 'CYLINDER')
    before, after = face_types(spun), face_types(done)
    return {
        'file': 'scripts/cad_script_example.py', 'lines': lines,
        'plane': {'name': calls['Workplane'][0], 'origin': r3(plane.origin.toTuple()), 'x_dir': r3(plane.xDir.toTuple()), 'y_dir': r3(plane.yDir.toTuple()), 'normal': r3(plane.zDir.toTuple())},
        'outline': {'points': points, 'world': [to_world(q) for q in points], 'closed': bool(wire.IsClosed()), 'kernel_corners_match': wire_corners == sorted(to_world(q) for q in points),
                    'lines_drawn': len(points) - 1, 'lines_after_close': len(wire.Edges())},
        'revolve': {'angle': calls['revolve'][0], 'axis': [list(calls['revolve'][1]), list(calls['revolve'][2])], 'axis_world': [to_world(calls['revolve'][1][:2]), to_world(calls['revolve'][2][:2])],
                    'radius': box(spun)[3], 'height': round(box(spun)[5] - box(spun)[2], 3), 'bounding_box': box(spun), **summary(spun)},
        'pick': {'selector': calls['faces'][0], 'faces_picked': len(top_faces), 'face_kind': top_faces[0].geomType(), 'face_height': round(top_faces[0].Center().z, 3),
                 'edges_picked': len(rim), 'edge_kind': rim[0].geomType(), 'edge_radius': round(rim[0].radius(), 3), 'edge_height': round(rim[0].Center().z, 3)},
        'fillet': {'radius': calls['fillet'][0], 'faces_before': len(spun.Faces()), 'new_faces': {k: after[k] - before.get(k, 0) for k in after if after[k] != before.get(k, 0)},
                   'top_radius_after': round(max(e.radius() for e in top_after.Edges() if e.geomType() == 'CIRCLE'), 3), 'wall_top_after': round(wall_after.BoundingBox().zmax, 3),
                   'volume_removed_mm3': round(spun.Volume() - done.Volume(), 3), 'bounding_box': box(done), **summary(done)},
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    scope = {'cq': cq}
    for line in PLATE_RECIPE:                 # run exactly the lines the page prints
        exec(line, scope)
    plate = scope['r'].val()

    cube = cq.Workplane('XY').box(40, 40, 40).val()
    can = cq.Workplane('XY').circle(20).extrude(50).val()
    cube_table = ordered(*touching_table(cube, cube_name), ['Top', 'Bottom', 'Front', 'Back', 'Left', 'Right'])
    can_table = ordered(*touching_table(can, can_name), ['Wall', 'Top lid', 'Bottom lid'])

    before, after = TWO_HOLES['radius_before'], TWO_HOLES['radius_after']
    recipes = {
        'linked': {'text': ['hole 1: radius = r', 'hole 2: radius = hole 1 radius'], 'build': lambda r: two_hole_plate(r, r)},
        'typed': {'text': ['hole 1: radius = r', f'hole 2: radius = {before:g}'], 'build': lambda r: two_hole_plate(r, before)},
    }
    intent = {'plate': TWO_HOLES, 'recipes': {}}
    for name, recipe in recipes.items():
        solids = {'before': recipe['build'](before), 'after': recipe['build'](after)}
        intent['recipes'][name] = {'lines': recipe['text'],
                                   **{when: {'hole_radii': hole_radii(s), 'volume_mm3': round(s.Volume(), 3), 'is_valid': bool(s.isValid())} for when, s in solids.items()}}
    intent['same_solid_before'] = intent['recipes']['linked']['before'] == intent['recipes']['typed']['before']

    p = PLATE
    one_cut = plate
    slice_height = p['thickness'] / SLICES
    stacked = None
    for i in range(SLICES):
        ring = (cq.Workplane('XY').workplane(offset=i * slice_height).rect(p['length'], p['width']).circle(p['hole_radius']).extrude(slice_height))
        stacked = ring if stacked is None else stacked.union(ring, clean=False)
    stacked = stacked.val()
    common = one_cut.intersect(stacked).Volume()
    union = one_cut.Volume() + stacked.Volume() - common
    clumsy = {'slices': SLICES,
              'one_cut': {'steps': len(PLATE_RECIPE), 'numbers_to_change_for_a_bigger_hole': 1, 'volume_mm3': round(one_cut.Volume(), 3)},
              'stacked': {'steps': SLICES, 'numbers_to_change_for_a_bigger_hole': SLICES, 'volume_mm3': round(stacked.Volume(), 3)},
              'overlap_iou': round(common / union, 6)}

    plate.exportStep(str(OUT / 'plate.step'))
    plate_step = step_summary(OUT / 'plate.step')

    data = {
        'generator': 'scripts/export_cad_papers_examples.py', 'cadquery_version': cq.__version__, 'units': 'mm',
        'note': 'Teaching solids for the CAD papers page. None of them is a part of the shared cabinet.',
        'plate': {'dimensions': PLATE, 'recipe': ['import cadquery as cq'] + PLATE_RECIPE, **summary(plate), 'edges': stored_geometry(plate)},
        'touching': {'cube': {**cube_table, 'edges_total': summary(cube)['real_edges']}, 'can': {**can_table, 'edges_total': summary(can)['real_edges']}},
        'design_intent': intent,
        'clumsy_recipe': clumsy,
        'plate_step': plate_step,
        'recipe_steps': recipe_steps(),
        'move_examples': move_examples() + [pyramid_example()],
        'recipe_shapes': recipe_shapes(),
        'plate_brep': plate_brep(plate),
        'autobrep_order': autobrep_order(cube),
        'autobrep_autocomplete': autobrep_order(cube, given=('Bottom', 'Front')),
        'recipe_formats': recipe_formats(plate),
        'script_example': script_example(),
    }
    (OUT / 'examples.json').write_text(json.dumps(data, indent=2) + '\n')
    plate_info = {k: data['plate'][k] for k in ('faces', 'face_types', 'real_edges', 'seam_edges', 'points_stored', 'volume_mm3', 'is_valid')}
    print('plate:', plate_info)
    print('cube table:', cube_table['shared_edges'], 'edges', data['touching']['cube']['edges_total'])
    print('can table:', can_table['shared_edges'], 'edges', data['touching']['can']['edges_total'])
    print('design intent:', json.dumps(intent['recipes']), 'same before:', intent['same_solid_before'])
    print('clumsy recipe:', clumsy)
    print('plate.step:', plate_step['entity_count'], 'lines;', plate_step['entity_kinds'])
    for item in plate_step['hole_wall']:
        print('  ', item['line'])
    for item in data['move_examples']:
        print('  ', item['id'], item['face_types'], item['volume_mm3'], item['is_valid'], item['bounding_box'])
    print('plate as a B-rep:', data['plate_brep']['counts'], [(f['name'], f['kind'], f['says'], f['border_edges']) for f in data['plate_brep']['faces']])
    print('pyramid:', {k: data['move_examples'][-1][k] for k in ('face_types', 'faces', 'volume_mm3', 'is_valid')})
    print('AutoBrep order:', [(o['face'], o['ripple'], o['edges_to']) for o in data['autobrep_order']['order']], data['autobrep_order']['tokens_total'])
    print('AutoBrep, two faces given:', [(o['face'], o['ripple'], o['edges_to'], o['given'], o['open_edges']) for o in data['autobrep_autocomplete']['order']])
    print('recipe shapes:', [(r['id'], len(r['steps']), r['numbers'], r['faces']) for r in data['recipe_shapes']])
    formats = data['recipe_formats']
    for part in formats['dense']['parts']:
        print('  ', part['text'])
    print('dense text read back:', formats['dense']['read_back_mm'], formats['dense']['read_back_volume_mm3'])
    print('pointer:', {k: formats['pointer'][k] for k in ('edges_in_solid', 'edges_picked', 'picked', 'faces_before', 'faces_after', 'face_types', 'volume_mm3', 'is_valid')})
    print('recipe steps:', [(s['call'], s['solid'] and s['solid']['faces']) for s in data['recipe_steps']])
    script = data['script_example']
    print('script example:', script['plane']['name'], script['outline']['points'], 'closed', script['outline']['closed'], '| revolve', script['revolve']['face_types'],
          '| pick', script['pick'], '| fillet', script['fillet']['face_types'], script['fillet']['is_valid'])


if __name__ == '__main__':
    main()
