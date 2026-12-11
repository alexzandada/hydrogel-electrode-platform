"""Read-only render of actual V4 assembly; never saves or changes its geometry."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
source,destination=map(Path,args)
destination.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
sc=bpy.context.scene;bpy.context.window.scene=sc
sc.render.resolution_x=1600;sc.render.resolution_y=1300;sc.render.resolution_percentage=100
sc.cycles.samples=24;sc.cycles.use_denoising=True
sc.render.image_settings.file_format='PNG'
cam=sc.camera
for frame,name,xyz,target,scale in [
 (1,'整机总装_V4.png',(.240,-.300,.225),(0,.004,.055),.280),
 (60,'整机分解_V4.png',(.260,-.340,.275),(0,.003,.093),.365)]:
    sc.frame_set(frame);bpy.context.view_layer.update()
    cam.location=xyz;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
    sc.render.filepath=str(destination/name);bpy.ops.render.render(write_still=True)
print('READ_ONLY_V4_RENDERS_DONE',flush=True)
