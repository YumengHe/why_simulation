#!/usr/bin/env python3
"""Build the worked examples for the shape-equations page with a real CAD kernel.

Requires CadQuery (pip install cadquery). It builds the canonical drawer-handle
grip and the drawer's front panel from the shared cabinet dimensions, plus three
small teaching solids (ball knob, cone foot, ring pull) that the cabinet does not
contain. For each solid it asks the kernel how many faces, edges, and vertices it
stores, lists their surface and curve types, and exports the grip as a STEP file.

Everything the chapter quotes (counts, the B-rep listing, the STEP lines) is read
from the examples.json written here. The figures are drawn separately by
draw_cad_equations.py, which needs only NumPy.
"""
from pathlib import Path
import json, re
import numpy as np
import cadquery as cq
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.TopoDS import TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from shared_cabinet import PART_BY_NAME

OUT = Path(__file__).resolve().parents[1] / 'book/assets/cad-equations'
MM = 1000.0

GRIP = PART_BY_NAME['drawer-handle-grip']
PANEL = PART_BY_NAME['drawer-front-center']
GRIP_R = round(GRIP['radius'] * MM, 3)
GRIP_L = round(float(np.linalg.norm(np.array(GRIP['end']) - GRIP['start'])) * MM, 3)
PANEL_SIZE = [round(float(v) * MM, 3) for v in (np.array(PANEL['hi']) - PANEL['lo'])]

# Teaching solids that are not part of the shared cabinet.
KNOB_R = 20.0
FOOT_R, FOOT_H = 30.0, 60.0
RING_R, RING_TUBE = 40.0, 12.0


def is_seam(edge, shape):
    """True when the edge closes a surface on itself (the two sides of one face meet)."""
    explorer = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
    while explorer.More():
        if BRep_Tool.IsClosed_s(edge.wrapped, TopoDS.Face_s(explorer.Current())):
            return True
        explorer.Next()
    return False


def describe(shape):
    faces, edges, vertices = shape.Faces(), shape.Edges(), shape.Vertices()
    degenerate = [e for e in edges if BRep_Tool.Degenerated_s(e.wrapped)]
    seams = [e for e in edges if not BRep_Tool.Degenerated_s(e.wrapped) and is_seam(e, shape)]
    face_types, edge_types = {}, {}
    for f in faces:
        face_types[f.geomType()] = face_types.get(f.geomType(), 0) + 1
    for e in edges:
        if BRep_Tool.Degenerated_s(e.wrapped):
            continue
        edge_types[e.geomType()] = edge_types.get(e.geomType(), 0) + 1
    return {
        'faces': len(faces), 'edges_stored': len(edges), 'vertices_stored': len(vertices),
        'seam_edges': len(seams), 'degenerate_edges': len(degenerate),
        'boundary_edges': len(edges) - len(seams) - len(degenerate),
        'face_types': face_types, 'edge_types': edge_types,
        'volume_mm3': round(shape.Volume(), 3), 'is_valid': bool(shape.isValid()),
    }


def r3(values):
    return [round(float(v), 3) + 0.0 for v in values]


def stored_geometry(shape, samples=48):
    """Every edge and point the kernel stores, sampled so a figure can draw them.

    Each edge is marked 'boundary' (two different faces meet there) or 'seam'
    (one face meets itself). Degenerate edges have no length and are skipped.
    """
    edges = []
    for e in shape.Edges():
        if BRep_Tool.Degenerated_s(e.wrapped):
            continue
        points = [e.positionAt(i / samples) for i in range(samples + 1)]
        edges.append({'kind': 'seam' if is_seam(e, shape) else 'boundary', 'type': e.geomType(),
                      'points': [r3([q.x, q.y, q.z]) for q in points]})
    return {'edges': edges, 'points': [r3([v.X, v.Y, v.Z]) for v in shape.Vertices()]}


def grip_listing(shape):
    """Level 2 of the grip: each face and edge with the numbers the kernel holds."""
    rows = []
    for i, f in enumerate(shape.Faces(), 1):
        kind = f.geomType()
        row = {'item': f'Face {i}', 'type': kind}
        if kind == 'CYLINDER':
            cyl = BRepAdaptor_Surface(f.wrapped).Cylinder()
            ax = cyl.Axis()
            row.update(radius=round(cyl.Radius(), 3), axis_point=r3([ax.Location().X(), ax.Location().Y(), ax.Location().Z()]),
                       axis_direction=r3([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()]))
        else:
            n, c = f.normalAt(), f.Center()
            row.update(point=r3([c.x, c.y, c.z]), normal=r3([n.x, n.y, n.z]))
        rows.append(row)
    for i, e in enumerate(shape.Edges(), 1):
        row = {'item': f'Edge {i}', 'type': e.geomType(), 'seam': is_seam(e, shape), 'length': round(e.Length(), 3)}
        if e.geomType() == 'CIRCLE':
            c = e.arcCenter()
            row.update(center=r3([c.x, c.y, c.z]), radius=round(e.radius(), 3))
        else:
            a, b = e.startPoint(), e.endPoint()
            row.update(start=r3([a.x, a.y, a.z]), end=r3([b.x, b.y, b.z]))
        rows.append(row)
    for i, v in enumerate(shape.Vertices(), 1):
        rows.append({'item': f'Vertex {i}', 'type': 'POINT', 'point': r3([v.X, v.Y, v.Z])})
    return rows


def step_excerpt(path):
    """Pick the lines that carry the grip's cylinder, one circle, and one plane, with what they point to."""
    text = path.read_text()
    body = text.split('DATA;', 1)[1]
    entries = {int(m.group(1)): ' '.join(m.group(2).split()) for m in re.finditer(r'#(\d+)\s*=\s*(.*?);', body, re.S)}

    def first(keyword):
        return next(k for k, v in sorted(entries.items()) if v.startswith(keyword))

    def refs(k):
        return [int(n) for n in re.findall(r'#(\d+)', entries[k])]

    picked = []
    for keyword in ('CYLINDRICAL_SURFACE', 'CIRCLE', 'PLANE'):
        k = first(keyword)
        chain = [k]
        for placement in refs(k):          # AXIS2_PLACEMENT_3D
            chain.append(placement)
            chain.extend(refs(placement))  # CARTESIAN_POINT and two DIRECTIONs
        picked.append({'keyword': keyword, 'lines': [f'#{n} = {entries[n]};' for n in chain]})
    kinds = {}
    for v in entries.values():
        name = re.match(r'[A-Z_0-9]+', v)
        if name:
            kinds[name.group(0)] = kinds.get(name.group(0), 0) + 1
    return {'entity_count': len(entries), 'picked': picked,
            'entity_kinds': {k: kinds[k] for k in ('CARTESIAN_POINT', 'DIRECTION', 'AXIS2_PLACEMENT_3D', 'PLANE', 'CYLINDRICAL_SURFACE', 'CIRCLE', 'LINE', 'VERTEX_POINT', 'EDGE_CURVE', 'ADVANCED_FACE', 'CLOSED_SHELL', 'MANIFOLD_SOLID_BREP') if k in kinds}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    grip = cq.Workplane('YZ').circle(GRIP_R).extrude(GRIP_L).val()          # axis along local x, as in Section 2.4
    panel = cq.Workplane('XY').box(*PANEL_SIZE).val()                        # centered on the origin
    knob = cq.Workplane('XY').sphere(KNOB_R).val()
    foot = cq.Solid.makeCone(0.0, FOOT_R, FOOT_H)   # tip at the origin, opening upward
    ring = cq.Solid.makeTorus(RING_R, RING_TUBE)

    cq.exporters.export(cq.Workplane(obj=grip), str(OUT / 'grip.step'))
    half = [v / 2 for v in PANEL_SIZE]
    data = {
        'generator': 'scripts/export_cad_equation_examples.py',
        'cadquery_version': cq.__version__,
        'units': 'mm',
        'note': 'Grip and panel dimensions come from scripts/shared_cabinet.py. Knob, foot, and ring are teaching solids that the shared cabinet does not contain.',
        'recipes': {
            'grip': f'cq.Workplane("YZ").circle({GRIP_R:g}).extrude({GRIP_L:g})',
            'panel': 'cq.Workplane("XY").box({:g}, {:g}, {:g})'.format(*PANEL_SIZE),
            'knob': f'cq.Workplane("XY").sphere({KNOB_R:g})',
            'foot': f'cq.Solid.makeCone(0, {FOOT_R:g}, {FOOT_H:g})',
            'ring': f'cq.Solid.makeTorus({RING_R:g}, {RING_TUBE:g})',
        },
        'dimensions': {'grip': {'radius': GRIP_R, 'length': GRIP_L}, 'panel': {'size_xyz': PANEL_SIZE},
                       'knob': {'radius': KNOB_R}, 'foot': {'base_radius': FOOT_R, 'height': FOOT_H},
                       'ring': {'ring_radius': RING_R, 'tube_radius': RING_TUBE}},
        'solids': {'grip': describe(grip), 'panel': describe(panel), 'knob': describe(knob), 'foot': describe(foot), 'ring': describe(ring)},
        'panel_planes': [{'face': name, 'equation': f'{axis} = {sign * half[i]:g}'} for name, axis, i, sign in
                         (('right', 'x', 0, 1), ('left', 'x', 0, -1), ('back', 'y', 1, 1), ('front', 'y', 1, -1), ('top', 'z', 2, 1), ('bottom', 'z', 2, -1))],
        'panel_vertices': sorted(r3([v.X, v.Y, v.Z]) for v in panel.Vertices()),
        'stored_geometry': {'grip': stored_geometry(grip), 'knob': stored_geometry(knob), 'foot': stored_geometry(foot), 'ring': stored_geometry(ring)},
        'grip_brep': grip_listing(grip),
        'grip_step': step_excerpt(OUT / 'grip.step'),
    }
    (OUT / 'examples.json').write_text(json.dumps(data, indent=2) + '\n')
    for name, d in data['solids'].items():
        print(f"{name:6s} faces {d['faces']}  edges stored {d['edges_stored']} (boundary {d['boundary_edges']}, seam {d['seam_edges']}, degenerate {d['degenerate_edges']})  vertices {d['vertices_stored']}  valid {d['is_valid']}")
    print('STEP entities:', data['grip_step']['entity_count'])


if __name__ == '__main__':
    main()
