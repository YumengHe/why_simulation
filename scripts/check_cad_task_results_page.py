#!/usr/bin/env python3
"""Check that the Task results pages (2.4.D and its three parts) agree with their data.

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
PAGES = ['cad-task-results.html', 'cad-task-results-recipe.html', 'cad-task-results-brep.html', 'cad-task-results-gpt.html']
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
recipe, brep, gpt = 'cad-task-results-recipe.html', 'cad-task-results-brep.html', 'cad-task-results-gpt.html'
shares = [percent(p['usable'], p['tries']) for p in data['papers'] if p['form'] == 'recipe']
need(f'{min(shares)}% to {max(shares)}%', 'range of the recipe papers', 'cad-task-results.html')
shares = [percent(p['usable'], p['tries']) for p in data['papers'] if p['form'] == 'brep']
need(f'The five B-rep papers gave {min(shares)}% to {max(shares)}%', 'range of the B-rep papers', 'cad-task-results.html')
words = {8: 'Eight', 9: 'Nine', 10: 'Ten', 11: 'Eleven', 12: 'Twelve', 13: 'Thirteen'}
need(f'{words[len(data["papers"])]} of the thirteen papers could be run', 'number of papers that were run', 'cad-task-results.html')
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

# ---- AutoBrep
p = papers['autobrep']
same(p['usable'] + p['flawed'] + p['nothing'], p['tries'], 'AutoBrep outcomes add up')
same(p['checks']['file_saved'], p['usable'] + p['flawed'], 'AutoBrep saved files')
same(p['checks']['sealed'], p['usable'], 'AutoBrep sealed solids')
same(sum(p['flawed_because'].values()), p['flawed'], 'AutoBrep flaws add up')
same(p['checks']['file_saved'] - p['checks']['kernel_check_passed'], p['flawed_because']['kernel_check_failed'], 'AutoBrep kernel check')
old = papers['brepgen']
need(f"A usable solid {p['usable']} of {p['tries']} ({percent(p['usable'], p['tries'])}%) {old['usable']} of {old['tries']} ({percent(old['usable'], old['tries'])}%)", 'AutoBrep next to BrepGen', brep)
need(f"A solid with a flaw {p['flawed']} of {p['tries']} {old['flawed']} of {old['tries']}", 'AutoBrep flawed', brep)
need(f"Nothing {p['nothing']} of {p['tries']} {old['nothing']} of {old['tries']}", 'AutoBrep nothing', brep)
need(f"middle value {p['faces']['middle']} {p['brepgen_middle_faces']}", 'AutoBrep faces', brep)
for label, key in [('saved at all', 'file_saved'), ("own check passed", 'kernel_check_passed'), ('its surface is sealed', 'sealed')]:
    need(f"{label} {p['checks'][key]} of {p['tries']}", 'AutoBrep checks', brep)
flaws = p['flawed_because']
need(f"In {flaws['kernel_check_failed']} of the {p['flawed']} the kernel's own check failed. In {flaws['not_one_solid']} the faces did not close up into a solid. In {flaws['gap']} there was a solid", 'AutoBrep flaws', brep)
need(f"The plainest saved part has {p['faces']['fewest']} faces, and the largest has {p['faces']['most']}", 'AutoBrep faces', brep)
need(f"{p['checks']['file_saved']} of {p['tries']} against BrepGen's {old['checks']['file_saved']} of {old['tries']}", 'AutoBrep saved files next to BrepGen', brep)
need(f"about {p['faces']['middle']} faces where BrepGen's have about {p['brepgen_middle_faces']}", 'AutoBrep faces in the overview', 'cad-task-results.html')

# ---- CADDreamer
p = papers['caddreamer']
same(p['file_written'], p['usable'], 'CADDreamer: every written file closed after joining')
need(f"then a rough shape {p['first_steps_worked']} of {p['tries']}", 'CADDreamer first steps', brep)
need(f"A part file was written {p['file_written']} of {p['tries']}", 'CADDreamer files', brep)
need(f"{p['closed_without_joining']} of {p['tries']}. The program never joins the faces", 'CADDreamer without joining', brep)
need(f"Closed solid after our joining step {p['usable']} of {p['tries']}", 'CADDreamer after joining', brep)
need(f"{p['faces']['fewest']} to {p['faces']['most']}, with {p['faces']['middle']} in the middle", 'CADDreamer faces', brep)
need(f"The {p['compared']} results that have an intended part were then at a distance of {p['distance_after_turning']} from it", 'CADDreamer distance', brep)
need(f"gave nothing: {p['tries'] - p['file_written']} of {p['tries']}", 'CADDreamer failures', brep)

# ---- B-repLer
p = papers['b-repler']
same(p['all_tries']['tries'], p['tries'] * p['tries_each'], 'B-repLer tries')
need(f"Edits whose first try is a usable solid {p['usable']} of {p['tries']}", 'B-repLer first try', brep)
need(f"the authors' way of counting {p['any_of_eight']} of {p['tries']}", 'B-repLer any try', brep)
need(f"{p['all_tries']['usable']} of {p['all_tries']['tries']} ({percent(p['all_tries']['usable'], p['all_tries']['tries'])}%)", 'B-repLer all tries', brep)
need(f"middle value {p['distance']}. The authors report about {p['authors']['distance']}", 'B-repLer distance', brep)
need(f"{p['any_of_eight']} of {p['tries']} edits against their {p['authors']['valid']}%", "B-repLer against the authors' number", brep)
need(f"already at {p['distance_untouched']} from the reference", 'B-repLer untouched part', brep)
need(f"only {p['closer_than_untouched'][0]} of {p['closer_than_untouched'][1]} edits", 'B-repLer closer than untouched', brep)
need(f"With all {p['tries_each']} tries: {p['any_of_eight']} of {p['tries']} ({percent(p['any_of_eight'], p['tries'])}%)", 'B-repLer in the overview', 'cad-task-results.html')
edits = json.loads((TEXTS / 'brepler_texts.json').read_text())
for letter, item in edits.items():
    need(f'{letter} "{item["prompt"]}"', f'B-repLer task {letter}', brep)
    need(f"Distance {item['distance']:.3f}.", f'B-repLer distance {letter}', brep)

# ---- the two tools that prompt GPT
tools = {t['id']: t for t in data['gpt_tools']}
t = tools['cad-assistant']
for kind, label in [('sketch', 'flat sketches'), ('solid', 'solid parts')]:
    count = f"{t[kind]['right']} of {t[kind]['asked']} ({percent(t[kind]['right'], t[kind]['asked'])}%)"
    need(count, f'CAD-Assistant {label}', gpt)
    need(count, f'CAD-Assistant {label}', 'cad-task-results.html')
need(f"What the authors report {t['sketch']['paper']}% {t['solid']['paper']}%", "CAD-Assistant authors' numbers", gpt)
need(f"It got {t['blind_trial'][0]} of {t['blind_trial'][1]} questions right. With the pictures working it got {t['seeing_trial'][0]} of {t['seeing_trial'][1]}", 'CAD-Assistant trial', gpt)
need(f"Built on {t['model']}", 'CAD-Assistant model', gpt)
t = tools['cadialogue']
for model, label in [('gpt41', 'GPT-4.1'), ('gpt4o', 'GPT-4o')]:
    m = t[model]
    same(m['first_try'] + m['after_fix'] + m['never'], t['descriptions'], f'CADialogue {label} programs add up')
    same(sum(whole for _, whole in m['by_level']), t['descriptions'], f'CADialogue {label} levels add up')
    same(sum(part for part, _ in m['by_level']), m['sound'], f'CADialogue {label} sound results add up')
    need(f"{m['sound']} of {t['descriptions']} ({percent(m['sound'], t['descriptions'])}%)", f'CADialogue {label}', 'cad-task-results.html')
a, b = t['gpt41'], t['gpt4o']
n = t['descriptions']
need(f"on the first try {a['first_try']} of {n} {b['first_try']} of {n}", 'CADialogue first try', gpt)
need(f"after a repair {a['after_fix']} of {n} {b['after_fix']} of {n}", 'CADialogue repairs', gpt)
need(f"three repairs {a['never']} of {n} {b['never']} of {n}", 'CADialogue never ran', gpt)
need(f"closed solids {a['sound']} of {n} ({percent(a['sound'], n)}%) {b['sound']} of {n} ({percent(b['sound'], n)}%)", 'CADialogue sound results', gpt)
need(' '.join(', '.join(f'{part} of {whole}' for part, whole in m['by_level']) for m in (a, b)), 'CADialogue levels', gpt)
need(f"About {a['looks_right']} of {n} ({percent(a['looks_right'], n)}%)", 'CADialogue by eye', gpt)
need(f"{a['one_solid']} of the {a['sound']} results are exactly one solid", 'CADialogue one solid', gpt)
need(f"{a['three_runs_first_try'][0]}, {a['three_runs_first_try'][1]}, and {a['three_runs_first_try'][2]} times", 'CADialogue three runs', gpt)
same(a['three_runs_first_try'][-1], a['first_try'], 'CADialogue: the table shows the last run')
for tool in data['gpt_tools']:
    if f'<section id="{tool["id"]}"' not in sources[gpt]:
        problems.append(f'{tool["name"]} has no section on {gpt}')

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
turns = [item for item in manifest if 'still' in item]
same(sorted(item['paper'] for item in turns), sorted([p['id'] for p in data['papers']] + ['cadialogue']), 'a turning picture for every paper or tool that makes a solid')
need('360 degrees in 36 steps of 10 degrees', 'what a turning picture is', 'cad-task-results.html')
shown = json.loads((TEXTS / 'turn_sources.json').read_text())
if any(len(files) != 5 for files in shown.values()) or len(shown) != len(turns):
    problems.append('turn_sources.json should list five results for each turning picture')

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
    if 'still' in item:                         # a turning picture: one full turn, and a still for print and for less motion
        still = ASSETS / item['still']
        if not still.exists() or hashlib.sha256(still.read_bytes()).hexdigest() != item['still_sha256']:
            problems.append(f'{item["still"]} is missing or changed since the manifest was written')
        fallback = '<source media="(prefers-reduced-motion: reduce), print" srcset="assets/cad-task-results/%s"><img src="assets/cad-task-results/%s"' % (item['still'], item['file'])
        if fallback not in raw:
            problems.append(f'{item["file"]}: the page does not offer {item["still"]} for print and for less motion')
        if item['frames'] != 36 or 'turning once all the way around' not in tags[0]:
            problems.append(f'{item["file"]}: it should be one full turn in 36 steps, and its alt text should say that it turns')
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
print(f'cad-task-results pages: {len(data["papers"])} papers and {len(data["gpt_tools"])} GPT tools tested, {len(manifest)} pictures, {len(turns)} of them turning, and all quoted counts and tasks match the data')
