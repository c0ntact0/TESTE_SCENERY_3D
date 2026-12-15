"""Blender 4+/5+: create orientation markers and an independent Scenery3D test copy.
Run in Object Mode after exporting the working Almendres scenery.
"""
import bpy
import math
import json
import shutil
import tempfile
import configparser
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_DIR = '//stellarium/Almendres'
OUTPUT_DIR = '//stellarium/Almendres_Orientation_Test'
COLLECTION_NAME = 'Orientation_Test'
GROUND_NAME = 'almendres_dtm'
GAMMA_DEG = 0.04485063071312818  # EPSG:3763, PROJ at BlenderGIS origin
DISTANCES = (10.0, 20.0)
MARKER_WIDTH = 0.012  # metres, tangential width
MARKER_DEPTH = 0.005
CREATE_BLENDER_MARKERS = True
# None preserves source correction; 0.0 makes a negative-control export.
TEST_CONVERGENCE_OVERRIDE = None

DIRECTIONS = [('True_North',0.0,(0.15,0.65,1.0)),
              ('True_East',90.0,(1.0,0.3,0.1)),
              ('True_South',180.0,(0.25,0.85,0.25)),
              ('True_West',270.0,(0.8,0.25,0.9)),
              ('Grid_North',GAMMA_DEG,(1.0,0.8,0.05))]
FACES = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def require(condition, message):
    if not condition: raise RuntimeError(message)

def ground_bvh():
    obj = bpy.data.objects.get(GROUND_NAME)
    require(obj is not None and obj.type=='MESH', 'Original MDT not found')
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    tree = BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in obj.data.polygons])
    return tree, max(v.z for v in verts)+100.0

def ground_z(tree, top, x, y):
    hit = tree.ray_cast(Vector((x,y,top)), Vector((0,0,-1)))[0]
    require(hit is not None, f'No ground under ({x:.4f}, {y:.4f})')
    return hit.z

def marker(x,y,eye,distance,name,az,color):
    a=math.radians(az-GAMMA_DEG)
    r=Vector((math.sin(a),math.cos(a),0))
    t=Vector((math.cos(a),-math.sin(a),0))
    center=Vector((x,y,eye))+distance*r
    # Separate distance bands vertically; grid north is above true north.
    low = 0.25 if distance==min(DISTANCES) else 0.95
    if name=='Grid_North': low+=1.4
    high=low+0.55
    verts=[]
    for z in (low,high):
        for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
            p=center+u*MARKER_WIDTH/2*t+v*MARKER_DEPTH/2*r+Vector((0,0,z))
            verts.append(tuple(p))
    # t cross r points +Z, so face winding is outward.
    return dict(name=f'{name}_{distance:g}m',direction=name,azimuth=az,
                grid_azimuth=(az-GAMMA_DEG)%360,distance=distance,color=color,
                center=list(center),vertices=verts)

def make_collection(markers):
    coll=bpy.data.collections.new(COLLECTION_NAME)
    bpy.context.scene.collection.children.link(coll)
    try:
        for m in markers:
            mesh=bpy.data.meshes.new(m['name']); mesh.from_pydata(m['vertices'],[],FACES); mesh.update()
            obj=bpy.data.objects.new(m['name'],mesh); coll.objects.link(obj)
            mat=bpy.data.materials.new('Orientation_'+m['name']); mat.diffuse_color=(*m['color'],1)
            mesh.materials.append(mat)
            obj['true_azimuth_deg']=m['azimuth']; obj['grid_azimuth_deg']=m['grid_azimuth']; obj['distance_m']=m['distance']
        coll.hide_render=True
        coll.hide_viewport=True
    except BaseException:
        for obj in list(coll.objects): bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(coll)
        raise

def append_obj(objpath,mtlpath,markers):
    counts={'v':0,'vt':0,'vn':0}
    with objpath.open('r',encoding='utf-8') as f:
        for line in f:
            key=line.split(maxsplit=1)[0] if line.strip() else ''
            if key in counts: counts[key]+=1
    with objpath.open('a',encoding='ascii') as f, mtlpath.open('a',encoding='ascii') as mtl:
        for i,m in enumerate(markers):
            name=f'orientation_{i:02d}_{m["name"]}'; rgb=' '.join(map(str,m['color']))
            mtl.write(f'\nnewmtl {name}\nKa {rgb}\nKd {rgb}\nKs 0 0 0\nillum 1\n')
            f.write(f'\no {name}\ng {name}\nusemtl {name}\n')
            for v in m['vertices']: f.write('v %.9f %.9f %.9f\n'%v)
            f.write('vt 0 0\n'); counts['vt']+=1
            for face in FACES:
                a,b,c=(Vector(m['vertices'][j]) for j in face[:3]); n=(b-a).cross(c-a).normalized()
                f.write('vn %.9f %.9f %.9f\n'%tuple(n)); counts['vn']+=1
                for tri in ((face[0],face[1],face[2]),(face[0],face[2],face[3])):
                    f.write('f '+' '.join(f'{counts["v"]+j+1}/{counts["vt"]}/{counts["vn"]}' for j in tri)+'\n')
            counts['v']+=8

def main():
    require(bpy.data.filepath and bpy.context.mode=='OBJECT','Save Blender file and enter Object Mode')
    require(len(DISTANCES)==2 and 0<min(DISTANCES)<max(DISTANCES),'Set two positive distinct distances')
    source=Path(bpy.path.abspath(SOURCE_DIR)).resolve(); dest=Path(bpy.path.abspath(OUTPUT_DIR)).resolve()
    require(source.is_dir() and not dest.exists() and source not in dest.parents,'Check source/output paths; destination must be new and outside source')
    require(not CREATE_BLENDER_MARKERS or bpy.data.collections.get(COLLECTION_NAME) is None,'Orientation_Test collection already exists; rename it or disable CREATE_BLENDER_MARKERS')
    cfg=configparser.ConfigParser(interpolation=None); cfg.optionxform=str
    cfg.read(source/'scenery3d.ini',encoding='utf-8')
    coord=cfg['coord']; model=cfg['model']; loc=cfg['location']
    require(model['obj_order']=='XYZ','Expected XYZ export')
    E,N=float(coord['orig_E']),float(coord['orig_N']); H=float(coord['orig_H'])
    scene=bpy.context.scene
    require(str(scene.get('SRID','')).upper()=='EPSG:3763','Expected EPSG:3763')
    require(abs(float(scene['crs x'])-E)<1e-5 and abs(float(scene['crs y'])-N)<1e-5,'Blender origin differs from exported scenario')
    require(abs(float(loc['latitude'])-38.557466828288696)<1e-6 and abs(float(loc['longitude'])+8.06115154079611)<1e-6,'Unexpected location: recalculate GAMMA_DEG')
    x=float(coord['start_E'])-E; y=float(coord['start_N'])-N; eye_offset=float(coord['start_Eye'])
    tree,top=ground_bvh(); z=ground_z(tree,top,x,y); eye=z+eye_offset
    markers=[marker(x,y,eye,d,name,az,color) for name,az,color in DIRECTIONS for d in DISTANCES]
    for m in markers: ground_z(tree,top,*m['center'][:2])
    objname=model['scenery']; require(objname=='almendres.obj','Expected original export naming')
    require((source/objname).is_file() and (source/'almendres.mtl').is_file(),'Missing source OBJ/MTL')
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.orientation_',dir=dest.parent))
    try:
        shutil.copytree(source,stage,dirs_exist_ok=True)
        append_obj(stage/objname,stage/'almendres.mtl',markers)
        model['name']=model['name']+' - Orientation Test'
        model['description']='Temporary geographic orientation calibration; not archaeological geometry.'
        original_convergence=coord['convergence_angle']
        if TEST_CONVERGENCE_OVERRIDE is not None: coord['convergence_angle']=str(float(TEST_CONVERGENCE_OVERRIDE))
        # Preserve case-sensitive keys and all other configuration values.
        with (stage/'scenery3d.ini').open('w',encoding='utf-8') as f: cfg.write(f,space_around_delimiters=False)
        report=dict(origin_ENH=[E,N,H],observer_local=[x,y,z],observer_eye_Z=eye,
                    observer_EN=[E+x,N+y],gamma_deg=GAMMA_DEG,source_convergence=original_convergence,
                    test_convergence=coord['convergence_angle'],markers=[{k:v for k,v in m.items() if k!='vertices'} for m in markers])
        (stage/'orientation_test_manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        require(not dest.exists(),'Destination already exists')
        stage.rename(dest)
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True); raise
    if CREATE_BLENDER_MARKERS: make_collection(markers)
    print('\n--- Orientation test ---')
    print(f'Observer XY: {x:.9f}, {y:.9f}; ground Z={z:.4f}; eye Z={eye:.4f}')
    print(f'Convergence: {GAMMA_DEG:.12f} deg; scenario setting: {coord["convergence_angle"]}')
    for m in markers: print(f'{m["name"]}: true={m["azimuth"]:.9f}; grid={m["grid_azimuth"]:.9f}; XY={m["center"][:2]}')
    print(f'Output: {dest}')

if __name__=='__main__': main()
