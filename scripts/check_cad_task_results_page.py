#!/usr/bin/env python3
"""Check that the Task results pages (2.4.D and its two parts) agree with their data.

Run after prepare_cad_task_results.py. It compares the pages with
cad_task_results.json (the counts of the test), with the picture manifest
(every picture is used once, sizes and checksums match) and with the texts
that the test server saved next to its pictures (each task quoted on a page is
a task that was really given to a model).
"""
from pathlib import Path
from html import unescape
import hashlib, json, re, sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'book/assets/cad-task-results'
TEXTS = ROOT / 'scripts/cad_task_results/data'
PAGES = ['cad-task-results.html', 'cad-task-results-recipe.html', 'cad-task-results-brep.html']
OTHER_CAD_PAGES = ['cad.html', 'cad-equations.html', 'cad-papers.html', 'cad-papers-recipe.html', 'cad-papers-brep.html', 'cad-papers-moving.html', 'cad-papers-editing.html', 'cad-definitions.html', 'cad-open-problems.html']
sources = {name: (ROOT / 'book/chapters' / name).read_text() for name in PAGES}
data = json.loads((ROOT / 'scripts/cad_task_results.json').read_text())
manifest = json.loads((ASSETS / 'manifest.json').read_text())['figures']
problems = []


def plain(html):
    """Page text with tags removed and white space folded, as a reader sees it."""
    return ' '.join(unescape(re.sub(r'<[^>]+>|\{\{cite:[^}]*\}\}', ' ', html)).split())


texts = {name: plain(html) for name, html in sources.items()}
everything = ' '.join(texts.values())


def percent(part, whole):
    return int(100 * part / whole + 0.5)


def need(fragment, why, where=None):
    haystack = texts[where] if where else everything
    if ' '.join(fragment.split()) not in haystack:
        problems.append(f'{why}: {where or "the pages"} do not contain {fragment!r}')


def same(a, b, why):
    if a != b:
        problems.append(f'{why}: {a!r} is not {b!r}')


# ---- every tested paper: a section on its page, and the same headline count on its page and in the overview
papers = {p['id']: p for p in data['papers']}
for p in data['papers']:
    if f'<section id="{p["id"]}"' not in sources[p['page']]:
        problems.append(f'{p["name"]} has no section on {p["page"]}')
    headline = f"{p['usable']} of {p['tries']} ({percent(p['usable'], p['tries'])}%)"
    need(headline, f'{p["name"]} headline', p['page'])
    need(headline, f'{p["name"]} headline', 'cad-task-results.html')
    if p['built_on'].lower() not in texts[p['page']].lower():
        problems.append(f'{p["name"]}: {p["page"]} does not name the model it is built on, {p["built_on"]}')
recipe, brep = 'cad-task-results-recipe.html', 'cad-task-results-brep.html'
shares = [percent(p['usable'], p['tries']) for p in data['papers'] if p['form'] == 'recipe']
need(f'{min(shares)}% to {max(shares)}%', 'range of the recipe papers', 'cad-task-results.html')
tries = [p['tries'] for p in data['papers']]
need(f'between {min(tries)} and {max(tries)} tries', 'size of the tests', 'cad-task-results.html')

for part, whole, share in re.findall(r'(\d+) of (\d+) \((\d+)%\)', everything):
    same(int(share), percent(int(part), int(whole)), f'percentage of {part} of {whole}')

# ---- FlexCAD
p = papers['flexcad']
same(sum(b['usable'] for b in p['by_blank']), p['usable'], 'FlexCAD usable solids add up')
same(sum(b['tries'] for b in p['by_blank']), p['tries'], 'FlexCAD tries add up')
same(sum(b['same_as_original'] for b in p['by_blank']), p['same_as_original'], 'FlexCAD unchanged results add up')
for b in p['by_blank']:
    need(f"{b['blank']} {b['usable']} of {b['tries']} {b['same_as_original']} of {b['tries']}", 'FlexCAD table row', recipe)
need(f"Only {p['same_as_original']} of {p['tries']} results", 'FlexCAD unchanged results', recipe)

# ---- CADFusion
p = papers['cadfusion']
same(p['descriptions'] * p['tries_each'], p['tries'], 'CADFusion tries')
five = p['five_answers']
same(five['nearly_the_same'] + five['somewhat_different'] + five['clearly_different'], five['compared'], 'CADFusion five answers add up')
for label, key in [('All nearly the same shape', 'nearly_the_same'), ('Somewhat different', 'somewhat_different'), ('Clearly different shapes', 'clearly_different')]:
    need(f"{label} {five[key]} of {five['compared']}", 'CADFusion five answers', recipe)
need(f"{p['descriptions_with_a_usable_solid']} of {p['descriptions']}", 'CADFusion descriptions with a usable solid', recipe)
need(f"a distance of {papers['futurecad']['distance']} against {p['distance']}", 'FutureCAD against CADFusion', recipe)

# ---- CAD-Editor
p = papers['cad-editor']
need(f"Results that left the part unchanged {p['unchanged']} of {p['tries']}", 'CAD-Editor unchanged', recipe)
need(f"Results identical to the reference edit {p['identical_to_reference']} of {p['tries']}", 'CAD-Editor identical', recipe)
need(f"half of the {p['looked_at_by_eye']} that we looked at", 'CAD-Editor by eye', recipe)

# ---- cadrille
p = papers['cadrille']
words = p['from_words']
need(f"{p['points']} points", 'cadrille points', recipe)
need(f"{words['usable']} of {words['tries']} ({percent(words['usable'], words['tries'])}%)", 'cadrille from words', recipe)
need(f"Average overlap with the true part {p['overlap']}% {words['overlap']}%", 'cadrille overlap', recipe)
need(f"worst of the {p['compared_for_pictures']} results", 'cadrille pictures', recipe)
need(f"{p['overlap']}% on average", 'cadrille overlap', 'cad-task-results.html')

# ---- FutureCAD
p = papers['futurecad']
same(p['descriptions'] * p['tries_each'], p['tries'], 'FutureCAD tries')
moves = p['richer_moves']
same(moves['revolve'] + moves['fillet'] + moves['shell'] + moves['chamfer'], moves['answers'], 'FutureCAD richer moves add up')
need(f"{moves['answers']} of {p['tries']}: revolve {moves['revolve']}, fillet {moves['fillet']}, shell {moves['shell']}, chamfer {moves['chamfer']}", 'FutureCAD richer moves', recipe)
need(f"{p['descriptions_with_a_usable_solid']} of {p['descriptions']}", 'FutureCAD descriptions with a usable solid', recipe)
need(f"{p['intended_with_richer_move']} of the {p['descriptions']} intended parts", 'FutureCAD intended parts', recipe)
need(f"for {p['carried_over']} of those {p['intended_with_richer_move']}", 'FutureCAD carried over', recipe)
need(f"{p['revolve_carried'][0]} of {p['revolve_carried'][1]} cases", 'FutureCAD revolve', recipe)
need(f"{p['fillet_chamfer_carried'][0]} of {p['fillet_chamfer_carried'][1]} cases", 'FutureCAD fillet and chamfer', recipe)
need(f"{moves['answers']} of {p['tries']} answers, and {moves['revolve']} of those {moves['answers']} were a revolve", 'FutureCAD moves in the overview', 'cad-task-results.html')

# ---- CADENA
p = papers['cadena']
same(p['failures']['no_result'] + p['failures']['not_closed'], p['tries'] - p['usable'], 'CADENA failures add up')
need(f"The {p['tries'] - p['usable']} failures {p['failures']['no_result']} gave no result, and {p['failures']['not_closed']} were not closed solids", 'CADENA failures', recipe)
need(f"{p['overlap']}%. Half of the parts are above 90%", 'CADENA overlap', recipe)
need(f"up to {p['most_moves']} moves", 'CADENA moves', recipe)

# ---- BrepGen
p = papers['brepgen']
same(p['usable'] + p['flawed'] + p['nothing'], p['tries'], 'BrepGen outcomes add up')
same(p['checks']['file_saved'], p['usable'] + p['flawed'], 'BrepGen saved files')
same(p['checks']['sealed'], p['usable'], 'BrepGen sealed solids')
same(sum(p['nothing_because'].values()), p['nothing'], 'BrepGen reasons add up')
need(f"A solid with a flaw {p['flawed']} of {p['tries']}", 'BrepGen flawed', brep)
need(f"Nothing {p['nothing']} of {p['tries']}", 'BrepGen nothing', brep)
for label, key in [('saved at all', 'file_saved'), ('faces that do not meet.', 'kernel_check_passed'), ('with no gaps', 'sealed')]:
    need(f"{label} {p['checks'][key]} of {p['tries']}", 'BrepGen checks', brep)
because = p['nothing_because']
need(f"In {because['corners']} of the {p['nothing']} the corners did not line up. In {because['edges']} the edges did not. In {because['not_closed']} the pieces", 'BrepGen reasons', brep)
need(f"{p['usable']} of {p['checks']['file_saved']}", 'BrepGen sound once saved', brep)
need(f"{p['usable_with_six_faces']} of the {p['usable']} usable solids have only 6 faces", 'BrepGen simple results', brep)
need(f"{p['rerun_for_pictures']['tries']} new tries, of which {p['rerun_for_pictures']['nothing']} gave nothing", 'BrepGen second run', brep)
caption = json.loads((TEXTS / 'failcap.json').read_text())['cap']
if f"{p['rerun_for_pictures']['tries']} new attempts, {p['rerun_for_pictures']['nothing']} produced nothing" not in caption:
    problems.append('BrepGen second run does not match the caption saved on the server')

# ---- NURBGen
p = papers['nurbgen']
need(f"{p['rebuilt']} of {p['tries']}. {p['cut_off']} were cut off", 'NURBGen rebuilt', brep)
need(f"check {p['kernel_check_passed']} of {p['tries']}", 'NURBGen kernel check', brep)
need(f"{p['closed_without_joining']} of {p['tries']}. The program never joins", 'NURBGen without joining', brep)
need(f"intended parts {p['intended_parts_closed_after_joining']} of {p['tries']}", 'NURBGen intended parts', brep)
need(f"The typical distance is {p['distance']}, in the same range as FutureCAD's {papers['futurecad']['distance']}", 'NURBGen distance', brep)

# ---- the tasks quoted on the pages are tasks that were really given
saved = json.loads((TEXTS / 'texts.json').read_text())
clean = lambda s: ' '.join(s.replace('\u00a0', ' ').split()).lstrip(', ')
for group in ('cadfusion', 'cadeditor'):
    for key, sentence in saved[group].items():
        need(f'"{clean(sentence)}"', f'{group} task {key}', recipe)
need(f'"{clean(saved["cadfusion_varied"])}"', 'CADFusion varied task', recipe)
start = clean(saved['cadrille_description'])[:300]
need(start[:start.rindex(' via ') + 4], 'cadrille description', recipe)
code = re.search(r'<pre class="urdf-code"><code>(import cadquery.*?)</code></pre>', sources[recipe], re.S)
if not code or ''.join(unescape(code.group(1)).split()) != ''.join(saved['cadrille_program'].split()):
    problems.append("cadrille's code on the page is not the code that the model wrote")
future = json.loads((TEXTS / 'futurecad_texts.json').read_text())
for letter, item in future.items():
    need(f'{letter} "{clean(item["overall"])}"', f'FutureCAD task {letter}', recipe)
    need(f"Distance {float(item['cd_x1000']):.1f}.", f'FutureCAD distance {letter}', recipe)
need(f'"{clean(future["C"]["detail"])}"', 'FutureCAD long description', recipe)
nurb = json.loads((TEXTS / 'nurbgen_texts.json').read_text())
for letter, item in nurb.items():
    need(f'{letter} "{clean(item["caption"])}"', f'NURBGen task {letter}', brep)
    distance = float(item['cd_x1000'])
    need(f"{item['faces']} faces. Distance {distance:.2f}." if distance < 1 else f"{item['faces']} faces. Distance {distance:.1f}.", f'NURBGen result {letter}', brep)
picks = json.loads((TEXTS / 'batch2_picks.json').read_text())
overlaps = [f'{overlap:.0f}%' for _, _, overlap in picks['cadena_examples']]
need(f"{', '.join(overlaps[:-1])}, and {overlaps[-1]} overlap", 'CADENA example overlaps', recipe)

# ---- papers with no result yet
section = re.search(r'<section id="not-tested".*?</section>', sources['cad-task-results.html'], re.S).group(0)
for item in data['not_tested']:
    if f'{item["page"]}#{item["id"]}' not in section:
        problems.append(f'{item["name"]} is missing from the list of papers not tested yet')
    if item['code'] and item['code'] not in section:
        problems.append(f'{item["name"]}: its code link is missing')
same(len(data['papers']) + len(data['not_tested']), 13, 'tested and not tested papers')

# ---- every paper is cited where it is named: its result section, and the overview's two tables
bib = (ROOT / 'book/references.bib').read_text()
key_by_arxiv = {eprint: key for key, eprint in re.findall(r'@\w+\{([^,\s]+),(?:(?!\n@).)*?eprint\s*=\s*\{([^}]+)\}', bib, re.S)}
arxiv = {p['id']: p['arxiv_id'] for p in json.loads((ROOT / 'scripts/cad_papers.json').read_text())['papers']}
for item in data['papers'] + data['not_tested']:
    marker = '{{cite:' + key_by_arxiv.get(arxiv[item['id']], 'no entry in references.bib') + '}}'
    if marker not in sources['cad-task-results.html']:
        problems.append(f'{item["name"]} is not cited on cad-task-results.html')
    if 'usable' in item:
        section = re.search(r'<section id="%s".*?</section>' % re.escape(item['id']), sources[item['page']], re.S)
        if not section or marker not in section.group(0):
            problems.append(f'{item["name"]} is not cited in its section on {item["page"]}')

# ---- pictures: each one used once, with its real size and an alt text
raw = '\n'.join(sources.values())
for item in manifest:
    path = ASSETS / item['file']
    if not path.exists():
        problems.append(f'{item["file"]} is missing')
        continue
    tags = re.findall(r'<img src="assets/cad-task-results/%s"([^>]*)>' % re.escape(item['file']), raw)
    if len(tags) != 1:
        problems.append(f'{item["file"]} is used {len(tags)} times')
        continue
    if f'width="{item["width"]}" height="{item["height"]}"' not in tags[0]:
        problems.append(f'{item["file"]}: width and height on the page do not match the picture')
    alt = re.search(r'alt="([^"]*)"', tags[0])
    if not alt or len(alt.group(1)) < 40:
        problems.append(f'{item["file"]}: alt text is missing or too short')
    if 'sha256' in item and hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
        problems.append(f'{item["file"]} changed since the manifest was written')
    if 'shares' in item:
        same(item['shares'], {p['id']: percent(p['usable'], p['tries']) for p in data['papers']}, 'chart of usable solids')
    script = ROOT / 'scripts' / item['script']
    if not script.exists():
        problems.append(f'{item["file"]}: the script {item["script"]} is not in the repository')
listed = {item['file'] for item in manifest}
for name in re.findall(r'<img src="assets/cad-task-results/([^"]+)"', raw):
    if name not in listed:
        problems.append(f'{name} is on a page but not in the manifest')

# ---- links between the CAD pages point at something that exists
anchors = {}
for name in PAGES + OTHER_CAD_PAGES:
    path = ROOT / 'book/chapters' / name
    if path.exists():
        anchors[name] = set(re.findall(r'\bid="([^"]+)"', path.read_text()))
for name, html in sources.items():
    for target, anchor in re.findall(r'href="([a-z0-9-]*\.html)?#([^"]+)"', html):
        target = target or name
        if target in anchors and anchor not in anchors[target]:
            problems.append(f'{name}: link to {target}#{anchor} points at nothing')
for name in OTHER_CAD_PAGES:
    path = ROOT / 'book/chapters' / name
    if path.exists():
        for target, anchor in re.findall(r'href="(cad-task-results[a-z-]*\.html)#([^"]+)"', path.read_text()):
            if anchor not in anchors[target]:
                problems.append(f'{name}: link to {target}#{anchor} points at nothing')

if problems:
    print('\n'.join(problems))
    sys.exit(1)
print(f'cad-task-results pages: {len(data["papers"])} papers tested, {len(manifest)} pictures, and all quoted counts and tasks match the data')
