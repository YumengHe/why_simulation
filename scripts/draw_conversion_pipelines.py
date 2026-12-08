#!/usr/bin/env python3
"""Visual teaching steps for all eight representation conversions.

Uses the canonical cabinet handle. Samples are computed from its mesh;
field slices use the analytic SDF of the grip's circular cross-section.
Fitting and Gaussian views are authored illustrations, not model outputs.
"""
from pathlib import Path
from html import escape
import math
import numpy as np
from draw_2d_to_3d import handle_model, text, line, circle
from shared_cabinet_views import vector

OUT=Path(__file__).resolve().parents[1]/'book/assets/conversion-steps'
G='#21613e'; B='#5b8db8'; A='#ad722d'; INK='#24372d'; LIGHT='#dce4df'
CENTER=np.array([0,-.57,.53]); EYE=np.array([3.,-6.,2.6]);EYE/=np.linalg.norm(EYE)
RIGHT=np.cross([0,0,1],EYE);RIGHT/=np.linalg.norm(RIGHT);UP=np.cross(EYE,RIGHT)
PROJ=np.array([RIGHT,-UP]).T

def project(p,scale=435,xy=(170,170)):
 return (np.asarray(p)-CENTER)@PROJ*scale+xy

def save(name,body,title):
 OUT.mkdir(parents=True,exist_ok=True)
 defs='<defs><radialGradient id="blob"><stop offset="0" stop-color="#4d86ae" stop-opacity=".9"/><stop offset=".5" stop-color="#6193b6" stop-opacity=".55"/><stop offset="1" stop-color="#6193b6" stop-opacity="0"/></radialGradient></defs>'
 (OUT/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="340" height="300" viewBox="0 0 340 300" role="img"><title>{escape(title)}</title>{defs}<rect width="340" height="300" fill="#fff"/><g font-family="Arial,sans-serif">{body}</g></svg>')

def handle(n=32,wire=False,opacity=1):
 return vector(handle_model(n),center=CENTER,scale=435,xy=(170,170),wire=wire,opacity=opacity)

def samples(count=500):
 m=handle_model(32);t=m.triangles
 area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
 rng=np.random.default_rng(16)
 ix=rng.choice(len(t),count,p=area/area.sum()); r=rng.random((count,2));u=np.sqrt(r[:,0]);v=r[:,1]
 p=(1-u[:,None])*t[ix,0]+(u*(1-v))[:,None]*t[ix,1]+(u*v)[:,None]*t[ix,2]
 return p,project(p)

def dots(count=500,color=B,r=1.7):
 _,xy=samples(count)
 return ''.join(circle(x,y,r,color,color,.3) for x,y in xy)

def dim():
 b=handle(80)
 b+=line([(68,232),(270,232)],G,1.5)+line([(68,225),(68,239)],G,1.5)+line([(270,225),(270,239)],G,1.5)
 b+=text(169,257,'length',17,G,'middle')
 b+=text(258,77,'radius',17,G,'middle')+line([(260,83),(279,151)],G,1.5)
 b+=text(170,34,'Curved surfaces',18,INK,'middle',True)
 save('cad',b,'CAD handle described by curved surfaces, grip radius, and length')

def mesh_steps():
 save('mesh',handle(12,True)+text(170,250,'Vertices + triangle faces',18,INK,'middle'),'Triangle mesh of the same handle')
 b=handle(12,True,.5)
 m=handle_model(12); verts=np.unique(m.triangles.reshape(-1,3),axis=0)
 for x,y in project(verts):b+=circle(x,y,2.4,G,G,.4)
 b+=text(170,250,'Place vertices; join triangles',18,INK,'middle')
 save('triangulate',b,'Vertices on the handle surface connected into triangle faces')
 save('points',dots()+text(170,250,'Positions without faces',18,INK,'middle'),'Point samples on the same cabinet handle')
 b=handle(12,True,.25)+dots(150,color=G,r=2.6)+text(170,250,'Choose positions on faces',18,INK,'middle')
 save('sample',b,'Select points on the handle mesh faces')
 b=dots(280)+handle(80,False,.18)
 # Cylinder axis is a recoverable design parameter, projected in the same view.
 a,c=project([[-.29,-.65,.53],[.29,-.65,.53]])
 b+=line([a,c],G,2,True)+text(170,57,'Fit a cylinder and supports',18,INK,'middle')
 b+=text(170,250,'Estimate axis, radius, length',18,G,'middle')
 save('fit-cad',b,'Point evidence overlaid with an authored fitted cylinder and its axis')
 b=dots(320)+handle(12,True,.28)
 b+=text(170,57,'Fit patches between samples',18,INK,'middle')
 b+=text(170,250,'Preserve the handle opening',18,G,'middle')
 save('fit-surface',b,'Illustrative surface patches over the sampled handle')

def field_grid(contour=False):
 # Cross-section of a 50 mm radius grip, sampled on a 10 mm grid.
 b='';cx,cy=170,142;spacing=18;r=90
 for j in range(-7,8):
  for i in range(-7,8):
   x,y=cx+i*spacing,cy+j*spacing
   d=(math.hypot(i,j)-5)*10
   col=B if d<0 else A
   strength=.11+.33*min(abs(d)/50,1)
   b+=f'<rect x="{x-spacing/2}" y="{y-spacing/2}" width="{spacing}" height="{spacing}" fill="{col}" fill-opacity="{strength:.2f}" stroke="#fff" stroke-width="1"/>'
 if contour:
  # Marching-squares cross-section: locate edge zero crossings via linear interpolation.
  for j in range(-7,7):
   for i in range(-7,7):
    corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)];vs=[math.hypot(x,y)-5 for x,y in corners];cross=[]
    for k in range(4):
     q=(k+1)%4;va,vb=vs[k],vs[q]
     if (va<0)!=(vb<0):
      t=va/(va-vb);aa=np.array(corners[k]);bb=np.array(corners[q]);p=aa+t*(bb-aa)
      cross.append((cx+p[0]*spacing,cy+p[1]*spacing))
    if len(cross)==2:
     b+=line(cross,G,3)
     for x,y in cross:b+=circle(x,y,2.4,G,G,.4)
  b+=text(170,290,'Join the zero crossings',17,G,'middle')
 else:
  b+=text(170,290,'Blue: inside · gold: outside',16,INK,'middle')
 return b

def fields():
 b=circle(170,140,90,'#eef4f0',G,2.5)
 b+=circle(170,140,3,G,G,1)
 b+=circle(215,140,4,B,B,1)+line([(215,140),(260,140)],B,2)
 b+=text(210,121,'inside',16,B,'middle')
 b+=circle(294,140,4,A,A,1)+line([(260,140),(294,140)],A,2)
 b+=text(290,171,'outside',16,A,'middle')
 b+=text(170,252,'Measure to the surface',18,INK,'middle')
 b+=text(170,282,'A slice through the round grip',15,'#667069','middle')
 save('query',b,'Cross-section: signed distance is negative inside the circular grip and positive outside')
 save('field',field_grid(),'Signed-distance samples on a grid through the circular grip')
 save('crossings',field_grid(True),'Zero crossings connected into a contour in the grip cross-section')
 save('extracted-mesh',handle(12,True)+text(170,248,'A surface made of triangles',18,INK,'middle'),'Illustrative triangular surface recovered from a 3D field')

def blobs(count=170):
 p,xy=samples(count); b=''
 for k in np.argsort(p@EYE):
  x,y=xy[k];b+=f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="13" ry="7" transform="rotate(12 {x:.2f} {y:.2f})" fill="url(#blob)"/>'
 return b

def gaussians():
 save('gaussians',blobs()+text(170,250,'Overlapping soft elements',18,INK,'middle'),'Illustrative Gaussian elements arranged around the same handle')
 b=handle(12,True,.22)+blobs(60)+text(170,46,'Render → compare → adjust',18,G,'middle',True)
 b+=text(170,250,'Use reference views for appearance',16,INK,'middle')
 save('fit-splats',b,'Illustration of surface-based Gaussian initialization and fitting against reference views')
 b=blobs(95)+dots(160,G,2.2)+text(170,46,'Find samples near a surface',18,INK,'middle')
 b+=text(170,250,'Use samples to build faces',18,G,'middle')
 save('recover-surface',b,'Illustrative surface samples recovered from Gaussian elements')

if __name__=='__main__':
 dim();mesh_steps();fields();gaussians();print('Generated 14 reusable visual steps for eight conversion pipelines.')
