"""Bake the existing Almendres texture blend to RGB PNGs for OBJ/MTL.
Blender 4+ / Cycles. Run in Object Mode from a saved .blend.
Creates independent export copies; never changes the source meshes/materials.
"""
import bpy
from pathlib import Path
import tempfile
import shutil
import re
import json
import numpy as np

# Configuration
ROOT_NAME = 'Cromeleque_Origin'
OUTPUT_COLLECTION = 'Cromeleque_Baked'
OUTPUT_DIR = '//baked_textures'
RESOLUTION = 0  # 0 = original photo image dimensions; or e.g. 1024 / 4096
MARGIN = 16
UV_TOL = 1e-4  # Accept minor UV overflow (0.4096 px at 4096)
DEVICE = 'CPU'  # CPU or GPU (GPU must already be configured in Cycles)
HIDE_SOURCE = False  # True: show baked copies and hide source in viewport/render
PHOTO_UV = ''  # empty = original active render UV per mesh
ORTHO_UV = 'almendres_ortho_uv'
MASK = 'almendres_blend_weight'
BLEND_TAG = 'almendres_texture_blend_generated'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def safe_name(name):
    return re.sub(r'[^A-Za-z0-9_-]+', '_', name).strip('_') or 'mesh'


def principled(mat):
    require(mat and mat.use_nodes and mat.node_tree, 'Expected node material')
    outputs = [n for n in mat.node_tree.nodes
               if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
    require(len(outputs) == 1, f'{mat.name}: ambiguous material output')
    links = outputs[0].inputs['Surface'].links
    require(len(links) == 1 and links[0].from_node.type == 'BSDF_PRINCIPLED',
            f'{mat.name}: expected directly connected Principled BSDF')
    return outputs[0], links[0].from_node


def upstream_images(socket, seen=None):
    """Images reachable upstream of a socket (ordinary, non-group graph)."""
    seen = set() if seen is None else seen
    result = set()
    for link in socket.links:
        node = link.from_node
        if node.as_pointer() in seen:
            continue
        seen.add(node.as_pointer())
        require(node.type != 'GROUP', 'Grouped photo shaders are unsupported')
        if node.type == 'TEX_IMAGE':
            require(node.image is not None, f'{node.name}: missing image')
            result.add(node.image)
        else:
            for inp in node.inputs:
                if inp.is_linked:
                    result.update(upstream_images(inp, seen))
    return result


def plan_material(mat):
    require(mat and mat.get(BLEND_TAG), 'Run blend_terrain_textures.py first')
    _, shader = principled(mat)
    base = shader.inputs['Base Color']
    require(base.is_linked, f'{mat.name}: missing blend link')
    mix = base.links[0].from_node
    require(mix.type == 'MIX_RGB' and mix.label == 'Ortho / photogrammetry',
            f'{mat.name}: unexpected blend node')
    photos = upstream_images(mix.inputs[2])
    all_images = upstream_images(base)
    require(all_images, f'{mat.name}: no texture images')
    for image in all_images:
        require(image.source in {'FILE', 'GENERATED'} and image.has_data
                and min(image.size) > 0, f'{image.name}: unsupported or unavailable image')
    if RESOLUTION:
        return RESOLUTION, RESOLUTION
    require(len(photos) == 1,
            f'{mat.name}: ambiguous photo resolution; set RESOLUTION explicitly')
    return tuple(int(v) for v in next(iter(photos)).size)


def uv_name(mesh):
    layers = mesh.uv_layers
    name = PHOTO_UV or next((l.name for l in layers if l.active_render),
                            layers.active.name if layers.active else '')
    require(name and name != ORTHO_UV and name in layers,
            f'{mesh.name}: original photographic UV not found')
    return name


def check_uv(mesh, name, clamp=False):
    # Range check only; it is not an intra-material overlap test.
    layer = mesh.uv_layers[name]
    uv = np.empty(len(layer.data)*2, dtype=np.float32)
    layer.data.foreach_get('uv', uv)
    require(uv.size and np.isfinite(uv).all(), f'{mesh.name}: invalid UV coordinates')
    overflow = max(0.0, -float(uv.min()), float(uv.max()) - 1.0)
    require(overflow <= UV_TOL,
            f'{mesh.name}: UV overflow {overflow:.8f} exceeds tolerance {UV_TOL:.8f}; '
            'tiled/repeated UV require a new atlas')
    count = int(np.count_nonzero(np.any((uv.reshape(-1, 2) < 0.0) |
                                       (uv.reshape(-1, 2) > 1.0), axis=1)))
    if count:
        print(f'{mesh.name}: {count} UV coordinates outside [0,1]; '
              f'max overflow={overflow:.8f}; '
              f'{"clamped on export copy" if clamp else "will clamp on export copy"}', flush=True)
        if clamp:
            np.clip(uv, 0.0, 1.0, out=uv)
            layer.data.foreach_set('uv', uv)
            mesh.update()
    return count, overflow


def bake_material(source, image, temp_materials):
    mat = source.copy()
    temp_materials.append(mat)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    out, shader = principled(mat)
    base = shader.inputs['Base Color']
    color = base.links[0].from_socket
    emit = nodes.new('ShaderNodeEmission')
    emit.inputs['Strength'].default_value = 1.0
    links.new(color, emit.inputs['Color'])
    links.new(emit.outputs['Emission'], out.inputs['Surface'])
    target = nodes.new('ShaderNodeTexImage')
    target.image = image
    for n in nodes:
        n.select = False
    target.select = True
    nodes.active = target
    return mat


def final_material(name, image, uv, final_materials):
    mat = bpy.data.materials.new(name)
    final_materials.append(mat)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Metallic'].default_value = 0
    shader.inputs['Roughness'].default_value = 1
    shader.inputs['Specular IOR Level'].default_value = 0
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.extension = 'EXTEND'
    tex.location = (-300, 200)
    uvnode = nodes.new('ShaderNodeUVMap')
    uvnode.uv_map = uv
    uvnode.location = (-520, 200)
    links.new(uvnode.outputs['UV'], tex.inputs['Vector'])
    links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    nodes.active = tex
    return mat


def main():
    require(bpy.app.version >= (4,0,0), 'Blender 4.0+ required')
    require(bpy.context.mode == 'OBJECT', 'Object Mode required')
    require(bpy.data.filepath, 'Save the .blend before baking')
    require(DEVICE in {'CPU','GPU'} and isinstance(RESOLUTION,int)
            and RESOLUTION >= 0 and MARGIN >= 0 and 0 <= UV_TOL <= 1e-3, 'Invalid configuration')
    root = bpy.data.objects.get(ROOT_NAME)
    require(root is not None, 'Missing model root')
    models = sorted([o for o in root.children_recursive if o.type == 'MESH'],
                    key=lambda o:o.name)
    require(models, 'No model meshes found')
    require(bpy.data.collections.get(OUTPUT_COLLECTION) is None,
            f'{OUTPUT_COLLECTION} already exists; choose a new output name')
    dest = Path(bpy.path.abspath(OUTPUT_DIR)).resolve()
    require(not dest.exists(), f'Output directory already exists: {dest}; choose another')
    scene = bpy.context.scene
    layer = bpy.context.view_layer
    layer.update()
    plans = []
    for i, obj in enumerate(models, 1):
        mesh = obj.data
        require(not obj.modifiers and not mesh.shape_keys and len(mesh.polygons),
                f'{obj.name}: unsupported modifiers, shape keys or empty mesh')
        require(MASK in mesh.attributes and ORTHO_UV in mesh.uv_layers,
                f'{obj.name}: blended mesh attributes missing')
        require(not any(s.link == 'OBJECT' for s in obj.material_slots),
                f'{obj.name}: object-level materials unsupported')
        uv = uv_name(mesh)
        check_uv(mesh, uv)
        require(len(mesh.materials)>0, f'{obj.name}: missing materials')
        sizes = [plan_material(mat) for mat in mesh.materials]
        plans.append((i,obj,uv,sizes))
        print(f'{obj.name}: UV={uv}; textures={sizes}', flush=True)
    print(f'\n--- Bake plan: {len(plans)} objects, {sum(len(p[3]) for p in plans)} PNGs ---')
    print('WARNING: UV overlap inside a material slot is not checked. RGB only.')
    # A separate image per object and material slot prevents collisions across
    # objects or across slots that reuse the same UV atlas.
    dest.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.bake_', dir=dest.parent))
    collection = None
    objects=[]; meshes=[]; images=[]; temporary=[]; materials=[]; manifest=[]
    old_engine=scene.render.engine
    old_device=None; old_samples=None
    old_active=layer.objects.active
    old_selected=list(bpy.context.selected_objects)
    source_visibility={o:(o.hide_get(), o.hide_render) for o in models}
    published=False; success=False
    try:
        scene.render.engine='CYCLES'
        old_device=scene.cycles.device; old_samples=scene.cycles.samples
        scene.cycles.device=DEVICE; scene.cycles.samples=1
        collection=bpy.data.collections.new(OUTPUT_COLLECTION)
        scene.collection.children.link(collection)
        for i, source, uv, sizes in plans:
            print(f'\n--- Baking {source.name} ({i}/{len(plans)}) ---', flush=True)
            matrix=source.matrix_world.copy()
            mesh=source.data.copy(); meshes.append(mesh)
            corrected_uvs, uv_overflow = check_uv(mesh, uv, clamp=True)
            name=f'{i:02d}_{safe_name(source.name)}'
            obj=bpy.data.objects.new(name+'_Baked',mesh); objects.append(obj)
            collection.objects.link(obj)
            obj.matrix_world=matrix
            layer.update()
            require(max(abs(obj.matrix_world[r][c]-matrix[r][c]) for r in range(4) for c in range(4))<1e-4,
                    f'{source.name}: world transform cannot be preserved (shear?)')
            mesh.uv_layers.active=mesh.uv_layers[uv]
            mesh.uv_layers[uv].active_render=True
            targets=[]; filenames=[]
            for slot,(mat,size) in enumerate(zip(source.data.materials,sizes)):
                filename=f'{name}_mat{slot:02d}.png'
                image=bpy.data.images.new(filename,width=size[0],height=size[1],alpha=False,float_buffer=False)
                images.append(image); targets.append(image); filenames.append(filename)
                image.colorspace_settings.name='sRGB'
                mesh.materials[slot]=bake_material(mat,image,temporary)
            for selected in list(bpy.context.selected_objects): selected.select_set(False)
            obj.select_set(True); layer.objects.active=obj
            layer.update()
            result=bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES',
                    save_mode='INTERNAL', use_selected_to_active=False,
                    use_clear=True, margin=MARGIN, margin_type='EXTEND', uv_layer=uv)
            require('FINISHED' in result, f'{source.name}: bake failed: {result}')
            for slot,(image,filename,size) in enumerate(zip(targets,filenames,sizes)):
                image.file_format='PNG'; image.filepath_raw=str(staging/filename)
                image.save()
                require((staging/filename).is_file() and (staging/filename).stat().st_size>0,
                        f'{filename}: PNG not saved')
                mesh.materials[slot]=final_material(f'{name}_mat{slot:02d}_Baked',image,uv,materials)
                manifest.append({'source':source.name,'object':obj.name,'slot':slot,
                                 'uv':uv,'image':filename,'width':size[0],'height':size[1],
                                 'corrected_uvs':corrected_uvs,'max_uv_overflow':uv_overflow})
                print(f'Saved {filename} ({size[0]} x {size[1]})',flush=True)
            # OBJ supports a single UV set. Keep only the baked photographic UV
            # on export copies, never on the source meshes.
            for l in list(mesh.uv_layers):
                if l.name != uv: mesh.uv_layers.remove(l)
            mesh.uv_layers.active=mesh.uv_layers[uv]
            mesh.uv_layers[uv].active_render=True
            if MASK in mesh.attributes: mesh.attributes.remove(mesh.attributes[MASK])
            mesh.update()
            for mat in list(temporary):
                if mat.users == 0:
                    temporary.remove(mat); bpy.data.materials.remove(mat)
        (staging/'bake_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        require(not dest.exists(), 'Output directory appeared during baking')
        staging.rename(dest); published=True
        for image,entry in zip(images,manifest):
            image.filepath_raw=bpy.path.relpath(str(dest/entry['image']))
        if HIDE_SOURCE:
            for obj in models:
                obj.hide_set(True)
                obj.hide_render=True
        else:
            layer_collection=layer.layer_collection.children.get(collection.name)
            require(layer_collection is not None, "Cannot find output layer collection")
            layer_collection.hide_viewport=True
            collection.hide_render=True
        layer.update(); success=True
    finally:
        if not success:
            for obj in objects: bpy.data.objects.remove(obj,do_unlink=True)
            for mesh in meshes:
                if mesh.users==0: bpy.data.meshes.remove(mesh)
            for mat in materials+temporary:
                if mat.users==0: bpy.data.materials.remove(mat)
            for image in images:
                if image.users==0: bpy.data.images.remove(image)
            if collection is not None: bpy.data.collections.remove(collection)
            for obj,(hidden,render_hidden) in source_visibility.items():
                obj.hide_set(hidden)
                obj.hide_render=render_hidden
            shutil.rmtree(dest if published else staging,ignore_errors=True)
        if old_device is not None: scene.cycles.device=old_device
        if old_samples is not None: scene.cycles.samples=old_samples
        scene.render.engine=old_engine
        for obj in list(bpy.context.selected_objects): obj.select_set(False)
        for obj in old_selected:
            if obj.visible_get(): obj.select_set(True)
        layer.objects.active=old_active
        layer.update()
    print('\n--- Texture baking completed ---')
    print(f'Objects: {len(objects)}; PNGs: {len(images)}')
    print(f'Output: {dest}')
    print(f'Collection: {OUTPUT_COLLECTION}')
    print('Source meshes/materials preserved; save the .blend to retain export copies.')
    print('Toggle visibility between the source and baked collections; never export both.')


if __name__ == '__main__':
    main()
