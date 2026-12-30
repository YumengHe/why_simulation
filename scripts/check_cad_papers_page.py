#!/usr/bin/env python3
"""Check that the CAD papers pages (2.4.B definitions, 2.4.C papers with its four parts, and 2.4.E unsolved problems) agree with their generated data.

Run after export_cad_papers_examples.py and draw_cad_papers.py. It compares the
page with cad_papers.json (dates, grouping), with the figure manifest (every
figure is used, sizes match, worked numbers match) and with the kernel
examples (the plate, the touching tables, the two recipes, the four ways to
write the plate recipe).
"""
from pathlib import Path
from html import unescape
import json, re, sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'book/assets/cad-papers'
PAGES = ['cad-definitions.html', 'cad-papers.html', 'cad-papers-recipe.html', 'cad-papers-brep.html', 'cad-papers-moving.html', 'cad-papers-editing.html', 'cad-open-problems.html']
sources = {name: (ROOT / 'book/chapters' / name).read_text() for name in PAGES}
raw = '\n'.join(sources.values())
page = unescape(raw)
data = json.loads((ROOT / 'scripts/cad_papers.json').read_text())
manifest = json.loads((ASSETS / 'manifest.json').read_text())
examples = json.loads((ASSETS / 'examples.json').read_text())
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
when = lambda s: f"{MONTHS[int(s[5:]) - 1]} {s[:4]}"
problems = []


def unlinked(text):
    """The same text with links removed, so a sentence still matches after a paper name in it became a link."""
    return re.sub(r'</?a\b[^>]*>', '', text)


def need(fragment, why, text=page):
    if fragment not in text and fragment not in unlinked(text):
        problems.append(f'{why}: page does not contain {fragment!r}')


# every paper has a section, in the order of cad_papers.json, with its date
positions = []
for paper in data['papers']:
    match = re.search(rf'<section id="{re.escape(paper["id"])}" data-title="[^"]*">(.*?)</section>', raw, re.S)
    if not match:
        problems.append(f'no section for {paper["name"]}')
        continue
    positions.append(match.start())
    section = unescape(match.group(1))
    need(f'<dt>First posted</dt><dd>{when(paper["arxiv"])}', f'{paper["name"]} date', section)
    need('<dt>Input</dt><dd>' + paper['input'][0].upper() + paper['input'][1:], f'{paper["name"]} input', section)
    need('<dt>Output</dt><dd>' + paper['output'][0].upper() + paper['output'][1:], f'{paper["name"]} output', section)
    if paper['venue']:
        need(paper['venue'], f'{paper["name"]} venue', section)
    need('What a recipe looks like</a>' if paper['form'] == 'recipe' else 'What a B-rep looks like</a>', f'{paper["name"]} form', section)
    if ('recipe' in paper['output'].lower()) != (paper['form'] == 'recipe') or ('b-rep' in paper['output'].lower()) != (paper['form'] == 'brep'):
        problems.append(f'{paper["name"]}: the output line does not name its form')
    need(f'pipeline-{paper["id"]}.svg', f'{paper["name"]} pipeline figure', section)
    link = f'https://arxiv.org/abs/{paper["arxiv_id"]}'
    need(f'<td><a href="{link}">{when(paper["arxiv"])}</a></td>', f'{paper["name"]} date in the summary table')
    need(f'<a href="{link}">arXiv:{paper["arxiv_id"]}</a>', f'{paper["name"]} arXiv link', section)
    if paper['arxiv_id'][:4] != paper['arxiv'][2:4] + paper['arxiv'][5:]:
        problems.append(f'{paper["name"]}: the arXiv number does not belong to the month it was first posted')
    need(f'<span class="paper-name">{paper["name"]}</span>', f'{paper["name"]} name in its heading', section)
    if section.count('<h3>The equations</h3>') != 1 or 'in simple words</h3>' in section:
        problems.append(f'{paper["name"]}: the equations part is not headed "The equations"')
    # another paper named in a paragraph, list item, table cell, or caption is a link at least once there
    names = [other['name'] for other in data['papers'] + data['editing_papers'] if other['id'] != paper['id']] + ['Text2CAD', 'CAD-Recode', 'DeepCAD', 'SkexGen', 'Hnc-CAD', 'Point2CAD', 'DTGBrepGen', 'HoLa', 'CAD-Llama']
    for block in re.findall(r'<(?:p|li|td|th|figcaption)\b[^>]*>(.*?)</(?:p|li|td|th|figcaption)>', re.sub(r'<(pre|code)\b.*?</\1>', '', section, flags=re.S), re.S):
        for name in names:
            if re.search(rf'(?<![A-Za-z0-9-]){re.escape(name)}(?![A-Za-z0-9])', re.sub(r'<[^>]+>', ' ', block)) and f'>{name}</a>' not in block:
                problems.append(f'{paper["name"]}: {name} is mentioned without a link')
if positions != sorted(positions):
    problems.append('paper sections are not in the order of cad_papers.json')
for form, name in (('recipe', 'cad-papers-recipe.html'), ('brep', 'cad-papers-brep.html')):
    for paper in data['papers']:
        if (f'<section id="{paper["id"]}"' in sources[name]) != (paper['form'] == form):
            problems.append(f'{paper["name"]} is on the wrong page')
for form in ('recipe', 'brep'):
    stamps = [p['arxiv'] for p in data['papers'] if p['form'] == form]
    if stamps != sorted(stamps):
        problems.append(f'{form} papers are not in the order they appeared')

# figures
for figure in manifest['figures']:
    tag = re.search(rf'<img src="assets/cad-papers/{re.escape(figure["file"])}"[^>]*>', raw)
    if not tag:
        problems.append(f'figure {figure["file"]} is generated but not used on the page')
    elif f'width="{figure["width"]}" height="{figure["height"]}"' not in tag.group():
        problems.append(f'figure {figure["file"]}: size on the page differs from the generated file')
for src in re.findall(r'<img src="(assets/[^"]+)"', raw):
    if not (ROOT / 'book' / src).exists():
        problems.append(f'missing image file: {src}')
for name, source in sources.items():
    for target in re.findall(r'href="#([^"]+)"', source):
        if f'id="{target}"' not in source:
            problems.append(f'{name}: link to #{target} has no target on that page')
    for other, target in re.findall(r'href="(cad-papers[a-z-]*\.html)#([^"]+)"', source):
        if other not in sources or f'id="{target}"' not in sources[other]:
            problems.append(f'{name}: link to {other}#{target} has no target')

# kernel facts
plate = examples['plate']
forms = manifest['parameters']['forms.svg']
need(f"has {plate['faces']} faces, {plate['real_edges']} edges, and {forms['corners']} corners", 'plate counts in the caption')
for line in plate['recipe']:
    need(line, 'plate recipe')
if not plate['is_valid'] or plate['face_types'] != {'PLANE': 6, 'CYLINDER': 1}:
    problems.append('the plate is no longer six planes and one cylinder')
cube = manifest['parameters']['hidigen-table.svg']['cube']
if cube['ones_above_diagonal'] != cube['edges'] or cube['edges'] != 12:
    problems.append('cube touching table no longer has 12 ones for 12 edges')
need('there are 12, and a cube has 12 edges', 'cube table sentence')
can = examples['touching']['can']
if can['shared_edges'] != [[0, 1, 1], [1, 0, 0], [1, 0, 0]]:
    problems.append('can touching table changed')
intent = examples['design_intent']
if not intent['same_solid_before'] or intent['recipes']['linked']['after']['hole_radii'] != [6.0, 6.0] or intent['recipes']['typed']['after']['hole_radii'] != [6.0, 4.0]:
    problems.append('linked/typed recipe example changed')
step = examples['plate_step']
need(f"becomes {step['entity_count']} numbered lines", 'STEP line count')
if not (ASSETS / step['file']).exists():
    problems.append('plate.step is missing')
if step['entity_kinds']['ADVANCED_FACE'] != plate['faces'] or 'CYLINDRICAL_SURFACE' not in step['hole_wall'][1]['line'] or not step['hole_wall'][1]['line'].endswith(f",{plate['dimensions']['hole_radius']:g}.);"):
    problems.append('the STEP file no longer describes the plate with its hole')
wall = {item['role']: item for item in step['hole_wall']}
need(wall['surface']['line'], 'STEP line printed on the page')
for role in ('surface', 'placement', 'point', 'axis'):
    need(f"#{wall[role]['number']}", f'STEP line number for the {role}')
if f"#{wall['placement']['number']}" not in wall['surface']['line'] or f"#{wall['point']['number']}" not in wall['placement']['line'] or f"#{wall['axis']['number']}" not in wall['placement']['line']:
    problems.append('the STEP lines no longer point to each other the way the page says')
steps = examples['recipe_steps']
if [s['solid'] and s['solid']['faces'] for s in steps] != [None, 6, 6, 7]:
    problems.append('the plate no longer has 6 faces after the first extrude and 7 after the cut')
def same_solid(volumes, name):
    if abs(volumes['picture_mm3'] / volumes['kernel_mm3'] - 1) > (0.06 if name == 'loft' else 0.02):
        problems.append(f"the picture of {name} is not the solid the kernel built (volumes differ)")


for item in examples['move_examples']:
    if not item['is_valid']:
        problems.append(f"move example {item['id']} is not a valid solid")
    if item['group'] in ('named', 'shape'):      # drawn only in the figure that names every move, or in the figure of shape limits
        continue
    simple = set(item['face_types']) <= {'PLANE', 'CYLINDER'}
    if (item['group'] == 'can') != simple:
        problems.append(f"move example {item['id']} no longer fits its row")
    same_solid(manifest['parameters']['moves.svg']['volumes'][item['id']], item['id'])
named = manifest['parameters']['moves-named.svg']
for name, volumes in named['volumes'].items():
    same_solid(volumes, name)
if list(named['calls']) != ['extrude', 'revolve', 'fillet', 'chamfer', 'shell', 'loft', 'sweep']:
    problems.append('the figure of named moves no longer shows the seven moves the page lists')
need('FutureCAD knows six: sketch, extrude, and the next four in the picture', 'FutureCAD move count')
need('CADENA knows ten: the seven in the picture, plus hole, a straight cut, and gear', 'CADENA move count')
if [who for who in named['known_by'].values()] != ['all six papers'] + ['FutureCAD, CADENA'] * 4 + ['CADENA only'] * 2:
    problems.append('who knows which move changed in the figure')

# the four ways to write the plate recipe
formats = examples['recipe_formats']
dense = formats['dense']
for part in dense['parts']:
    for token in part['text'].split(' '):
        need(token, 'dense text of the plate')
numbers, markers = re.findall(r'-?\d+', dense['text']), re.findall(r'<[a-z_]+>', dense['text'])
if len(numbers) != dense['numbers'] or len(markers) != dense['end_markers'] or any(not 0 <= int(v) <= formats['grid_steps'] - 1 for v in numbers if int(v) >= 0):
    problems.append('the dense text no longer has the counts the page quotes')
if sorted(set(markers)) != ['<curve_end>', '<extrude_end>', '<face_end>', '<loop_end>', '<sketch_end>']:
    problems.append('the dense text no longer uses the five end markers the page lists')
need(f"The whole plate is {dense['numbers']} numbers and {dense['end_markers']} end markers", 'dense text counts')
extrudes = [part for part in dense['parts'] if part['kind'] == 'extrude']
if any(sum(len(f['numbers']) for f in part['fields']) != 17 for part in extrudes):
    problems.append('an extrude line no longer has 17 numbers')
need('The 17 numbers after', 'extrude line length')
back, true = dense['read_back_mm'], dense['true_mm']
need(f"{back['length']:.1f} × {back['width']:.1f} × {back['thickness']:.1f} mm with a hole of radius {back['hole_radius']:.1f} mm", 'sizes read back from the dense text')
need(f"{true['length']:.0f} × {true['width']:.0f} × {true['thickness']:.0f} mm with a hole of radius {true['hole_radius']:.0f} mm", 'real plate sizes')
if any(abs(back[k] / true[k] - 1) > 0.08 for k in true) or all(abs(back[k] - true[k]) < 1e-6 for k in true):
    problems.append('the dense text no longer reads back close to, but not exactly as, the real plate')
hole_scale = next(f for f in extrudes[-1]['fields'] if f['name'] == 'scale')['numbers'][0]
need(f'the single number {hole_scale} near the end of the <code>cut</code> line', 'hole size number in the cut line')
pointer = formats['pointer']
code = manifest['parameters']['recipe-code.svg']
if pointer['edges_picked'] != 2 or any(rim['kind'] != 'CIRCLE' for rim in pointer['picked']) or pointer['faces_after'] != pointer['faces_before'] + 2 or not pointer['is_valid']:
    problems.append('the word-pointer example no longer rounds exactly the two rims of the hole')
need(f"So here the sentence means two edges out of the {pointer['edges_in_solid']} that the plate has", 'edge counts in the FutureCAD example')
need(f"radius={pointer['radius']:g})", 'fillet radius in the FutureCAD example')
need(pointer['lines'][-1], 'word-pointer line in the FutureCAD section')
same_solid(code['rounded_volume'], 'the plate with rounded rims')
if ''.join(line.strip() for line in code['pointer_lines'][-3:]).replace('),radius', '), radius') != pointer['lines'][-1] or f'cq.Query("{pointer["sentence"]}")' not in pointer['lines'][-1]:
    problems.append('the word-pointer line in the figure is not the generated one')
if [r['line'] for r in formats['rounds']] != examples['plate']['recipe'][1:] or [r['faces'] for r in formats['rounds']] != [6, 7]:
    problems.append('the one-move-per-round example no longer follows the plate recipe')
# the general shapes, and the figures added for the readers' questions
brep = examples['plate_brep']
if brep['counts'] != {'faces': 7, 'edges': 14, 'corners': 8} or not brep['every_edge_joins_two_faces']:
    problems.append('the plate B-rep no longer has 7 faces, 14 edges, 8 corners with every edge between two faces')
if manifest['parameters']['brep-shape.svg']['counts'] != brep['counts']:
    problems.append('the B-rep figure does not show the counts of the solid')
for part in examples['recipe_shapes']:
    if manifest['parameters']['recipe-shape.svg']['parts'][part['id']] != {'steps': len(part['steps']), 'numbers': part['numbers']}:
        problems.append(f"the recipe figure does not match the steps of {part['id']}")
need('every edge joins exactly two faces', 'the closing rule of a B-rep')
need('id="recipe-shape"', 'the general shape of a recipe'); need('id="brep-shape"', 'the general shape of a B-rep'); need('id="cad-kernel"', 'what a CAD kernel is')
clumsy = examples['clumsy_recipe']
if clumsy['overlap_iou'] != 1.0 or clumsy['one_cut']['volume_mm3'] != clumsy['stacked']['volume_mm3'] or manifest['parameters']['two-recipes.svg']['slices'] != clumsy['slices']:
    problems.append('the two recipes no longer build the same solid, or the figure shows another number of slices')
order = examples['autobrep_order']
written = [o['face'] for o in order['order']]
if written[0] != 'Bottom' or written[-1] != 'Top' or order['edges_written'] != examples['touching']['cube']['edges_total'] or order['tokens_total'] != 6 * 10 + 12 * 9:
    problems.append('the AutoBrep writing order for the cube changed')
for k, item in enumerate(order['order']):                      # an edge appears only after both of its faces
    if any(other not in written[:k] for other in item['edges_to']):
        problems.append('an edge in the AutoBrep order is written before both of its faces')
if manifest['parameters']['autobrep-stream.svg']['order'] != written:
    problems.append('the AutoBrep figure does not show the computed order')
given = examples['autobrep_autocomplete']
if [o['face'] for o in given['order'] if o['given']] != manifest['parameters']['autobrep-autocomplete.svg']['given'] or given['edges_written'] != 12:
    problems.append('the give-faces-first figure does not match the computed order')
squeeze = manifest['parameters']['autobrep-squeeze.svg']
if squeeze['points'] != 1024 or len(squeeze['words']) != 4 or any(not 0 <= w <= 999 for w in squeeze['words']) or not 0 < squeeze['largest_error'] < 0.05:
    problems.append('the toy compressor no longer turns 1,024 points into 4 words and back with a small error')
limits = manifest['parameters']['shape-limits.svg']
for name, volumes in limits['volumes'].items():
    same_solid(volumes, name)
table = {'plate': ('Yes', 'Yes'), 'ball': ('No', 'Yes'), 'pyramid': ('Awkward', 'Yes'), 'loft': ('No', 'No')}       # the first word of each cell in the page's table
for name, (by_moves, by_faces) in table.items():
    if (limits['verdicts'][name]['cadrille'], limits['verdicts'][name]['BrepGaussian']) != (by_moves.lower(), by_faces.lower()):
        problems.append(f'the shape-limit figure and the table disagree about {name}')
for label, (by_moves, by_faces) in zip(('Plate with a hole', 'Ball or dome', 'Pyramid', 'Free curved skin'), table.values()):
    if not re.search(rf'<tr><th>{label}</th><td>{by_moves}\b.*?</td><td>{by_faces}\b', page, re.S):
        problems.append(f'the shape-limit table row for {label} changed')
if 'The assembling step is not spelled out' in page:
    problems.append('the assembling bullet is back')
recipe_page = unescape(sources['cad-papers-recipe.html'])
table_at = recipe_page.index('id="recipe-table"')
definitions = unescape(sources['cad-definitions.html'])
four_ways = definitions[definitions.index('id="recipe-formats"'):definitions.index('</section>', definitions.index('id="recipe-formats"'))]
if 'href="cad-definitions.html#recipe-formats"' not in recipe_page[:table_at]:
    problems.append('Part 1 does not point to the four ways to write a recipe before its table')
for entry, explained_as in (('Dense text of numbers and end markers', 'The first way is dense text.'), ('Plain CadQuery code', '<strong>Plain CadQuery code</strong>'),
                            ('CadQuery code with word-pointers', '<strong>CadQuery code with word-pointers</strong>'), ('CadQuery code, one move per round', '<strong>CadQuery code, one move per round</strong>')):
    if f'<td>{entry}</td>' not in recipe_page[table_at:] or explained_as not in four_ways:
        problems.append(f'the table entry {entry!r} is not explained before the table')
clumsy = examples['clumsy_recipe']
need(f"stacks {clumsy['slices']} thin slices", 'slice count')
need(f"{clumsy['one_cut']['volume_mm3']:,.3f} mm³", 'plate volume')
if clumsy['one_cut']['volume_mm3'] != clumsy['stacked']['volume_mm3'] or clumsy['overlap_iou'] != 1.0:
    problems.append('the one-cut plate and the stacked plate are no longer the same solid')

# worked numbers
advantage = manifest['parameters']['cadrille-advantage.svg']
if advantage['average'] != 2.0 or advantage['advantage'] != [7.0, 1.0, 4.0, -12.0]:
    problems.append('cadrille advantage example changed')
need('The average reward is 2', 'cadrille average')
tokens = manifest['parameters']['autobrep-tokens.svg']
need(f'"x = {tokens["example_x"]}" becomes "slot {tokens["example_slot"]}"', 'AutoBrep slot example')
for row in manifest['triplet_example']:
    loss = max(0.0, row['d_same'] - row['d_other'] + row['margin'])
    if abs(loss - row['loss']) > 1e-9:
        problems.append('triplet example is inconsistent')
    need(f"<td>{row['d_same']:g}</td><td>{row['d_other']:g}</td>", 'triplet row')
if manifest['parameters']['nurbs-weights.svg']['max_distance_error_from_unit_circle'] > 1e-9:
    problems.append('the w = 0.707 curve is no longer an exact circle arc')
if manifest['parameters']['caddreamer-snap.svg']['after_deg'] != [90.0, 90.0, 60.0]:
    problems.append('tidy-up example changed')

# ---------------- Part 4: the papers about editing
waiting_for_bibtex = []
EDITING_PAGE = sources['cad-papers-editing.html']
editing, groups = data['editing_papers'], data['editing_groups']
sys.path.insert(0, str(ROOT / 'scripts'))
from book_references import load_bib, latex_to_text
BIB_ENTRIES = load_bib(ROOT / 'book/references.bib')        # the book's own reader, so braces and quotes in a title do not matter
def bib_key(arxiv_id=None, name=None):
    """The key of a paper in book/references.bib: by its arXiv number anywhere in the entry, or else by its name in the title. None when there is no entry yet."""
    if arxiv_id:
        found = [key for key, fields in BIB_ENTRIES.items() if any(re.search(r'(?<![\d.])' + re.escape(arxiv_id) + r'(?![\d])', str(value)) for value in fields.values())]
        if len(found) == 1:
            return found[0]
    if name:
        found = [key for key, fields in BIB_ENTRIES.items() if name.lower() in latex_to_text(fields.get('title', '')).lower()]
        if len(found) == 1:
            return found[0]
    return None
spots = []
for paper in editing:
    match = re.search(rf'<section id="{re.escape(paper["id"])}" data-title="[^"]*">(.*?)</section>', EDITING_PAGE, re.S)
    if not match:
        problems.append(f'Part 4 has no section for {paper["name"]}')
        continue
    spots.append(match.start())
    section = unescape(match.group(1))
    name = paper['name']
    need(f'<span class="paper-name">{name}</span>', f'{name} name in its heading', section)
    need('<dt>Input</dt><dd>' + paper['input'][0].upper() + paper['input'][1:], f'{name} input', section)
    need('<dt>Output</dt><dd>' + paper['output'][0].upper() + paper['output'][1:], f'{name} output', section)
    need(f'<dt>First posted</dt><dd>{when(paper["arxiv"])}', f'{name} date', section)
    need('<dt>Our test</dt><dd>' + paper['test'], f'{name} test line', section)
    need(f'pipeline-{paper["id"]}.svg', f'{name} pipeline figure', section)
    if paper['venue']:
        need(paper['venue'], f'{name} venue', section)
    if paper['arxiv_id']:
        need(f'<a href="https://arxiv.org/abs/{paper["arxiv_id"]}">arXiv:{paper["arxiv_id"]}</a>', f'{name} arXiv link', section)
        if paper['arxiv_id'][:4] != paper['arxiv'][2:4] + paper['arxiv'][5:]:
            problems.append(f'{name}: the arXiv number does not belong to the month it was first posted')
        source_link = f'arXiv:{paper["arxiv_id"]}</a>'
    else:
        need(f'<a href="{paper["url"]}">', f'{name} link', section)
        source_link = 'conference page</a>'
    key = bib_key(paper['arxiv_id'], name)
    if not key:
        waiting_for_bibtex.append(name)                 # the entry comes from the author of the book; until then the section carries no citation mark
        if source_link + '{{cite:' in section:
            problems.append(f'{name} has a citation mark but no entry in references.bib')
    elif '{{cite:' + key + '}}' not in section:
        problems.append(f'{name}: its section does not cite it')
    if section.count('<h3>The equations</h3>') != 1 or section.count('<h3>How it works</h3>') != 1 or section.count('<h3>Details that are easy to miss</h3>') != 1:
        problems.append(f'{name}: the section does not have the three usual parts')
    if '<thead><tr><th>Good</th><th>Limit</th></tr></thead>' not in section:
        problems.append(f'{name}: no table of good points and limits')
    others = [other['name'] for other in data['papers'] + editing if other['id'] != paper['id']] + ['Text2CAD', 'DeepCAD', 'CAD-Llama']
    for part in re.findall(r'<(?:p|li|td|th|figcaption)\b[^>]*>(.*?)</(?:p|li|td|th|figcaption)>', re.sub(r'<(pre|code)\b.*?</\1>', '', section, flags=re.S), re.S):
        for other in others:
            if re.search(rf'(?<![A-Za-z0-9-]){re.escape(other)}(?![A-Za-z0-9])', re.sub(r'<[^>]+>', ' ', part)) and f'>{other}</a>' not in part:
                problems.append(f'{name}: {other} is mentioned without a link')
if spots != sorted(spots):
    problems.append('Part 4: paper sections are not in the order of cad_papers.json')
order = [g['id'] for g in groups]
if [p['group'] for p in editing] != sorted((p['group'] for p in editing), key=order.index):
    problems.append('Part 4: papers are not grouped in the order of editing_groups')
for g in groups:
    stamps = [p['arxiv'] for p in editing if p['group'] == g['id']]
    if stamps != sorted(stamps):
        problems.append(f'Part 4: the papers of "{g["title"]}" are not in the order they appeared')
    if f'<section id="{g["id"]}"' not in EDITING_PAGE:
        problems.append(f'Part 4 has no opening for the group "{g["title"]}"')
drawn = manifest['parameters']['editing-map.svg']
if drawn['groups'] != {g['id']: [p['name'] for p in editing if p['group'] == g['id']] for g in groups}:
    problems.append('the Part 4 map does not show the papers of cad_papers.json')
at_a_glance = re.search(r'<thead><tr><th>Paper</th><th>First posted</th><th>Works on</th>.*?</table>', EDITING_PAGE, re.S)
if not at_a_glance or [unescape(re.sub(r'<[^>]+>', '', n)) for n in re.findall(r'<tr><th>(.*?)</th>', at_a_glance.group(0))][1:] != [p['name'] for p in editing]:
    problems.append('Part 4: the table under the map does not list the nine papers in order')
count_word = {9: 'Nine'}[len(editing)]
need(f'{count_word} papers about changing a part that already exists', 'Part 4 lead')

manifest_titles = {f['file']: f['title'] for f in manifest['figures']}
# ---------------- worked pictures of Part 4 and the reference page: numbers in the text are the numbers in the generated data
WORDS_PAGE = sources['cad-definitions.html']
OPEN_PAGE = sources['cad-open-problems.html']
drawn = manifest['parameters']
slide = drawn['sliders.svg']
touch = f"{slide['limits']['touch']:.2f}"
for words, what in ((f"would open from {slide['low']:.1f} to {slide['high']:.1f}", 'the range of the example slider'), (f'= {touch} the holes touch', 'where the example holes touch'),
                    (f"Stopped at {drawn['slider-demo.html']['stop']:.1f}", 'the stop of the slider that can be dragged'), (f"would touch each other", 'the note of the slider that can be dragged')):
    need(words, what, EDITING_PAGE)
if abs(slide['stop'] - slide['limits']['touch']) > 1e-9 or not slide['low'] < slide['today'] < slide['stop'] < slide['high']:
    problems.append('the example slider: the smallest limit should be where the holes touch, inside the range')
tokens = drawn['brep-tokens.svg']
need(f"{tokens['grid_points_on_top_face']} lie on the face, and {100 - tokens['grid_points_on_top_face']} fall in the hole", 'grid points on the top face', EDITING_PAGE)
need(f"has {len(tokens['faces'])} faces, so it becomes {len(tokens['faces'])} tokens", 'faces and tokens of the plate', EDITING_PAGE)
if len(tokens['faces']) != examples['plate_brep']['counts']['faces']:
    problems.append('brep-tokens.svg: the number of faces is not the number the kernel counted')
for name, _, builds, overlap, distance in drawn['llm4cad-experiments.svg']['levels']:
    need(f'<tr><th>{name}</th><td>{builds}%</td><td>{overlap}</td><td>{distance}</td></tr>', f'LLM4CAD-Editor {name} row', EDITING_PAGE)
brep = drawn['general-brep.svg']
if [brep['faces'], brep['edges'], brep['corners']] != [examples['plate_brep']['counts'][k] for k in ('faces', 'edges', 'corners')]:
    problems.append('general-brep.svg: counts differ from the kernel')
rib = drawn['dip-rib.svg']
if rib['gap'] != rib['base_before'] - rib['base_after']:
    problems.append('dip-rib.svg: the gap is not the change of the base height')
pin = drawn['relicad-pin.svg']
if not pin['breaks_out'] or pin['moved_up'] != 10:
    problems.append('relicad-pin.svg: the pin should move by 10 and break out of the round end when nothing follows it')
script_lines = [line.split('#')[0].rstrip() for line in (ROOT / 'scripts/cad_script_example.py').read_text().split('part = (')[1].split('\n)')[0].splitlines() if line.split('#')[0].strip()]
page_code = unescape(re.search(r'<pre class="urdf-code"><code>import cadquery as cq(.*?)</code></pre>', EDITING_PAGE, re.S).group(1))
page_lines = [line.split('#')[0].rstrip() for line in page_code.split('part = (')[1].split('\n)')[0].splitlines() if line.split('#')[0].strip()]
if script_lines != page_lines:
    problems.append('the CAD script printed in the LLM4CAD-Editor section is not scripts/cad_script_example.py')
table, plate_size = drawn['recipe-table.svg'], examples['plate']['dimensions']
if table['plate'] != [plate_size['length'], plate_size['width'], plate_size['thickness']] or table['hole_across'] != 2 * plate_size['hole_radius']:
    problems.append('recipe-table.svg is not drawn with the sizes of the plate that the kernel built')
for wanted, what in ((f'In "{table["circle"]}"', 'the numbers of the Circle row'), (f'The plate is {table["plate"][0]:g} by {table["plate"][1]:g}', 'the size of the plate in the table'),
                     (f'So the hole is {table["hole_across"]:g} across', 'the width of the hole'), (f'pushed up: {table["plate"][2]:g}.', 'the depth of the extrude row')):
    need(wanted, what, EDITING_PAGE)
if drawn['equal-rule.svg']['today'] != 5.0 or not drawn['equal-rule.svg']['dragged'] > drawn['equal-rule.svg']['today']:
    problems.append('equal-rule.svg: the two holes must start equal and one must be dragged wider')
need('id="dip-who-decides"', 'the table of who decides what in the rule step of DIP-CAD', EDITING_PAGE)
need('id="why-not-a-click"', 'the paragraph on letting a person click a link', EDITING_PAGE)
need('id="why-not-a-rule"', 'the paragraph on why a fixed rule cannot link equal values', EDITING_PAGE)
rocker = drawn['rocker-example.svg']
for name in ('hub', 'fork_boss', 'bore', 'counterbore', 'boss', 'fork_hole', 'small_hole', 'pattern_circle'):
    need(f'diameter {rocker[name]:g}', f'the {name} diameter of the drawn rocker, in the list of what the kernel finds', EDITING_PAGE)
need(f"a distance of {rocker['axis_distance']:g} between two axes", 'the axis distance of the drawn rocker', EDITING_PAGE)
need('The body, the heights, and the place of each feature are made up', 'the sentence that says the drawn rocker is not the paper\'s part', EDITING_PAGE)
in_out = drawn['static-in-out.svg']
if not in_out['today'] < in_out['wider'] < in_out['stop'] or in_out['today'] != drawn['slider-demo.html'].get('today', in_out['today']):
    problems.append('static-in-out.svg: the second slider setting is not inside the range of the slider')
need(f"With the hole radius moved from {in_out['today']:.1f} to {in_out['wider']:.1f}", 'the two slider settings of the in-and-out picture', EDITING_PAGE)
need('The output is not a STEP file.', 'the sentence that says what the output of the Static paper is', EDITING_PAGE)
game = drawn['writing-task.svg']
if game['face_tokens'] != examples['plate']['faces']:
    problems.append('writing-task.svg: the number of face tokens is not the number of faces of the plate')
for wanted, what in ((f"<code>{game['line']}</code>", 'the line of code at which the writing task is shown'), (f"{game['line']}{game['answer']})", 'the same line in the code box of BrepCoder'),
                     (f"the right next piece is known: <code>{game['answer']}</code>", 'the right next piece in the writing task'), (f"it becomes {game['face_tokens']} tokens", 'the number of face tokens')):
    need(wanted, what, EDITING_PAGE)
steps, kernel_script = drawn['script-steps.svg'], examples['script_example']
if steps['lines'] != [line.strip() for line in script_lines] or [line['code'] for line in kernel_script['lines']] != steps['lines']:
    problems.append('script-steps.svg: the lines drawn are not the lines of scripts/cad_script_example.py; run export_cad_papers_examples.py and draw_cad_papers.py again')
if [steps['radius'], steps['height'], steps['faces_after_revolve'], steps['faces_after_fillet'], steps['fillet']] != [kernel_script['revolve']['radius'], kernel_script['revolve']['height'], kernel_script['revolve']['faces'], kernel_script['fillet']['faces'], kernel_script['fillet']['radius']]:
    problems.append('script-steps.svg: sizes or face counts differ from what the kernel computed')
if not (kernel_script['outline']['closed'] and kernel_script['outline']['kernel_corners_match'] and kernel_script['revolve']['is_valid'] and kernel_script['fillet']['is_valid']) or kernel_script['fillet']['new_faces'] != {'TORUS': 1}:
    problems.append('the example script does not build what the page says: a closed outline, a valid cylinder, and one new curved face after the fillet')
if drawn['named-faces.svg'] != {k: steps[k] for k in ('radius', 'height', 'fillet')}:
    problems.append('named-faces.svg is not drawn with the sizes of the example script')
for wanted, what in ((f"a valid solid with {steps['faces_after_fillet']} faces", 'the face count of the finished example part'), (f"with radius {steps['fillet']:g}", 'the fillet radius of the example script'),
                     (f'"The edge at height {steps["height"]:g}."', 'the height of the example part in the table of ways to point'), ('"Script" means recipe.', 'the sentence that says a script is a recipe')):
    need(wanted, what, EDITING_PAGE)
for section_id in ('general-shapes', 'cad-kernel', 'recipe', 'recipe-general', 'recipe-shape', 'recipe-program', 'recipe-layers', 'sketch-extrude-only', 'recipe-formats', 'brep', 'brep-general', 'brep-shape', 'step-file',
                   'two-forms-compared', 'valid-two-ways', 'no-recipe-editable', 'input-forms', 'picture-dictionary', 'rules-words', 'moves-words', 'words', 'word-slider', 'word-script', 'which-is-the-kernel', 'fusion-360'):
    if f'id="{section_id}"' not in WORDS_PAGE:
        problems.append(f'the definitions page has no anchor "{section_id}"')
for section_id in ['works-today', 'open-problems', 'gap-links', 'kernel-enough'] + [g['id'] for g in data['open_problems']['groups']]:
    if f'id="{section_id}"' not in OPEN_PAGE:
        problems.append(f'the page on unsolved problems has no anchor "{section_id}"')
# the open problems: the tables and the map are filled from one list, and the page says how up to date it is
open_list = [r for g in data['open_problems']['groups'] for r in g['rows']]
if [r['number'] for r in open_list] != list(range(1, len(open_list) + 1)) or drawn['open-problems-map.svg']['names'] != [r['name'] for r in open_list] or drawn['open-problems-map.svg']['meet'] != data['open_problems']['meet']:
    problems.append('open problems: the numbers, the names in the map, or the three that meet do not match scripts/cad_papers.json; run draw_cad_papers.py again')
for r in open_list:
    need(f'<th>{r["number"]}. {r["name"]}</th>', f'open problem {r["number"]} in its table', OPEN_PAGE)
need(f"Up to date: {data['open_problems']['as_of']}.", 'the line that says how up to date the open problems are', OPEN_PAGE)
for old_line in ('This is a reading of the papers', 'This table is a reading of the papers'):
    if old_line in raw:
        problems.append(f'the line "{old_line} ..." was to be removed')
for word in [name for group in drawn['rules-dictionary.svg']['words'].values() for name in group] + drawn['more-moves.svg']['words']:
    if word not in manifest_titles.get('rules-dictionary.svg', '') + manifest_titles.get('more-moves.svg', ''):
        problems.append(f'picture dictionary: "{word}" is not described in the picture text')
for page, text_ in sources.items():
    if '<!--CHG' in text_ or '<!--/CHG' in text_:
        problems.append(f'{page}: a change mark was left in the page')
if 'id="try-a-slider"' not in EDITING_PAGE or 'type="range"' not in EDITING_PAGE or EDITING_PAGE.count('data-o="1" ') != drawn['slider-demo.html']['holes'] + 1:
    problems.append('Part 4: the slider that can be dragged is missing')

# every paper is cited in its own section and in the summary table, and every arXiv link to a work
# that is in the reference file is cited on the page that links to it
bib = (ROOT / 'book/references.bib').read_text()
key_by_arxiv = {eprint: key for key, eprint in re.findall(r'@\w+\{([^,\s]+),(?:(?!\n@).)*?eprint\s*=\s*\{([^}]+)\}', bib, re.S)}
for paper in data['papers']:
    marker = '{{cite:' + key_by_arxiv.get(paper['arxiv_id'], 'no entry in references.bib') + '}}'
    match = re.search(rf'<section id="{re.escape(paper["id"])}" data-title="[^"]*">(.*?)</section>', raw, re.S)
    if not match or f'arXiv:{paper["arxiv_id"]}</a>{marker}' not in match.group(1):
        problems.append(f'{paper["name"]}: its section does not cite it after the arXiv link')
    if f'{paper["name"]}</a>{marker}</th>' not in sources['cad-papers.html']:
        problems.append(f'{paper["name"]} is not cited in the summary table')
for name, html in sources.items():
    for arxiv_id in sorted(set(re.findall(r'href="https://arxiv\.org/abs/([0-9.]+)"', html))):
        if arxiv_id in key_by_arxiv and '{{cite:' + key_by_arxiv[arxiv_id] + '}}' not in html:
            problems.append(f'{name} links to arXiv:{arxiv_id} but does not cite it')
    for key in re.findall(r'\{\{cite:([^}]+)\}\}', html):
        if not re.search(r'@\w+\{%s,' % re.escape(key), bib):
            problems.append(f'{name} cites {key}, which is not in references.bib')

if problems:
    sys.exit('cad-papers page check failed:\n- ' + '\n- '.join(problems))
print(f'cad-papers page: {len(data["papers"])} papers and {len(data["editing_papers"])} editing papers, {len(manifest["figures"])} figures, and all quoted values match the generated data')
if waiting_for_bibtex:
    print(f'  {len(waiting_for_bibtex)} editing papers have no entry in book/references.bib yet, so their sections carry no citation mark: ' + ', '.join(waiting_for_bibtex))
