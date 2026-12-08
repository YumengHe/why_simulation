#!/usr/bin/env python3
"""Draw the 2D-to-3D lesson from analytic shapes and the shared cabinet.

Teaching illustrations, not application screenshots or reconstruction outputs.
Run with a Python environment containing numpy.
"""
from pathlib import Path
from html import escape
from types import SimpleNamespace
import math
import numpy as np
from shared_cabinet import mesh, PART_BY_NAME, part_triangles
from shared_cabinet_views import vector

OUT = Path(__file__).resolve().parents[1] / 'book/assets/2d-to-3d'
INK = '#24372d'
GREEN = '#21613e'
BLUE = '#5b8db8'
MUTED = '#626b65'
LINE = '#dce4df'


def text(x, y, value, size=20, color=INK, anchor='start', bold=False):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{600 if bold else 400}">{escape(value)}</text>'


def line(points, color=LINE, width=2, dash=False):
    return '<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in points) + f'" fill="none" stroke="{color}" stroke-width="{width}"' + (' stroke-dasharray="6 5"' if dash else '') + '/>'


def arrow(a, b):
    u = np.array(b, float) - a
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    return line([a, b], GREEN) + line([np.array(b)-10*u+5*v, b, np.array(b)-10*u-5*v], GREEN)


def rect(x, y, w, h, fill='#fff', stroke=LINE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}"/>'


def circle(x, y, r, fill='none', stroke=GREEN, width=2):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def save(name, title, body, height):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" width="960" height="{height}" role="img"><title>{escape(title)}</title><rect width="960" height="{height}" fill="white"/><g font-family="Arial, sans-serif">{body}</g></svg>')



def handle_model(n):
    parts = [p for name, p in PART_BY_NAME.items() if name.startswith('drawer-handle')]
    triangles = np.concatenate([part_triangles(p, n) for p in parts])
    return SimpleNamespace(triangles=triangles,
                           colors=np.concatenate([np.tile(p['color'], (4*n, 1)) for p in parts]),
                           names=np.concatenate([[p['name']]*(4*n) for p in parts]))


def tessellation():
    b = ''
    for i, (n, title, note) in enumerate([(None, 'CAD surface', 'Radius and length describe the grip.'), (8, 'Coarse mesh', '8 sides around this cross-section.'), (32, 'Finer mesh', '32 sides around this cross-section.')]):
        x = 160 + i*320
        b += text(x, 34, title, 23, GREEN, 'middle', True)
        b += circle(x, 134, 61, stroke='#b6cdbf')
        if n:
            pts = [(x+61*math.cos(t*2*math.pi/n), 134+61*math.sin(t*2*math.pi/n)) for t in range(n)]
            b += line(pts+[pts[0]], BLUE, 2.5)
            for px, py in pts:
                b += circle(px, py, 2.4, BLUE, BLUE, 1)
        else:
            b += circle(x, 134, 61, stroke=GREEN, width=3)
            b += line([(x,134),(x+61,134)],GREEN)
            b += text(x+28,122,'r',18,GREEN,'middle')
        b += vector(handle_model(n or 96), size=(960,460), center=(0,-.57,.53), scale=480, xy=(x,278), wire=n is not None)
        b += text(x, 365, note, 16, MUTED, 'middle')
    b += text(480,419,'Same intended handle. Different surface approximations.',22,INK,'middle',True)
    save('tessellation', 'A CAD handle and two mesh approximations of the same design', b, 452)


def camera_views():
    b = ''
    for i, (eye, title) in enumerate([((0,-6,0),'Front camera'),((3,-6,2.6),'Angled camera')]):
        x=240+i*480
        b += text(x,34,title,23,GREEN,'middle',True)
        b += rect(x-185,58,370,302)
        b += vector(mesh(n=24),eye=eye,scale=145,xy=(x,211))
    b += text(480,402,'One 3D cabinet → two 2D pictures',23,INK,'middle',True)
    save('camera-views','Two camera views rendered from the same cabinet geometry',b,435)


def scene():
    b=text(30,34,'SCENE CONTENTS',19,GREEN,bold=True)+text(690,34,'ARRANGED IN 3D',19,GREEN,'middle',True)
    b+=rect(30,58,360,58,'#eaf3ed')+text(50,95,'Cabinet scene',23,bold=True)
    entries=[('Cabinet','Body · drawer · door'),('Materials','Teal · blue · gold'),('Camera','Position and viewing direction'),('Light','Position and brightness')]
    for i,(name,detail) in enumerate(entries):
        y=140+i*81
        b+=line([(54,116 if i==0 else y-81),(54,y+24),(80,y+24)])
        b+=text(92,y+20,name,22,bold=True)+text(92,y+48,detail,17,MUTED)
    b+=arrow((410,248),(477,248))
    b+=vector(mesh(n=24),scale=137,xy=(716,243))
    # Simple camera and light symbols; dashed lines indicate their scene roles.
    b+=rect(496,342,65,40,'#eaf3ed',GREEN)
    b+='<path d="M561 352 L580 342 L580 382 L561 372Z" fill="#eaf3ed" stroke="'+GREEN+'"/>'
    b+=line([(583,360),(667,305)],GREEN,dash=True)
    b+=text(527,413,'Camera',18,MUTED,'middle')
    b+=circle(880,98,18,'#eaf3ed')
    for t in np.linspace(0,2*math.pi,8,endpoint=False):
        b+=line([(880+25*math.cos(t),98+25*math.sin(t)),(880+34*math.cos(t),98+34*math.sin(t))],GREEN)
    b+=line([(860,122),(797,185)],GREEN,dash=True)+text(880,159,'Light',18,MUTED,'middle')
    b+=text(480,490,'A scene keeps the pieces and how they work together.',22,INK,'middle',True)
    save('scene','A simplified scene hierarchy and its cabinet, camera, and light',b,520)


if __name__ == '__main__':
    tessellation()
    camera_views()
    scene()
    print('Generated three reproducible 2D-to-3D teaching figures.')
