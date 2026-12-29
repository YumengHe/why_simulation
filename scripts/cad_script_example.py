#!/usr/bin/env python3
"""The small CAD script that is printed in the LLM4CAD-Editor section of the CAD papers pages.

Run it to check what the page says about it. export_cad_papers_examples.py runs it one line at a time
and writes down what the kernel holds after each line. draw_cad_editing.py draws those states."""
import cadquery as cq

part = (
    # 1. where to draw: a plane
    cq.Workplane("XZ")
    # 2. what to draw: a closed outline
    .polyline([(0, 0), (20, 0), (20, 50), (0, 50)]).close()
    # 3. a move and its numbers: spin the outline around an axis
    .revolve(360, (0, 0, 0), (0, 1, 0))
    # 4. point at something that exists: the rim of the top face
    .faces(">Z").edges()
    # 3. another move: a fillet rounds that rim, radius 5
    .fillet(5)
)

if __name__ == '__main__':
    solid = part.val()
    print('valid:', solid.isValid(), '| faces:', len(solid.Faces()), '| kinds:', sorted(face.geomType() for face in solid.Faces()))
