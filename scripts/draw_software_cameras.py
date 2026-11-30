#!/usr/bin/env python3
"""Render matching cabinet camera setups/results in Blender, then annotate.

Run with the media Python environment. --compose-only reuses cached renders.
All camera diagrams are projected from the exact cameras used for the results.
"""
from pathlib import Path
import json, math, sys, subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'book/assets/software-cameras'
WORK=ROOT.parent/'outputs/why-simulation-webbook/software-camera-draft'
SIZE=(960,720)
TARGET=np.array([0.,-.1,0.])
CAMERAS={'a':(0.,-3.9,1.6),'b':(3.8/math.sqrt(2),-.1-3.8/math.sqrt(2),1.6)}

def blender_render():
 import bpy
 from mathutils import Vector
 from bpy_extras.object_utils import world_to_camera_view
 sys.path.insert(0,str(ROOT/'scripts'))
 from shared_cabinet import PARTS,part_triangles
 WORK.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 scene=bpy.context.scene
 scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
 scene.render.resolution_x,scene.render.resolution_y=SIZE
 scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 scene.view_settings.view_transform='AgX'
 scene.world.use_nodes=True
 scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.90,.92,.95,1)
 scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.45
 def material(name,color):
  m=bpy.data.materials.new(name);m.use_nodes=True
  b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=.455
  return m
 for part in PARTS:
  tris=part_triangles(part,48)
  data=bpy.data.meshes.new(part['name']);data.from_pydata(tris.reshape(-1,3).tolist(),[],[(3*i,3*i+1,3*i+2) for i in range(len(tris))]);data.update()
  obj=bpy.data.objects.new(part['name'],data);bpy.context.collection.objects.link(obj)
  color=[((v/255+.055)/1.055)**2.4 for v in part['color']]
  obj.data.materials.append(material(part['name'],color))
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.865))
 bpy.context.object.data.materials.append(material('Warm background',(.94,.93,.90)))
 for name,pos,power,size in [('Key',(-3,-4,7),450,5),('Fill',(4,-1,4),250,4)]:
  bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
 def camera(name,pos,target):
  bpy.ops.object.camera_add(location=pos);c=bpy.context.object;c.name=name;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();return c
 external=camera('Fixed diagram viewpoint',(6,-9,9),(0,-1.1,.35));external.data.type='ORTHO';external.data.ortho_scale=7.0
 scene.camera=external;scene.render.filepath=str(WORK/'scene.png');bpy.ops.render.render(write_still=True)
 def project(point,c=external):
  q=world_to_camera_view(scene,c,Vector(point));return [q.x*SIZE[0],(1-q.y)*SIZE[1]]
 manifest={'generator':'scripts/draw_software_cameras.py','geometry':'scripts/shared_cabinet.py','renderer':'Blender Cycles, 24 samples; Pillow annotation', 'external_camera':{'position':list(external.location),'target':[0,-1.1,.35],'ortho_scale':7.0},'resolution':SIZE,'cameras':{},'provenance':'Scripted teaching scene. Each result is rendered from the same camera whose projected position, direction, and field of view appear in the paired diagram.'}
 for key,location in CAMERAS.items():
  c=camera('Camera '+key.upper(),location,TARGET);c.data.type='PERSP';c.data.lens=42;c.data.sensor_width=36;c.data.sensor_fit='HORIZONTAL';bpy.context.view_layer.update()
  forward=(Vector(TARGET)-c.location).normalized();rotation=c.matrix_world.to_3x3()
  right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
  distance=(Vector(TARGET)-c.location).length
  frame=c.data.view_frame(scene=scene)
  corners=[c.matrix_world@(v*(distance/abs(v.z))) for v in frame]
  # Check that the target is centered and view-frame corners map to image edges.
  target_uv=project(TARGET,c);assert np.allclose(target_uv,np.array(SIZE)/2,atol=.01)
  frame_uv=[project(v,c) for v in corners]
  for u,v in frame_uv:assert min(abs(u),abs(u-SIZE[0]))<.01 and min(abs(v),abs(v-SIZE[1]))<.01
  # Project a small symbolic camera body into the fixed external view.
  lens=c.location;back=lens-forward*.48
  body=[back+right*x+up*y for x,y in [(-.25,-.19),(.25,-.19),(.25,.19),(-.25,.19)]]
  front=[v+forward*.3 for v in body]
  observer=(external.location-Vector((0,-1.1,.35))).normalized()
  faces=[body,front]+[[body[i],body[(i+1)%4],front[(i+1)%4],front[i]] for i in range(4)]
  faces.sort(key=lambda vs:sum(v.dot(observer) for v in vs)/len(vs))
  data={'position':list(c.location),'target':TARGET.tolist(),'focal_length_mm':42,'horizontal_fov_degrees':math.degrees(c.data.angle_x),'vertical_fov_degrees':math.degrees(c.data.angle_y),'position_px':project(lens),'direction_start_px':project(lens+forward*.48),'direction_end_px':project(lens+forward*1.25),'body_px':[project(v) for v in body],'body_faces_px':[[project(v) for v in face] for face in faces],'lens_base_px':[project(v) for v in front],'view_frame_px':[project(v) for v in corners], 'view_frame_world':[list(v) for v in corners], 'checks':'Target projects to image center; four field-of-view corners project to corresponding image borders.'}
  scene.camera=c;scene.render.filepath=str(WORK/f'render-{key}.png');bpy.ops.render.render(write_still=True)
  manifest['cameras'][key]=data
 (WORK/'camera-data.json').write_text(json.dumps(manifest,indent=2)+'\n')
 bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'cabinet-cameras.blend'))

def compose():
 from PIL import Image,ImageDraw
 from preview_shared_cabinet import font
 OUT.mkdir(parents=True,exist_ok=True)
 data=json.loads((WORK/'camera-data.json').read_text())
 gold='#ad7d22';blue='#3b79a1';ink='#303b39';paper='#fefdfb'
 for key,c in data['cameras'].items():
  im=Image.open(WORK/'scene.png').convert('RGBA')
  overlay=Image.new('RGBA',im.size);d=ImageDraw.Draw(overlay)
  pos=tuple(c['position_px']);corners=[tuple(v) for v in c['view_frame_px']]
  # A finite piece of the view pyramid, ending at the cabinet's center depth.
  for i in range(4):d.polygon([pos,corners[i],corners[(i+1)%4]],fill=(205,162,64,13))
  im=Image.alpha_composite(im,overlay);d=ImageDraw.Draw(im)
  for corner in corners:d.line([pos,corner],fill=gold,width=2)
  d.line(corners+[corners[0]],fill=gold,width=2)
  body=[tuple(v) for v in c['body_px']]
  for i,face in enumerate(c['body_faces_px']):
   d.polygon([tuple(v) for v in face],fill=['#65716f','#87938f','#74817d'][i%3],outline='#fefdfb',width=2)
  lens_base=[tuple(v) for v in c['lens_base_px']]
  d.polygon([lens_base[0],lens_base[1],pos],fill='#b49c61',outline=gold,width=2)
  d.polygon([lens_base[1],lens_base[2],pos],fill='#d5bc7e',outline=gold,width=2)
  d.ellipse((pos[0]-6,pos[1]-6,pos[0]+6,pos[1]+6),fill=gold)
  start=np.array(c['direction_start_px']);end=np.array(c['direction_end_px']);delta=end-start;delta/=np.linalg.norm(delta);normal=np.array([-delta[1],delta[0]])
  d.line([tuple(start),tuple(end)],fill=blue,width=5)
  d.polygon([tuple(end),tuple(end-18*delta+7*normal),tuple(end-18*delta-7*normal)],fill=blue)
  # Labels stay near their referents; no full-length screenshot callout lines.
  x,y=np.mean(body,axis=0)
  label='Camera '+key.upper();bbox=d.textbbox((0,0),label,font=font(24,True));tw=bbox[2]
  lx=max(20,min(SIZE[0]-tw-20,x-tw/2));ly=min(SIZE[1]-45,y+40)
  d.rounded_rectangle((lx-9,ly-5,lx+tw+9,ly+30),radius=6,fill=paper)
  d.text((lx,ly),label,font=font(24,True),fill=gold)
  # Shared figure canvas and unobtrusive label band keep paired images aligned.
  def plate(source,title,subtitle,name):
   canvas=Image.new('RGB',(960,820),paper);draw=ImageDraw.Draw(canvas)
   draw.text((28,18),title,font=font(29,True),fill=ink)
   draw.text((28,59),subtitle,font=font(22),fill='#68716c')
   canvas.paste(source.convert('RGB'),(0,100));canvas.save(OUT/name,optimize=True)
  plate(im,'Camera '+key.upper()+' in the scene','Fixed outside view',f'setup-{key}.png')
  plate(Image.open(WORK/f'render-{key}.png'),'Image from camera '+key.upper(),'Front view' if key=='a' else 'Front-right view',f'render-{key}.png')
 (OUT/'manifest.json').write_text(json.dumps(data,indent=2)+'\n')
 print('Created four aligned camera plates; geometry and projection checks passed.')

if __name__=='__main__':
 if '--blender-stage' in sys.argv:blender_render()
 else:
  if '--compose-only' not in sys.argv:
   subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender','--background','--factory-startup','--python',str(Path(__file__).resolve()),'--','--blender-stage'],check=True)
  compose()
