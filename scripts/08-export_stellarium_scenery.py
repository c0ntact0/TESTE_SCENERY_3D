"""Export Almendres to Stellarium Scenery3D. Blender 4.x/5.x, Object Mode.
Writes evaluated triangles in world XYZ directly; never changes scene objects.
"""
import bpy
import numpy as np
import math
import json
import shutil
import tempfile
from pathlib import Path
from mathutils import Vector

# Configuration
TERRAIN_NAME = 'almendres_dtm_buffer'
TRANSITION_NAME = 'almendres_transition'
GROUND_NAME = 'almendres_dtm'
BAKED_COLLECTION = 'Cromeleque_Baked'
EXPECTED_BAKED_OBJECTS = 17  # None to disable count check
OUTPUT_DIR = '//stellarium/Almendres'
SCENE_NAME = 'Cromeleque dos Almendres'
AUTHOR = 'Rui Loureiro'
COPYRIGHT = 'Verify source model and orthophoto licences before redistribution.'
TERRAIN_UV = 'rastUVmap'
# Override only with verified values. None reads BlenderGIS scene metadata.
CRS_OVERRIDE = None
ORIGIN_E = None
ORIGIN_N = None
LATITUDE = None
LONGITUDE = None
ORIGIN_H = 0.0  # assumes world Z already represents altitude in metres
GRID_MERIDIAN = -8.13310833333333
CONVERGENCE_DEG = None  # optional exact, signed clockwise correction from GIS/PROJ
START_XY = None  # Blender world coordinates; None uses centre of baked model
START_EYE = 1.65
START_AZ_ALT_FOV = (0, 0, 90)
CAM_NEAR = 0.1
CAM_FAR = 1000.0
SHADOW_DISTANCE = 100.0


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def georef(scene):
    crs = str(CRS_OVERRIDE if CRS_OVERRIDE is not None else scene.get('SRID', ''))
    require(crs.strip().upper() in ('3763', 'EPSG:3763'),
            f'Expected EPSG:3763, found {crs!r}. Check BlenderGIS; set CRS_OVERRIDE only if verified.')
    require(abs(float(scene.get('scale', 1.0))-1.0) < 1e-8,
            'BlenderGIS scale is not 1 metre/unit.')
    require(abs(scene.unit_settings.scale_length-1.0) < 1e-8,
            'Blender unit scale is not 1.0.')
    values = {}
    for key, override, prop in [('E',ORIGIN_E,'crs x'),('N',ORIGIN_N,'crs y'),
                                ('lat',LATITUDE,'latitude'),('lon',LONGITUDE,'longitude')]:
        val = override if override is not None else scene.get(prop)
        require(val is not None, f'Missing {prop}. Set corresponding configuration override from QGIS/BlenderGIS.')
        values[key] = float(val)
    require(all(math.isfinite(x) for x in values.values()), 'Invalid geographic values')
    require(36 < values['lat'] < 43 and -10 < values['lon'] < -6,
            'Latitude/longitude outside mainland Portugal; check CRS and origin.')
    require(math.isfinite(ORIGIN_H), 'Invalid ORIGIN_H')
    values['H'] = ORIGIN_H
    # Spherical approximation used by Stellarium; optional exact override.
    gamma = math.degrees(math.atan(math.tan(math.radians(values['lon']-GRID_MERIDIAN)) * math.sin(math.radians(values['lat']))))
    values['convergence_deg'] = gamma if CONVERGENCE_DEG is None else float(CONVERGENCE_DEG)
    require(math.isfinite(values['convergence_deg']), 'Invalid convergence')
    return values


def mesh_object(name):
    obj = bpy.data.objects.get(name)
    require(obj is not None and obj.type == 'MESH', f'Missing mesh: {name}')
    return obj


def read_array(collection, prop, width, dtype=np.float32):
    arr = np.empty(len(collection)*width, dtype=dtype)
    collection.foreach_get(prop, arr)
    return arr.reshape((-1,width))


def save_texture(image, folder, index):
    require(image.source == 'FILE', f'{image.name}: expected a single file image, not {image.source}')
    require(not image.is_dirty, f'{image.name}: unsaved pixel changes; save image first')
    packed = image.packed_file
    src = Path(bpy.path.abspath(image.filepath, library=image.library))
    raw = bytes(packed.data) if packed else None
    # Preserve original PNG/JPEG bytes; convert other formats to PNG.
    header = raw[:12] if raw is not None else b''
    if raw is None:
        require(src.is_file(), f'Missing texture: {src}')
        with src.open('rb') as f: header = f.read(12)
    ext = '.png' if header.startswith(b'\x89PNG\r\n\x1a\n') else '.jpg' if header.startswith(b'\xff\xd8\xff') else None
    target = folder / (f'tex_{index:03d}' + (ext or '.png'))
    if ext:
        if raw is not None: target.write_bytes(raw)
        else: shutil.copyfile(src,target)
    else:
        # Reload a temporary image from disk; never change the original datablock.
        tmp = None
        try:
            if raw is not None:
                tmp = folder / ('_source_' + str(index) + (src.suffix or '.tif'))
                tmp.write_bytes(raw)
            im = bpy.data.images.load(str(tmp or src), check_existing=False)
            try:
                im.colorspace_settings.name = image.colorspace_settings.name
                im.file_format='PNG'; im.filepath_raw=str(target); im.save()
            finally:
                bpy.data.images.remove(im)
        finally:
            if tmp is not None: tmp.unlink(missing_ok=True)
    require(target.is_file() and target.stat().st_size>0, f'Failed to save {image.name}')
    return 'textures/'+target.name


class Materials:
    def __init__(self, folder):
        self.folder=folder; self.items={}; self.images={}
    def get(self, mat, uv_name):
        require(mat is not None and mat.node_tree is not None, 'Missing node material')
        key=mat.name
        if key in self.items:
            require(self.items[key]['uv']==uv_name, f'{key}: inconsistent UV maps')
            return self.items[key]['id']
        outputs=[n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
        require(len(outputs)==1, f'{key}: ambiguous Material Output')
        links=outputs[0].inputs['Surface'].links
        require(len(links)==1 and links[0].from_node.type=='BSDF_PRINCIPLED', f'{key}: expected Principled BSDF')
        links=links[0].from_node.inputs['Base Color'].links
        require(len(links)==1 and links[0].from_node.type=='TEX_IMAGE', f'{key}: Base Color is not a direct image; bake first')
        tex=links[0].from_node; image=tex.image
        require(image is not None, f'{key}: missing image')
        links=tex.inputs['Vector'].links
        if links:
            n=links[0].from_node
            require(len(links)==1 and ((n.type=='UVMAP' and n.uv_map==uv_name) or
                    (n.type=='TEX_COORD' and links[0].from_socket.name=='UV')),
                    f'{key}: unsupported texture coordinate mapping')
        if image.name not in self.images:
            self.images[image.name]=save_texture(image,self.folder,len(self.images)+1)
        ident=f'mat_{len(self.items)+1:03d}'
        self.items[key]={'id':ident,'uv':uv_name,'image':image.name,'file':self.images[image.name]}
        return ident
    def write(self,path):
        with path.open('w',encoding='ascii') as f:
            for m in self.items.values():
                f.write(f"newmtl {m['id']}\nKa 1 1 1\nKd 1 1 1\nKs 0 0 0\nNs 8\nillum 1\nmap_Kd {m['file']}\n\n")


def write_obj(path, objects, depsgraph, materials=None):
    """Use evaluated mesh only for the recut terrain; other meshes have no modifiers."""
    vi=ti=ni=0; report=[]
    with path.open('w',encoding='ascii',buffering=1024*1024) as f:
        f.write('# Stellarium Scenery3D: world XYZ, metres\n')
        if materials is not None: f.write('mtllib almendres.mtl\n')
        for idx,(obj,evaluate,uv_name) in enumerate(objects,1):
            evaluated=None
            if evaluate:
                require(obj.visible_get(), f'{obj.name}: make terrain visible and enable cut modifier')
                require(any(m.type=='NODES' and m.show_viewport for m in obj.modifiers), 'Terrain cut Geometry Nodes not enabled')
                evaluated=obj.evaluated_get(depsgraph)
                mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=depsgraph)
                matrix=evaluated.matrix_world.copy()
            else:
                require(not obj.modifiers, f'{obj.name}: unexpected modifiers; review before export')
                mesh=obj.data; matrix=obj.matrix_world.copy()
            try:
                mesh.calc_loop_triangles()
                require(len(mesh.loop_triangles)>0, f'{obj.name}: empty mesh')
                if evaluate:
                    require(len(mesh.polygons)<len(obj.data.polygons), 'Cut terrain face count did not decrease; check Geometry Nodes')
                world=np.asarray(matrix,dtype=np.float64)
                linear=world[:3,:3]; det=np.linalg.det(linear)
                require(abs(det)>1e-12,f'{obj.name}: singular world transform')
                vertices=read_array(mesh.vertices,'co',3).astype(np.float64)@linear.T+world[:3,3]
                require(np.isfinite(vertices).all(),f'{obj.name}: invalid vertices')
                f.write(f'o mesh_{idx:03d}\ng mesh_{idx:03d}\n')
                np.savetxt(f,vertices,fmt='v %.9f %.9f %.9f')
                triangles=read_array(mesh.loop_triangles,'vertices',3,np.int32)
                loops=read_array(mesh.loop_triangles,'loops',3,np.int32)
                if det<0: triangles=triangles[:,[0,2,1]]; loops=loops[:,[0,2,1]]
                if materials is not None:
                    layer=mesh.uv_layers.get(uv_name)
                    require(layer is not None,f'{obj.name}: missing {uv_name}')
                    uv=read_array(layer.data,'uv',2)
                    require(np.isfinite(uv).all(),f'{obj.name}: invalid UV')
                    np.savetxt(f,uv,fmt='vt %.9f %.9f')
                    if hasattr(mesh,'corner_normals'):
                        normals=read_array(mesh.corner_normals,'vector',3).astype(np.float64)
                    else:
                        if hasattr(mesh,'calc_normals_split'): mesh.calc_normals_split()
                        normals=read_array(mesh.loops,'normal',3).astype(np.float64)
                    normals=normals@np.linalg.inv(linear)
                    norm=np.linalg.norm(normals,axis=1)
                    require(len(normals)==len(mesh.loops) and np.isfinite(normals).all() and np.all(norm>1e-12),f'{obj.name}: invalid normals')
                    normals/=norm[:,None]
                    np.savetxt(f,normals,fmt='vn %.8f %.8f %.8f')
                    slots=read_array(mesh.loop_triangles,'material_index',1,np.int32).ravel()
                    for slot in np.unique(slots):
                        require(0<=slot<len(mesh.materials),f'{obj.name}: invalid material slot')
                        # Material overrides on object slots are respected.
                        mat=mesh.materials[int(slot)]
                        source=evaluated or obj
                        if int(slot)<len(source.material_slots) and source.material_slots[int(slot)].link=='OBJECT':
                            mat=source.material_slots[int(slot)].material
                        name=materials.get(mat,uv_name)
                        f.write(f'usemtl {name}\n')
                        mask=slots==slot; v=triangles[mask]+vi+1; l=loops[mask]
                        faces=np.stack((v,l+ti+1,l+ni+1),axis=2).reshape(-1,9)
                        np.savetxt(f,faces,fmt='f %d/%d/%d %d/%d/%d %d/%d/%d')
                    ti+=len(uv); ni+=len(normals)
                else:
                    np.savetxt(f,triangles+vi+1,fmt='f %d %d %d')
                vi+=len(vertices)
                info={'object':obj.name,'vertices':len(vertices),'triangles':len(triangles),
                      'min':vertices.min(axis=0).tolist(),'max':vertices.max(axis=0).tolist()}
                report.append(info)
                print(f"{obj.name}: {info['vertices']:,} vertices; {info['triangles']:,} triangles",flush=True)
            finally:
                if evaluated is not None: evaluated.to_mesh_clear()
    return report


def write_ini(path,g,ground,photo):
    lo=np.min([x['min'] for x in photo],axis=0); hi=np.max([x['max'] for x in photo],axis=0)
    x,y=START_XY if START_XY is not None else ((lo[0]+hi[0])/2,(lo[1]+hi[1])/2)
    b=ground[0]; require(b['min'][0]<=x<=b['max'][0] and b['min'][1]<=y<=b['max'][1],'Start point outside ground bounds')
    conv='from_grid' if CONVERGENCE_DEG is None else f'{g["convergence_deg"]:.12f}'
    text=f'''[model]
name={SCENE_NAME}
landscape=Zero Horizon
scenery=almendres.obj
ground=almendres_ground.obj
obj_order=XYZ
camNearZ={CAM_NEAR}
camFarZ={CAM_FAR}
shadowDistance={SHADOW_DISTANCE}
author={AUTHOR}
copyright={COPYRIGHT}
description=Modelo integrado do Cromeleque dos Almendres.

[general]
scenery_generate_normals=false
ground_generate_normals=true

[location]
name=Cromeleque dos Almendres
country=Portugal
planetName=Earth
landscapeKey=Zero Horizon
latitude={g['lat']:.12f}
longitude={g['lon']:.12f}
altitude=from_model
timezone=Europe/Lisbon

[coord]
grid_name=ETRS89 / Portugal TM06 (EPSG:3763)
orig_E={g['E']:.9f}
orig_N={g['N']:.9f}
orig_H={g['H']:.9f}
convergence_angle={conv}
grid_meridian={GRID_MERIDIAN:.12f}
zero_ground_height={b['min'][2]:.9f}
start_E={g['E']+x:.9f}
start_N={g['N']+y:.9f}
start_Eye={START_EYE}
start_az_alt_fov={','.join(map(str,START_AZ_ALT_FOV))}
'''
    path.write_text(text,encoding='utf-8')
    return [float(x),float(y)]


def main():
    require(bpy.app.version >= (4,0,0),'Blender 4.0+ required')
    require(bpy.context.mode=='OBJECT','Object Mode required')
    require(bpy.data.filepath,'Save the .blend first')
    scene=bpy.context.scene; g=georef(scene)
    terrain=mesh_object(TERRAIN_NAME); transition=mesh_object(TRANSITION_NAME); ground=mesh_object(GROUND_NAME)
    collection=bpy.data.collections.get(BAKED_COLLECTION)
    require(collection is not None,f'Missing collection {BAKED_COLLECTION}')
    baked=sorted((o for o in collection.all_objects if o.type=='MESH'),key=lambda o:o.name)
    require(baked and (EXPECTED_BAKED_OBJECTS is None or len(baked)==EXPECTED_BAKED_OBJECTS),f'Unexpected baked object count: {len(baked)}')
    require(not any(o in (terrain,transition,ground) for o in baked),'Unexpected terrain object in baked collection')
    objects=[(terrain,True,TERRAIN_UV),(transition,False,TERRAIN_UV)]
    for obj in baked:
        require(len(obj.data.uv_layers)==1,f'{obj.name}: expected one baked UV map')
        objects.append((obj,False,obj.data.uv_layers[0].name))
    dest=Path(bpy.path.abspath(OUTPUT_DIR)); require(not dest.exists(),f'Output already exists: {dest}; choose another OUTPUT_DIR')
    dest.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix='.almendres_',dir=dest.parent))
    print('\n--- Georeferencing ---',g,flush=True)
    try:
        (staging/'textures').mkdir(); mats=Materials(staging/'textures')
        bpy.context.view_layer.update(); depsgraph=bpy.context.evaluated_depsgraph_get()
        report=write_obj(staging/'almendres.obj',objects,depsgraph,mats)
        mats.write(staging/'almendres.mtl')
        ground_report=write_obj(staging/'almendres_ground.obj',[(ground,False,None)],depsgraph)
        start=write_ini(staging/'scenery3d.ini',g,ground_report,report[2:])
        manifest={'crs':'EPSG:3763','axes':'X east, Y grid north, Z up','georef':g,
                  'convergence_method':'Stellarium spherical' if CONVERGENCE_DEG is None else 'manual',
                  'start_xy':start,'scenery':report,'ground':ground_report,'materials':mats.items,
                  'triangles':sum(o['triangles'] for o in report),'texture_count':len(mats.images),
                  'notes':['Ground navigation uses original MDT, not photogrammetric ground.',
                           'ORIGIN_H must match vertical datum/offset; verify source licensing.']}
        (staging/'export_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
        require(not dest.exists(),f'Destination appeared during export: {dest}')
        staging.rename(dest)
    except BaseException:
        shutil.rmtree(staging,ignore_errors=True)
        raise
    print('\n--- Export completed ---')
    print(f'Objects: {len(report)}; triangles: {manifest["triangles"]:,}; textures: {len(mats.images)}')
    print(f'Grid convergence (degrees clockwise): {g["convergence_deg"]:.9f}')
    print(f'Start XY: {start}; output: {dest}')


if __name__=='__main__':
    main()
