"""Generate original stylized Shiosaki Drive vehicle and road assets."""
import json
import math
import os
import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTPUT = os.path.join(ROOT, "generated")

MATERIALS = {
    "body_teal": ([0.04, 0.48, 0.52, 1], .45, .28),
    "body_red": ([0.72, 0.055, 0.045, 1], .42, .27),
    "body_yellow": ([0.88, 0.48, 0.045, 1], .38, .30),
    "body_purple": ([0.34, 0.10, 0.57, 1], .48, .25),
    "body_silver": ([0.55, 0.62, 0.68, 1], .72, .22),
    "glass": ([0.018, 0.07, 0.11, 1], .08, .13),
    "rubber": ([0.006, 0.008, 0.012, 1], 0, .82),
    "chrome": ([0.46, 0.52, 0.58, 1], .9, .16),
    "plastic": ([0.025, 0.03, 0.04, 1], 0, .42),
    "headlamp": ([1.0, .72, .24, 1], .1, .2),
    "taillamp": ([.85, .025, .02, 1], .05, .2),
    "bumper": ([.035, .045, .055, 1], .15, .34),
    "road": ([.055, .065, .075, 1], 0, .9),
    "road_marking": ([.9, .72, .24, 1], 0, .55),
    "concrete": ([.34, .36, .37, 1], 0, .88),
}
CARS = [
    {"id":"mizunagi_130","name":"Mizunagi 130","body":"body_teal","style":"hatchback","wheelbase":2.40,"length":3.95,"width":1.72,"height":1.34},
    {"id":"akebara_160","name":"Akebara 160","body":"body_red","style":"coupe","wheelbase":2.44,"length":4.18,"width":1.78,"height":1.22},
    {"id":"yunagi_wagon","name":"Yunagi Wagon","body":"body_yellow","style":"wagon","wheelbase":2.58,"length":4.55,"width":1.76,"height":1.52},
    {"id":"kisaribi_s","name":"Kisaribi S","body":"body_purple","style":"sport","wheelbase":2.48,"length":4.12,"width":1.84,"height":1.18},
    {"id":"kitashio_l","name":"Kitashio L","body":"body_silver","style":"sedan","wheelbase":2.73,"length":4.72,"width":1.80,"height":1.43},
]

def mat(name, values):
    color, metallic, roughness = values
    m = bpy.data.materials.new(name); m.diffuse_color = color; m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value = color
    p.inputs['Metallic'].default_value = metallic; p.inputs['Roughness'].default_value = roughness
    if name == 'glass' and 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = .45
    if name in {'road','concrete'}:
        texture_path = os.path.join(OUTPUT, 'asphalt_original.png' if name == 'road' else 'concrete_original.png')
        if os.path.isfile(texture_path):
            image = bpy.data.images.load(texture_path, check_existing=True)
            tex = m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = image
            m.node_tree.links.new(tex.outputs['Color'], p.inputs['Base Color'])
        n = m.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 18 if name == 'road' else 9; n.inputs['Detail'].default_value = 5
        bump = m.node_tree.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .22; bump.inputs['Distance'].default_value = .07
        m.node_tree.links.new(n.outputs['Fac'], bump.inputs['Height']); m.node_tree.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    return m

def create_original_textures():
    """Create deterministic original PNGs; no unknown external asset is used."""
    for filename, base, scale in (('asphalt_original.png', (.075, .085, .095, 1), .035), ('concrete_original.png', (.38, .39, .40, 1), .055)):
        image = bpy.data.images.new(filename, width=128, height=128, alpha=True)
        pixels = []
        for y in range(128):
            for x in range(128):
                grain = (((x * 37 + y * 61 + x * y * 13) % 29) / 29.0 - .5) * scale
                pixels.extend((max(0, base[0] + grain), max(0, base[1] + grain), max(0, base[2] + grain), 1))
        image.pixels = pixels; image.filepath_raw = os.path.join(OUTPUT, filename); image.file_format = 'PNG'; image.save()

def cube(name, loc, scale, material, bevel=.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: mod=o.modifiers.new('body edge softening','BEVEL'); mod.width=bevel; mod.segments=3
    o.data.materials.append(material)
    if parent: o.parent=parent; o.location = loc
    return o

def cyl(name, loc, radius, depth, material, rot=(math.pi/2,0,0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=depth, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    if parent: o.parent=parent; o.location=loc
    return o

def make_car(spec, materials):
    root=bpy.data.objects.new(spec['id'],None); bpy.context.collection.objects.link(root); root['asset_id']=spec['id']; root['license']='Original procedural geometry by Shiosaki Drive; no third-party asset.'
    L,W,H=spec['length'],spec['width'],spec['height']; body=materials[spec['body']]
    cube(spec['id']+'_body',(0,0,.68),(L*.49,W*.5,.34),body,.13,root)
    cube(spec['id']+'_lower_bumper',(0,-L*.50,.49),(W*.48,.10,.12),materials['bumper'],.04,root)
    cube(spec['id']+'_upper_bumper',(0,L*.50,.55),(W*.48,.10,.12),materials['bumper'],.04,root)
    cabin_len={'sport':1.45,'coupe':1.62,'hatchback':1.78,'wagon':2.05,'sedan':1.85}[spec['style']]
    cabin_z=.68+H*.54
    cube(spec['id']+'_glass_cabin',(.12, -.02, cabin_z),(cabin_len*.5,W*.39,H*.24),materials['glass'],.12,root)
    cube(spec['id']+'_roof',(.12,-.02,cabin_z+H*.24),(cabin_len*.43,W*.34,.045),body,.05,root)
    # Separate window panels visibly divide front/rear and sides.
    for side in (-1,1):
        cube(spec['id']+'_side_window_front',(0.38,side*W*.405,cabin_z),(cabin_len*.23,.018,H*.18),materials['glass'],.02,root)
        cube(spec['id']+'_side_window_rear',(-.48,side*W*.405,cabin_z),(cabin_len*.18,.018,H*.18),materials['glass'],.02,root)
    for x in (-spec['wheelbase']/2,spec['wheelbase']/2):
        for y in (-W*.53,W*.53):
            cyl(spec['id']+'_wheel',(x,y,.42),.36,.18,materials['rubber'],parent=root)
            cyl(spec['id']+'_hub',(x,y*1.01,.42),.16,.20,materials['chrome'],parent=root)
            # fender arch cue above every wheel
            cyl(spec['id']+'_fender_arch',(x,y*.985,.59),.43,.035,body,rot=(0,math.pi/2,0),parent=root)
    for side in (-1,1):
        cube(spec['id']+'_headlamp',(side*W*.30,L*.502,.76),(.16,.025,.11),materials['headlamp'],.025,root)
        cube(spec['id']+'_taillamp',(side*W*.30,-L*.502,.72),(.17,.025,.10),materials['taillamp'],.02,root)
    cube(spec['id']+'_plate_front',(0,L*.512,.57),(.24,.018,.07),materials['chrome'],.01,root)
    return root

def export(path, operator):
    try:
        if operator=='gltf': bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=False)
        else: getattr(bpy.ops.export_scene,operator)(filepath=path)
        return True
    except (AttributeError,RuntimeError,TypeError) as e: print('export skipped',operator,e); return False

def make_preview(materials, roots):
    # Original procedural road/concrete preview, no external texture dependency.
    cube('preview_ground',(0,0,-.12),(15,11,.12),materials['concrete'],.05)
    cube('preview_road',(0,0,.02),(14,4,.04),materials['road'],.02)
    for y in (-2.0,2.0): cube('preview_line',(0,y,.07),(.9,.08,.01),materials['road_marking'],.01)
    for i,r in enumerate(roots): r.location=((i-2)*5.5,0,0)
    bpy.ops.object.camera_add(location=(0,-24,10.5)); camera=bpy.context.object; camera.rotation_euler=(math.radians(67),0,0); bpy.context.scene.camera=camera
    # Point camera at origin using constraint-like math.
    import mathutils
    camera.rotation_euler=(mathutils.Vector((0,0,.7))-camera.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.light_add(type='AREA', location=(0,-8,12)); bpy.context.object.data.energy=1700; bpy.context.object.data.shape='DISK'; bpy.context.object.data.size=12
    bpy.ops.object.light_add(type='AREA', location=(0,8,6)); bpy.context.object.data.energy=900; bpy.context.object.data.size=10
    scene=bpy.context.scene; scene.render.engine='BLENDER_EEVEE_NEXT'; scene.render.resolution_x=1400; scene.render.resolution_y=720; scene.render.resolution_percentage=100
    scene.render.filepath=os.path.join(OUTPUT,'shiosaki_cars_preview.png'); scene.world.color=(.035,.055,.09); bpy.ops.render.render(write_still=True)

def main():
    os.makedirs(OUTPUT,exist_ok=True); create_original_textures(); bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    materials={n:mat(n,v) for n,v in MATERIALS.items()}; roots=[make_car(s,materials) for s in CARS]
    # Save game-ready centered assets first; each root has local geometry at origin.
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTPUT,'shiosaki_cars.blend'))
    export(os.path.join(OUTPUT,'shiosaki_cars.glb'),'gltf')
    with open(os.path.join(OUTPUT,'car_presets.json'),'w',encoding='utf-8') as f: json.dump(CARS,f,indent=2)
    with open(os.path.join(OUTPUT,'material_presets.json'),'w',encoding='utf-8') as f: json.dump(MATERIALS,f,indent=2)
    # Restore a display arrangement only for the preview blend-like render; game GLB remains centered.
    make_preview(materials,roots)
    print('Generated',len(CARS),'centered stylized cars and preview in',OUTPUT)

if __name__=='__main__': main()
