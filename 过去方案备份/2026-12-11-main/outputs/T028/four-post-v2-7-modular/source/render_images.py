import bpy,math,os
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(O/'水凝胶平台_V2.7_75x50_可换托片.blend'))
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
# A separate scene displays both complete trays; no extra dimensions or board layout.
if '07_INTERCHANGE_TRAYS' not in bpy.data.scenes:
 s=bpy.data.scenes.new('07_INTERCHANGE_TRAYS');s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001
 base=bpy.data.scenes['01_ASSEMBLY_75x50_gap1'];s.world=base.world
 for o in base.objects:
  if o.type=='LIGHT' or o.name.startswith('Studio'):
   c=o.copy();s.collection.objects.link(c)
 for name,x in [('P04_TRAY_75x50_LEGACY',-66),('P04_TRAY_75x25_LEGACY_REUSE',66)]:
  o=bpy.data.objects[name];c=o.copy();c.hide_render=False;c.hide_viewport=False;c.location.x+=x;s.collection.objects.link(c)
 for text,x in [('75 x 50',-66),('75 x 25',66)]:
  d=bpy.data.curves.new(text,'FONT');d.body=text;d.align_x='CENTER';d.size=8
  ob=bpy.data.objects.new(text,d);s.collection.objects.link(ob);ob.location=(x,-42,29)
  ob.data.materials.append(bpy.data.materials['Insulating PETG seat ivory'])
 d=bpy.data.cameras.new('Tray comparison camera');cam=bpy.data.objects.new('Tray comparison camera',d);s.collection.objects.link(cam);cam.location=(0,-100,240);aim(cam,(0,-3,27));d.type='ORTHO';d.ortho_scale=280;d.clip_end=4000;s.camera=cam
for sn in ['01_ASSEMBLY_75x50_gap1','05_ASSEMBLY_75x25_gap1','06_EDA_1p6_SHIM_0p4']:
 s=bpy.data.scenes[sn];s.camera.data=s.camera.data.copy();s.camera.location=(155,-230,143);aim(s.camera,(0,0,26));s.camera.data.ortho_scale=228
# Source path strings stay portable; clear file selector history before saving.
bpy.context.preferences.filepaths.save_version=0
bpy.context.window.scene=bpy.data.scenes['01_ASSEMBLY_75x50_gap1']
bpy.ops.wm.save_as_mainfile(filepath=str(O/'水凝胶平台_V2.7_75x50_可换托片.blend'))
scenes=[('01_ASSEMBLY_75x50_gap1','01_assembly_75x50.png',1280,1000),('02_EXPLODED_75x50','02_exploded.png',1280,1180),('03_TRAY_75x50_detail','03_wide_tray_detail.png',1280,900),('04_SERVICE_gap9_lift7','04_service_gap9_lift7.png',1280,950),('05_ASSEMBLY_75x25_gap1','05_assembly_75x25.png',1280,1000),('06_EDA_1p6_SHIM_0p4','06_pcb_1p6_shim.png',1280,1000),('07_INTERCHANGE_TRAYS','07_interchange_trays.png',1500,800)]
for sn,file,w,h in scenes:
 s=bpy.data.scenes[sn];s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=8;s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100;s.view_settings.view_transform='AgX';s.view_settings.exposure=(-1.0 if sn=='07_INTERCHANGE_TRAYS' else 0);s.render.filepath=str(O/'images'/file)
 bpy.ops.render.render(write_still=True,scene=sn);print('RENDER_DONE',file,flush=True)

bpy.context.window.scene=bpy.data.scenes['01_ASSEMBLY_75x50_gap1']
bpy.ops.wm.save_as_mainfile(filepath=str(O/'水凝胶平台_V2.7_75x50_可换托片.blend'))
