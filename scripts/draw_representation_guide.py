#!/usr/bin/env python3
"""Deterministic chapter overview, conversion map, and time example.

All cabinet poses and samples are authored teaching illustrations.
Run with the project's numpy-enabled Python environment.
"""
from pathlib import Path
from html import escape
import numpy as np
from shared_cabinet import mesh
from shared_cabinet_views import vector
from draw_2d_to_3d import text, rect, line, circle, handle_model

OUT=Path(__file__).resolve().parents[1]/'book/assets/representation-guide'
GREEN='#21613e'; AMBER='#ad722d'; INK='#24372d'; MUTED='#667069'; BORDER='#dce4df'
def save(name,w,h,body,title):
 OUT.mkdir(parents=True,exist_ok=True)
 defs=f'<defs><marker id="green" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{GREEN}"/></marker><marker id="amber" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{AMBER}"/></marker></defs>'
 (OUT/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>{defs}<rect width="{w}" height="{h}" fill="white"/><g font-family="Arial, sans-serif">{body}</g></svg>')
def points(model,xy,scale=100,count=1600):
 rng=np.random.default_rng(27)
 tris=model.triangles
 area=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)
 ix=rng.choice(len(tris),count,p=area/area.sum())
 r=rng.random((count,2)); u=np.sqrt(r[:,0]); v=r[:,1]
 pts=(1-u[:,None])*tris[ix,0]+(u*(1-v))[:,None]*tris[ix,1]+(u*v)[:,None]*tris[ix,2]
 eye=np.array([3.,-6.,2.6]);eye/=np.linalg.norm(eye)
 right=np.cross([0,0,1],eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
 norm=np.cross(tris[ix,1]-tris[ix,0],tris[ix,2]-tris[ix,0])
 keep=(norm@eye)>0
 coords=(pts-np.array([0,-.2,0]))@np.array([right,-up]).T*scale+xy
 out=''
 for j in np.argsort(pts@eye):
  if not keep[j]:continue
  c='#'+''.join(f'{round(v*.8):02x}' for v in model.colors[ix[j]])
  out+=circle(*coords[j],1.5,c,c,.5)
 return out

def overview():
 b=text(26,32,'ONE CABINET · DIFFERENT DESCRIPTIONS',19,GREEN,bold=True)
 labels=[('A rendered picture','Pixels from one camera'),('Mesh','Vertices + faces'),('Point cloud','Sampled 3D positions'),('CAD handle','Surfaces + dimensions')]
 for i,(title,note) in enumerate(labels):
  x=120+i*240
  b+=text(x,79,title,22,INK,'middle',True)
  if i<2:b+=vector(mesh(n=12),scale=101,xy=(x,219),wire=i==1)
  elif i==2:b+=points(mesh(n=24),(x,219))
  else:
   b+=vector(handle_model(48),center=(0,-.57,.53),scale=300,xy=(x,212))
   b+=line([(x-80,268),(x+80,268)],GREEN)
   b+=line([(x-80,260),(x-80,276)],GREEN)+line([(x+80,260),(x+80,276)],GREEN)
   b+=text(x,296,'length',16,GREEN,'middle')
  b+=text(x,350,note,16,MUTED,'middle')
  if i<3:b+=line([(240*(i+1),65),(240*(i+1),370)],BORDER,1)
 b+=line([(26,395),(934,395)],BORDER)
 for x,title,ln1,ln2 in [(26,'SAVE','PNG / JPEG for images','OBJ / STL for meshes; STEP for CAD'),(346,'EDIT','Photoshop for 2D images','Blender for 3D scene work'),(666,'ORGANIZE','A layered 2D project','OpenUSD assets, references, layers')]:
  b+=text(x,431,title,16,GREEN,bold=True)+text(x,469,ln1,17)+text(x,499,ln2,16,MUTED)
 b+=text(480,549,'Representation → file format → software → scene',20,INK,'middle',True)
 save('overview',960,570,b,'From familiar image workflows to 3D representations')
def conversion():
 b=''
 curves=[('M240 140 C240 245 330 300 410 350',False),('M370 390 C100 360 85 210 120 140',True),('M630 350 C710 300 800 245 800 140',False),('M920 140 C980 270 900 360 670 390',True),('M410 480 C290 510 240 580 240 670',False),('M120 670 C80 550 180 470 370 435',False),('M670 435 C890 470 960 550 920 670',True),('M800 670 C800 580 710 510 630 480',True)]
 for path,dashed in curves:
  col=AMBER if dashed else GREEN; marker='amber' if dashed else 'green'
  b+=f'<path d="{path}" fill="none" stroke="{col}" stroke-width="3"'+(' stroke-dasharray="8 7"' if dashed else '')+f' marker-end="url(#{marker})"/>'
 def label(x,y,ln1,ln2,col):
  return rect(x-127,y-24,254,58,'#fff','#fff')+text(x,y,ln1,21,col,'middle',True)+text(x,y+26,ln2,17,MUTED,'middle')
 for args in [(300,218,'01 · Tessellation','CAD → mesh',GREEN),(176,313,'02 · Reverse design','mesh → CAD',AMBER),(745,218,'03 · Sampling','mesh → points',GREEN),(865,313,'04 · Surface fitting','points → mesh',AMBER),(295,548,'05 · Shape queries','mesh → field',GREEN),(155,617,'06 · Marching cubes','field → mesh',GREEN),(865,548,'07 · Splat fitting','mesh → Gaussians',AMBER),(740,617,'08 · Surface recovery','Gaussians → mesh',AMBER)]: b+=label(*args)
 for x,y,title,subtitle,accent in [(45,30,'CAD / B-rep','Bounded mathematical surfaces',False),(695,30,'Point cloud','Sampled positions',False),(370,350,'Mesh','Vertices + connected faces',True),(45,670,'SDF / Occupancy','Distance or inside / outside',False),(695,670,'3D Gaussians','Soft elements + appearance',False)]:
  h=130 if accent else 110
  b+=rect(x,y,300,h,'#edf5ef' if accent else '#fff',GREEN if accent else BORDER)
  b+=text(x+150,y+49,title,29,INK,'middle',True)+text(x+150,y+82,subtitle,17,MUTED,'middle')
 b+=line([(80,820),(135,820)],GREEN,3)+text(150,826,'Sample or evaluate geometry',17,MUTED)
 b+=line([(560,820),(615,820)],AMBER,3,True)+text(630,826,'Fit or infer a description',17,MUTED)
 save('conversion',1040,850,b,'Eight common routes between 3D representations')
def time():
 b=text(25,30,'ONE CAMERA · THREE TIMES',18,GREEN,bold=True)
 for i,(d,label) in enumerate([(0,'Closed'),(.3,'Partly open'),(.65,'Farther open')]):
  x=160+i*320
  b+=text(x,69,f't{i}',22,GREEN,'middle',True)
  b+=vector(mesh(n=24,drawer=d),scale=100,xy=(x,215))
  b+=text(x,360,label,20,INK,'middle',True)
 save('time',960,400,b,'The same cabinet at three authored times during drawer opening')
if __name__=='__main__':
 overview();conversion();time();print('Generated overview, conversion map, and time example.')
