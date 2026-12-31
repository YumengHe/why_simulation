#!/usr/bin/env python3
"""Pictures for the Task results pages (2.4.D and its three parts).

Two kinds of picture, both made by scripts:

1. Result pictures. They were drawn on the test server, from the solids that
   each run saved, by the scripts kept in scripts/cad_task_results/server/.
   The solids themselves stay on the server. This script only copies the
   finished PNG files into book/assets/cad-task-results/ under the names in
   cad_task_results.json, and records their size and checksum.

       python3 scripts/prepare_cad_task_results.py path/to/report/figs

   Without a path it leaves the copied pictures as they are and only checks
   that each one is present.

2. Turning pictures. Each one is a GIF of five results making one full turn
   (36 frames, 10 degrees apart), drawn on the test server by
   cad_task_results/server/make_web_gifs.py, with a still PNG of its first
   frame for print and for readers who switched motion off. They are copied
   the same way, from the web_gifs folder next to the folder of pictures.

3. The chart of usable solids. It is drawn here from the counts in
   cad_task_results.json.

Needs only the standard library.
"""
from pathlib import Path
from html import escape
import hashlib, json, struct, sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'book/assets/cad-task-results'
DATA = json.loads((ROOT / 'scripts/cad_task_results.json').read_text())
INK, MUTED, LINE, PAPER = '#292b29', '#69675f', '#dddcd4', '#fefdfb'
FORM = {'recipe': ('#528682', 'Writes a recipe'), 'brep': ('#a87a20', 'Writes a B-rep')}
W = 600


def percent(part, whole):
    """Whole percent, halves rounded up (40 of 64 is 62.5%, shown as 63%)."""
    return int(100 * part / whole + 0.5)


def png_size(path):
    head = path.read_bytes()[:24]
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit(f'{path} is not a PNG file')
    return struct.unpack('>II', head[16:24])


def gif_size(path):
    """Width, height and number of frames of a GIF, read from its blocks."""
    data = path.read_bytes()
    if data[:6] not in (b'GIF87a', b'GIF89a'):
        raise SystemExit(f'{path} is not a GIF file')
    width, height = struct.unpack('<HH', data[6:10])
    pos = 13 + (3 * 2 ** ((data[10] & 7) + 1) if data[10] & 0x80 else 0)
    frames = 0
    while pos < len(data) and data[pos] != 0x3B:
        if data[pos] == 0x2C:                       # one picture
            frames += 1
            flags = data[pos + 9]
            pos += 10 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0) + 1
        else:                                        # an extension block
            pos += 2
        while data[pos]:                             # its data, in sub-blocks
            pos += data[pos] + 1
        pos += 1
    return width, height, frames


def text(x, y, s, size=13, color=INK, anchor='start', bold=False):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{600 if bold else 400}">{escape(s)}</text>'


def usable_chart():
    """One bar per tested paper: the share of tries that gave a usable solid."""
    left, right, row = 148, 418, 30
    scale = (right - left) / 100
    body, y = '', 22
    rows = []
    for form in ('recipe', 'brep'):
        rows.append(('group', form))
        rows += [('paper', p) for p in DATA['papers'] if p['form'] == form]
    height = 22 + sum(34 if kind == 'group' else row for kind, _ in rows) + 84
    top, bottom = 12, height - 80
    for tick in (0, 25, 50, 75, 100):
        x = left + tick * scale
        body += f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom}" stroke="{LINE}" stroke-width="1" stroke-dasharray="3 4"/>'
        body += text(x, bottom + 18, f'{tick}%', 12, MUTED, 'middle')
    body += text((left + right) / 2, bottom + 38, 'Share of tries that gave a usable solid', 12.5, MUTED, 'middle')
    for kind, item in rows:
        if kind == 'group':
            color, label = FORM[item]
            body += text(16, y + 16, label, 14, color, bold=True)
            y += 34
            continue
        color = FORM[item['form']][0]
        share = percent(item['usable'], item['tries'])
        star = '*' if item.get('star') else ''
        body += text(left - 12, y + 15, item['name'], 13.5, INK, 'end', bold=True)
        body += f'<rect x="{left}" y="{y + 2}" width="{100 * scale:.1f}" height="18" rx="3" fill="#f3efe4"/>'
        body += f'<rect x="{left}" y="{y + 2}" width="{share * scale:.1f}" height="18" rx="3" fill="{color}"/>'
        body += text(right + 12, y + 15, f'{share}%{star}', 13.5, INK, bold=True)
        body += text(right + 56, y + 15, f"{item['usable']} of {item['tries']}", 12.5, MUTED)
        y += row
    starred = [p['name'] for p in DATA['papers'] if p.get('star')]
    if starred:
        body += text(16, height - 12, f"* {', '.join(starred)}: counted after a joining step that this test added.", 12, MUTED)
    count = {8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve', 13: 'thirteen'}[len(DATA['papers'])]
    title = f'Share of tries that gave a usable solid, for the {count} papers that were run'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img">'
           f'<title>{escape(title)}</title><rect width="{W}" height="{height}" fill="{PAPER}"/>'
           f'<g font-family="Arial, Helvetica, sans-serif">{body}</g></svg>\n')
    (OUT / 'usable-solids.svg').write_text(svg)
    return {'file': 'usable-solids.svg', 'width': W, 'height': height, 'script': 'prepare_cad_task_results.py',
            'shares': {p['id']: percent(p['usable'], p['tries']) for p in DATA['papers']}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    figures = []
    for item in DATA['figures']:
        target = OUT / item['file']
        if source:
            target.write_bytes((source / item['from']).read_bytes())
        if not target.exists():
            raise SystemExit(f"{target} is missing. Run again with the folder of pictures from the test server.")
        width, height = png_size(target)
        figures.append({'file': item['file'], 'width': width, 'height': height, 'paper': item['paper'],
                        'script': 'cad_task_results/server/' + item['script'],
                        'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    for item in DATA.get('turns', []):
        target, still = OUT / item['file'], OUT / item['still']
        if source:
            target.write_bytes((source / item['from']).read_bytes())
            still.write_bytes((source / item['from']).with_suffix('.png').read_bytes())
        if not target.exists() or not still.exists():
            raise SystemExit(f"{target} or its still picture is missing. Run again with the folder of pictures from the test server.")
        width, height, frames = gif_size(target)
        if (width, height) != png_size(still) or frames != item['frames']:
            raise SystemExit(f"{target}: its size or number of frames is not what cad_task_results.json says")
        figures.append({'file': item['file'], 'still': item['still'], 'width': width, 'height': height, 'frames': frames, 'paper': item['paper'],
                        'script': 'cad_task_results/server/' + item['script'],
                        'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                        'still_sha256': hashlib.sha256(still.read_bytes()).hexdigest()})
    figures.append(usable_chart())
    (OUT / 'manifest.json').write_text(json.dumps({'figures': figures}, indent=1) + '\n')
    print(f'{len(figures)} pictures in {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
