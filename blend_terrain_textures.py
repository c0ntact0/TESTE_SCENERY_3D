"""Blender 4+: reversible peripheral texture blending. Run in Object Mode.
MODE='RESTORE' restores original mesh datablocks and materials.
No geometry transforms, no baking, no external dependencies.
"""
import bpy
import numpy as np
from collections import deque
from math import floor, ceil
from mathutils import Vector

# ---------------- Configuration ----------------
MODE = 'BLEND'  # BLEND or RESTORE
ROOT_NAME = 'Cromeleque_Origin'
TERRAIN_NAME = 'almendres_dtm_buffer'
GROUND_NAME = 'almendres_dtm'  # uncut reference for height protection
TERRAIN_MATERIAL = 'rastMat'
TERRAIN_UV = 'rastUVmap'
ORTHO_IMAGE_NAME = ''  # optional exact Blender image name if ambiguous
BLEND_WIDTH = 2.0
GRID_STEP = 0.25
PROTECT_RAISED_OBJECTS = True
PROTECT_START = 0.35  # metres above original DTM: start preserving photo
PROTECT_FULL = 0.90   # metres above original DTM: fully preserve photo
MAX_GRID_NODES = 500_000
UV_TOL = 0.0001
# Names reserved for this script
MASK = 'almendres_blend_weight'
ORTHO_UV = 'almendres_ortho_uv'
BACKUP = 'almendres_blend_original_mesh'
TAG = 'almendres_texture_blend_generated'


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def world_coords(mesh, matrix):
    a = np.empty(len(mesh.vertices)*3, np.float32)
    mesh.vertices.foreach_get('co', a)
    m = np.array(matrix, dtype=np.float64)
    return a.reshape(-1,3) @ m[:3,:3].T + m[:3,3]


def uv_values(layer):
    a = np.empty(len(layer.data)*2, np.float32)
    layer.data.foreach_get('uv', a)
    return a.reshape(-1,2)


def get_principled(mat):
    require(mat and mat.use_nodes and mat.node_tree,
            'Expected a node-based material: '+str(mat))
    tree = mat.node_tree
    outputs = [n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
    require(len(outputs)==1, f'{mat.name}: expected one active material output')
    links = outputs[0].inputs['Surface'].links
    require(len(links)==1 and links[0].from_node.type=='BSDF_PRINCIPLED',
            f'{mat.name}: expected Principled BSDF directly connected to output')
    return links[0].from_node


def get_ortho(mat):
    if ORTHO_IMAGE_NAME:
        image = bpy.data.images.get(ORTHO_IMAGE_NAME)
        require(image is not None, 'Ortho image not found: '+ORTHO_IMAGE_NAME)
    else:
        bsdf = get_principled(mat)
        links = bsdf.inputs['Base Color'].links
        require(len(links)==1 and links[0].from_node.type=='TEX_IMAGE',
                'Terrain Base Color is not directly connected to an Image Texture. Set ORTHO_IMAGE_NAME.')
        image = links[0].from_node.image
    require(image is not None and image.has_data, 'Ortho image unavailable; open/reload it in Blender first.')
    return image


def fit_uv(terrain, dg):
    ev = terrain.evaluated_get(dg)
    mesh = ev.data
    layer = mesh.uv_layers.get(TERRAIN_UV)
    require(layer is not None, 'Terrain UV map missing: '+TERRAIN_UV)
    coords = world_coords(mesh, ev.matrix_world)
    ids = np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',ids)
    xy = coords[ids,:2]
    uv = uv_values(layer).astype(np.float64)
    center = xy.mean(axis=0)
    A = np.column_stack((xy-center,np.ones(len(xy))))
    coeff, _, rank, _ = np.linalg.lstsq(A,uv,rcond=None)
    error = float(np.linalg.norm(A@coeff-uv,axis=1).max())
    require(rank==3 and error<=UV_TOL, f'Terrain UV affine fit failed: {error:.8g}')
    print(f'Maximum UV fit residual: {error:.8g}')
    return center, coeff


def ray_data(obj,dg):
    ev=obj.evaluated_get(dg)
    m=ev.matrix_world.copy(); inv=m.inverted()
    corners=[m@Vector(c) for c in ev.bound_box]
    return (ev,m,inv,(inv.to_3x3()@Vector((0,0,-1))).normalized(),
            min(p.x for p in corners),max(p.x for p in corners),
            min(p.y for p in corners),max(p.y for p in corners),max(p.z for p in corners))


def height(data,x,y,z_top):
    h=[]
    for ev,m,inv,d,x0,x1,y0,y1,_ in data:
        if x0<=x<=x1 and y0<=y<=y1:
            hit,p,_,_=ev.ray_cast(inv@Vector((x,y,z_top)),d)
            if hit: h.append((m@p).z)
    return max(h) if h else np.nan


def flood(mask, start, seen):
    ny,nx=mask.shape
    q=deque([start]); seen[start]=True; result=[]
    while q:
        j,i=q.popleft(); result.append((j,i))
        for r,c in ((j-1,i),(j+1,i),(j,i-1),(j,i+1)):
            if 0<=r<ny and 0<=c<nx and mask[r,c] and not seen[r,c]:
                seen[r,c]=True; q.append((r,c))
    return result


def footprint(models,dg):
    data=[ray_data(o,dg) for o in models]
    # Padding is essential for the exterior flood and interpolation.
    pad=ceil(BLEND_WIDTH/GRID_STEP)+3
    ix0=floor(min(d[4] for d in data)/GRID_STEP)-pad
    ix1=ceil(max(d[5] for d in data)/GRID_STEP)+pad
    iy0=floor(min(d[6] for d in data)/GRID_STEP)-pad
    iy1=ceil(max(d[7] for d in data)/GRID_STEP)+pad
    xs=np.arange(ix0,ix1+1)*GRID_STEP; ys=np.arange(iy0,iy1+1)*GRID_STEP
    require(len(xs)*len(ys)<=MAX_GRID_NODES,'Sampling grid exceeds MAX_GRID_NODES')
    top=max(d[8] for d in data)+10
    hit=np.zeros((len(ys),len(xs)),bool)
    print(f'Grid: {len(xs)} x {len(ys)}',flush=True)
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            hit[j,i]=np.isfinite(height(data,float(x),float(y),top))
        if (j+1)%25==0: print(f'Sampling rows {j+1}/{len(ys)}',flush=True)
    # Same cell-coverage principle as the transition script, without erosion.
    cells=hit[:-1,:-1]&hit[1:,:-1]&hit[:-1,1:]&hit[1:,1:]
    seen=np.zeros_like(cells); main=[]; count=0
    for j,i in np.argwhere(cells):
        if not seen[j,i]:
            comp=flood(cells,(int(j),int(i)),seen); count+=1
            if len(comp)>len(main): main=comp
    require(main,'No photogrammetric footprint found')
    require(len(main)>=.99*int(cells.sum()),'Significant separate footprint components; inspect model')
    solid=np.zeros_like(cells)
    rr,cc=np.array(main).T; solid[rr,cc]=True
    exterior=np.zeros_like(solid)
    flood(~solid,(0,0),exterior)
    solid=~exterior  # fill internal holes; only exterior perimeter is blended
    print(f'Covered nodes: {hit.sum():,}; components: {count}; main cells: {len(main):,}')
    # Construct grid-aligned exterior segments, no topology/welding required.
    segments=[]
    for j,i in np.argwhere(solid & (~np.pad(solid,1)[0:-2,1:-1] | ~np.pad(solid,1)[2:,1:-1] | ~np.pad(solid,1)[1:-1,0:-2] | ~np.pad(solid,1)[1:-1,2:])):
        j=int(j); i=int(i)
        if j==0 or not solid[j-1,i]: segments.append((i,j,i+1,j))
        if j==solid.shape[0]-1 or not solid[j+1,i]: segments.append((i,j+1,i+1,j+1))
        if i==0 or not solid[j,i-1]: segments.append((i,j,i,j+1))
        if i==solid.shape[1]-1 or not solid[j,i+1]: segments.append((i+1,j,i+1,j+1))
    require(segments,'No exterior footprint segments')
    # Exact distance to each sampled segment at nearby grid nodes, capped
    # beyond blend width. Interpolated at mesh vertices later.
    cap=BLEND_WIDTH+2*GRID_STEP
    dist=np.full(hit.shape,cap,np.float64); r=ceil(cap/GRID_STEP)
    for i,j,k,l in segments:
        x0=max(0,min(i,k)-r); x1=min(len(xs),max(i,k)+r+1)
        y0=max(0,min(j,l)-r); y1=min(len(ys),max(j,l)+r+1)
        X=np.arange(x0,x1)[None,:]; Y=np.arange(y0,y1)[:,None]
        dx=np.maximum(np.maximum(min(i,k)-X,X-max(i,k)),0)
        dy=np.maximum(np.maximum(min(j,l)-Y,Y-max(j,l)),0)
        block=dist[y0:y1,x0:x1]
        np.minimum(block,GRID_STEP*np.hypot(dx,dy),out=block)
    # Outside the sampled main footprint, use full ortho (distance zero).
    nodes=np.zeros_like(hit)
    nodes[:-1,:-1]|=solid; nodes[1:,:-1]|=solid
    nodes[:-1,1:]|=solid; nodes[1:,1:]|=solid
    dist[~nodes]=0
    print(f'Exterior segments: {len(segments):,}')
    return xs,ys,dist


def interpolate(xs,ys,grid,xy):
    u=(xy[:,0]-xs[0])/GRID_STEP; v=(xy[:,1]-ys[0])/GRID_STEP
    require(np.all((u>=-1e-5)&(u<=len(xs)-1+1e-5)&(v>=-1e-5)&(v<=len(ys)-1+1e-5)), 'Model vertex outside sampling grid')
    u=np.clip(u,0,len(xs)-1); v=np.clip(v,0,len(ys)-1)
    i=np.minimum(u.astype(int),len(xs)-2); j=np.minimum(v.astype(int),len(ys)-2)
    a=u-i; b=v-j
    return (1-b)*((1-a)*grid[j,i]+a*grid[j,i+1])+b*((1-a)*grid[j+1,i]+a*grid[j+1,i+1])


def ground_grid(xs,ys,dist,ground,dg):
    data=[ray_data(ground,dg)]; top=data[0][8]+10
    out=np.full(dist.shape,np.nan)
    # Only sample vicinity of the band, including interpolation neighbours.
    near=dist<BLEND_WIDTH+1.5*GRID_STEP
    for j,i in np.argwhere(near):
        out[j,i]=height(data,float(xs[i]),float(ys[j]),top)
    return out


def make_material(original,image):
    mat=original.copy(); mat.name=original.name+'_TerrainBlend'; mat[TAG]=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    bsdf=get_principled(mat); base=bsdf.inputs['Base Color']
    source=base.links[0].from_socket if base.is_linked else None
    default=tuple(base.default_value)
    x,y=bsdf.location
    attr=nodes.new('ShaderNodeAttribute'); attr.attribute_name=MASK; attr.label='Photo contribution'; attr.location=(x-700,y-350)
    uv=nodes.new('ShaderNodeUVMap'); uv.uv_map=ORTHO_UV; uv.location=(x-900,y-580)
    tex=nodes.new('ShaderNodeTexImage'); tex.image=image; tex.extension='EXTEND'; tex.label='Georeferenced ortho'; tex.location=(x-670,y-580)
    mix=nodes.new('ShaderNodeMixRGB'); mix.blend_type='MIX'; mix.label='Ortho / photogrammetry'; mix.location=(x-270,y)
    links.new(uv.outputs['UV'],tex.inputs['Vector']); links.new(attr.outputs['Fac'],mix.inputs[0]); links.new(tex.outputs['Color'],mix.inputs[1])
    if source: links.new(source,mix.inputs[2])
    else: mix.inputs[2].default_value=default
    links.new(mix.outputs[0],base)
    return mat


def cleanup():
    for mesh in list(bpy.data.meshes):
        if mesh.get(TAG) and mesh.users==0: bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if mat.get(TAG) and mat.users==0: bpy.data.materials.remove(mat)


def main():
    require(bpy.app.version>=(4,0,0),'Blender 4.0+ required')
    require(bpy.context.mode=='OBJECT','Object Mode required')
    require(MODE in ('BLEND','RESTORE'),'Invalid MODE')
    root=bpy.data.objects.get(ROOT_NAME); require(root is not None,'Missing root')
    models=sorted([o for o in root.children_recursive if o.type=='MESH'],key=lambda o:o.name)
    require(models,'No model meshes found')
    originals={}
    for o in models:
        if BACKUP in o:
            m=bpy.data.meshes.get(o[BACKUP]); require(m is not None,f'{o.name}: original mesh missing')
        else: m=o.data
        originals[o]=m
    if MODE=='RESTORE':
        for o,m in originals.items():
            if BACKUP in o: o.data=m; del o[BACKUP]
        cleanup(); bpy.context.view_layer.update(); print('Original meshes and materials restored.'); return
    require(BLEND_WIDTH>0 and GRID_STEP>0 and PROTECT_FULL>PROTECT_START>=0,'Invalid configuration')
    terrain=bpy.data.objects.get(TERRAIN_NAME); require(terrain is not None,'Missing terrain')
    ground=bpy.data.objects.get(GROUND_NAME)
    require(not PROTECT_RAISED_OBJECTS or ground is not None,'Missing original DTM for height protection')
    image=get_ortho(bpy.data.materials.get(TERRAIN_MATERIAL))
    for o,m in originals.items():
        require(not o.modifiers and not m.shape_keys,f'{o.name}: modifiers or shape keys not supported')
        require(not any(s.link=='OBJECT' for s in o.material_slots),f'{o.name}: object-level material override unsupported')
        require(m.uv_layers.active is not None,f'{o.name}: no original UV map')
        require(ORTHO_UV not in m.uv_layers and MASK not in m.attributes,f'{o.name}: reserved attribute already exists')
        require(len(m.materials)>0,f'{o.name}: no material')
        for mat in m.materials: get_principled(mat)
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    center,coeff=fit_uv(terrain,dg)
    xs,ys,dist=footprint(models,dg)
    heights=ground_grid(xs,ys,dist,ground,dg) if PROTECT_RAISED_OBJECTS else None
    # Prepare independent copies first. Nothing is assigned to objects until
    # every mesh and material has been successfully prepared.
    staged={}; materials={}; previous={o:o.data for o in models}; added=[]
    try:
        for o,m in originals.items():
            coords=world_coords(m,o.matrix_world); xy=coords[:,:2]
            distance=interpolate(xs,ys,dist,xy)
            weights=smooth(distance/BLEND_WIDTH)
            if heights is not None:
                band=weights<1-1e-7
                z=interpolate(xs,ys,heights,xy[band])
                protection=smooth((coords[band,2]-z-PROTECT_START)/(PROTECT_FULL-PROTECT_START))
                protection=np.where(np.isfinite(protection),protection,1.0)
                weights[band]=np.maximum(weights[band],protection)
            copy=m.copy(); copy.name=m.name+'_TerrainBlend'; copy[TAG]=True; staged[o]=copy
            active=copy.uv_layers.active.name
            render=next((l.name for l in copy.uv_layers if l.active_render),active)
            uv=copy.uv_layers.new(name=ORTHO_UV,do_init=False)
            vertex_uv=np.column_stack((xy-center,np.ones(len(xy))))@coeff
            ids=np.empty(len(copy.loops),np.int32); copy.loops.foreach_get('vertex_index',ids)
            uv.data.foreach_set('uv',np.ascontiguousarray(vertex_uv[ids],dtype=np.float32).ravel())
            copy.uv_layers.active=copy.uv_layers[active]; copy.uv_layers[render].active_render=True
            attr=copy.attributes.new(name=MASK,type='FLOAT',domain='POINT')
            attr.data.foreach_set('value',np.ascontiguousarray(weights,dtype=np.float32))
            for i,mat in enumerate(m.materials):
                if mat not in materials: materials[mat]=make_material(mat,image)
                copy.materials[i]=materials[mat]
            copy.update()
            print(f'{o.name}: {len(weights):,} vertices; {np.count_nonzero(weights<0.999):,} blended',flush=True)
        for o,copy in staged.items():
            if BACKUP not in o:
                originals[o].use_fake_user=True
                o[BACKUP]=originals[o].name; added.append(o)
            o.data=copy
        bpy.context.view_layer.update()
    except Exception:
        for o,m in previous.items(): o.data=m
        for o in added: del o[BACKUP]
        cleanup(); raise
    cleanup()
    print('\n--- Texture blend completed ---')
    print(f'Objects: {len(staged)}; materials: {len(materials)}')
    print(f'Width: {BLEND_WIDTH:.2f} m; grid: {GRID_STEP:.2f} m; height protection: {PROTECT_RAISED_OBJECTS}')
    print(f'Ortho: {image.name}; original UV maps retained; no baking performed.')
    print('Run with MODE = RESTORE to recover original meshes/materials.')

if __name__=='__main__':
    main()
