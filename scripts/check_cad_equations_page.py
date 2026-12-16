#!/usr/bin/env python3
"""Check that the numbers written on the shape-equations page match the generated data.

Run after export_cad_equation_examples.py and draw_cad_equations.py. Exits with an
error message if the page quotes a kernel count, a STEP line, or a figure size that
the scripts did not produce.
"""
from pathlib import Path
from html import unescape
import json, re, sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'book/assets/cad-equations'
page = unescape((ROOT / 'book/chapters/cad-equations.html').read_text())
examples = json.loads((ASSETS / 'examples.json').read_text())
manifest = json.loads((ASSETS / 'manifest.json').read_text())
problems = []


def need(fragment, why):
    if fragment not in page:
        problems.append(f'{why}: page does not contain {fragment!r}')


need(examples['recipes']['grip'], 'grip recipe')
for line in examples['grip_step']['picked'][0]['lines']:
    need(line, 'STEP excerpt')
need(f"<strong>{examples['grip_step']['entity_count']} numbered lines</strong>", 'STEP entity count')
need(f"<td>{examples['grip_step']['entity_count']} lines</td>", 'STEP entity count in the level table')
for plane in examples['panel_planes']:
    need(f"<td>{plane['equation'].replace('-', '−')}</td>", f"panel plane ({plane['face']})")

rows = {'Drawer panel (box)': 'panel', 'Handle grip (cylinder)': 'grip', 'Ball': 'knob', 'Cone': 'foot', 'Ring (torus)': 'ring'}
counting = page[page.index('<section id="counting"'):page.index('<section id="three-levels"')]
for label, key in rows.items():
    match = re.search(rf'<tr><th>{re.escape(label)}</th>(.*?)</tr>', counting)
    if not match:
        problems.append(f'counting table: no row for {label}')
        continue
    cells = re.findall(r'<td>(.*?)</td>', match.group(1))
    solid = examples['solids'][key]
    first = lambda cell: int(re.match(r'\d+', cell).group())
    checks = (('faces', first(cells[0]), solid['faces']), ('edges you see', first(cells[1]), solid['boundary_edges']),
              ('edges stored', first(cells[3]), solid['edges_stored']), ('points stored', first(cells[4]), solid['vertices_stored']))
    for name, on_page, generated in checks:
        if on_page != generated:
            problems.append(f'counting table, {label}, {name}: page says {on_page}, kernel says {generated}')
    if not solid['is_valid']:
        problems.append(f'{key}: the kernel reports an invalid solid')

listing = {item['item']: item for item in examples['grip_brep']}
if (listing['Face 1']['type'], listing['Face 1']['radius'], listing['Face 1']['axis_direction']) != ('CYLINDER', 50.0, [-1.0, 0.0, 0.0]):
    problems.append('boundary listing: Face 1 changed')
if (listing['Edge 1']['seam'], listing['Edge 1']['start'], listing['Edge 1']['end']) != (True, [500.0, 50.0, 0.0], [0.0, 50.0, 0.0]):
    problems.append('boundary listing: seam edge changed')
if [listing['Vertex 1']['point'], listing['Vertex 2']['point']] != [[0.0, 50.0, 0.0], [500.0, 50.0, 0.0]]:
    problems.append('boundary listing: points changed')

for key, geometry in examples['stored_geometry'].items():
    solid = examples['solids'][key]
    seams = sum(edge['kind'] == 'seam' for edge in geometry['edges'])
    if (len(geometry['edges']), seams, len(geometry['points'])) != (solid['edges_stored'] - solid['degenerate_edges'], solid['seam_edges'], solid['vertices_stored']):
        problems.append(f'stored geometry for {key} does not match its counts')
seen = manifest['parameters']['seen-and-stored.svg']['counts']
for label, key in rows.items():
    if key in seen and (seen[key]['stored_edges'], seen[key]['stored_points']) != (examples['solids'][key]['edges_stored'], examples['solids'][key]['vertices_stored']):
        problems.append(f'seen-and-stored figure: {label} was drawn from older kernel data; rerun draw_cad_equations.py')

for figure in manifest['figures']:
    tag = re.search(rf'<img src="assets/cad-equations/{re.escape(figure["file"])}"[^>]*>', page)
    if not tag:
        problems.append(f'figure {figure["file"]} is generated but not used on the page')
    elif f'width="{figure["width"]}" height="{figure["height"]}"' not in tag.group():
        problems.append(f'figure {figure["file"]}: width or height on the page differs from the generated file')
for src in re.findall(r'<img src="(assets/[^"]+)"', page):
    if not (ROOT / 'book' / src).exists():
        problems.append(f'missing image file: {src}')

walk = manifest['parameters']['test-and-walk.svg']['walk_point_mm']
need(f'({walk[0]:.1f}, {walk[1]:.1f})', 'walk example point')
surf = manifest['parameters']['surfaces.svg']
need(f"k = {surf['cone_k']:g}", 'cone slope')
need(f"R = {surf['torus_ring_radius_mm']:g} mm, r = {surf['torus_tube_radius_mm']:g} mm", 'torus radii')
if surf['torus_tube_radius_mm'] != examples['dimensions']['ring']['tube_radius']:
    problems.append('torus tube radius differs between the two scripts')

if problems:
    sys.exit('cad-equations page check failed:\n- ' + '\n- '.join(problems))
print(f'cad-equations page: {len(manifest["figures"])} figures and all quoted values match the generated data')
