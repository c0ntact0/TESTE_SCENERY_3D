import bpy
import numpy as np
from collections import Counter, defaultdict
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from math import floor, ceil

# Configuration (metres; one Blender unit = one metre)
TERRAIN_NAME = 'almendres_dtm_buffer'
ROOT_NAME = 'Cromeleque_Origin'
OUTPUT_NAME = 'almendres_transition'
OUTPUT_COLLECTION = 'Terrain_Integration'
UV_NAME = 'rastUVmap'
MATERIAL_NAME = 'rastMat'
GRID_STEP = 0.25
INNER_INSET_CELLS = 1
INNER_DROP = 0.02
MAX_GRID_NODES = 500_000
SEAM_TOL = 0.0001
CDT_EPS = 0.000001
UV_TOL = 0.0001


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def edge(a, b):
    return (a, b) if a < b else (b, a)


def boundary(obj, dg):
    ev = obj.evaluated_get(dg)
    mesh = ev.data
    counts = Counter()
    for p in mesh.polygons:
        vs = p.vertices
        for i, a in enumerate(vs):
            counts[edge(a, vs[(i + 1) % len(vs)])] += 1
    edges = [e for e, n in counts.items() if n == 1]
    ids = sorted({v for e in edges for v in e})
    remap = {v: i for i, v in enumerate(ids)}
    coords = [ev.matrix_world @ mesh.vertices[v].co for v in ids]
    print(f'{obj.name}: {len(edges):,} boundary edges; '
          f'{sum(n > 2 for n in counts.values()):,} non-manifold edges')
    return coords, [(remap[a], remap[b]) for a, b in edges]


def sampled_model_contour(models, dg):
    # Sample actual evaluated surfaces, not topological boundary edges.
    data = []
    bounds = []
    for obj in models:
        ev = obj.evaluated_get(dg)
        matrix = ev.matrix_world.copy()
        inverse = matrix.inverted()
        corners = [matrix @ Vector(c) for c in ev.bound_box]
        bounds.extend(corners)
        data.append((ev, matrix, inverse,
                     min(p.x for p in corners), max(p.x for p in corners),
                     min(p.y for p in corners), max(p.y for p in corners),
                     (inverse.to_3x3() @ Vector((0,0,-1))).normalized()))
    z_top = max(p.z for p in bounds) + 10
    def height(x,y):
        heights = []
        for ev, m, inv, xmin, xmax, ymin, ymax, direction in data:
            if not (xmin <= x <= xmax and ymin <= y <= ymax):
                continue
            hit, loc, _, _ = ev.ray_cast(inv @ Vector((x,y,z_top)), direction)
            if hit:
                heights.append((m @ loc).z)
        return max(heights) if heights else np.nan

    require(GRID_STEP > 0 and INNER_INSET_CELLS >= 0 and INNER_DROP >= 0,
            'Invalid sampling configuration.')
    ix0 = floor(min(p.x for p in bounds)/GRID_STEP)-2
    ix1 = ceil(max(p.x for p in bounds)/GRID_STEP)+2
    iy0 = floor(min(p.y for p in bounds)/GRID_STEP)-2
    iy1 = ceil(max(p.y for p in bounds)/GRID_STEP)+2
    xs = np.arange(ix0,ix1+1)*GRID_STEP
    ys = np.arange(iy0,iy1+1)*GRID_STEP
    require(len(xs)*len(ys) <= MAX_GRID_NODES, 'Grid too large; increase GRID_STEP.')
    print('\n--- Sampling model footprint ---', flush=True)
    print(f'Grid: {len(xs)} x {len(ys)}; step={GRID_STEP:.3f} m', flush=True)
    z = np.full((len(ys),len(xs)), np.nan)
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            z[j,i] = height(float(x),float(y))
        if (j+1)%25 == 0:
            print(f'Rows: {j+1}/{len(ys)}', flush=True)
    hit = np.isfinite(z)
    cells = hit[:-1,:-1] & hit[1:,:-1] & hit[:-1,1:] & hit[1:,1:]
    for _ in range(INNER_INSET_CELLS):
        pad = np.pad(cells,1,constant_values=False)
        cells = np.logical_and.reduce([pad[j:j+cells.shape[0],i:i+cells.shape[1]]
                                      for j in range(3) for i in range(3)])
    # Keep largest edge-connected component; other components are reported.
    seen = np.zeros_like(cells)
    components = []
    ny,nx = cells.shape
    for j,i in np.argwhere(cells):
        j,i = int(j),int(i)
        if seen[j,i]: continue
        seen[j,i] = True
        stack = [(j,i)]; comp=[]
        while stack:
            r,c = stack.pop(); comp.append((r,c))
            for rr,cc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if 0<=rr<ny and 0<=cc<nx and cells[rr,cc] and not seen[rr,cc]:
                    seen[rr,cc]=True; stack.append((rr,cc))
        components.append(comp)
    require(bool(components),'No connected model footprint sampled.')
    components.sort(key=len,reverse=True)
    main = components[0]
    total = sum(map(len,components))
    print(f'Covered nodes: {int(hit.sum()):,}; components: {len(components)}')
    print(f'Main component: {len(main):,}/{total:,} cells')
    require(len(main)>=0.99*total,'Significant separate footprint components; inspect model.')
    # Boundary of the union of grid cells. No mesh welding involved.
    counts = Counter()
    stride = len(xs)
    for j,i in main:
        q = [j*stride+i,j*stride+i+1,(j+1)*stride+i+1,(j+1)*stride+i]
        for a,b in zip(q,q[1:]+q[:1]): counts[edge(a,b)]+=1
    edges = [e for e,n in counts.items() if n==1]
    ids = sorted({v for e in edges for v in e})
    remap = {v:i for i,v in enumerate(ids)}
    coords = [Vector((float(xs[v%stride]),float(ys[v//stride]),
                      float(z[v//stride,v%stride])-INNER_DROP)) for v in ids]
    loops = loops_from_edges(coords, [(remap[a],remap[b]) for a,b in edges])
    loops.sort(key=lambda l:abs(area(l)),reverse=True)
    print(f'Sampled loops: {len(loops)}; exterior vertices: {len(loops[0]):,}')
    print(f'Exterior area: {abs(area(loops[0])):.4f} m2')
    print(f'Interior grid holes ignored: {len(loops)-1}')
    return [loops[0]]


def loops_from_edges(coords, edges):
    adj = defaultdict(list)
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    bad = [v for v, ns in adj.items() if len(ns) != 2]
    require(not bad, f'Boundary is not a set of closed simple loops: '
                     f'{len(bad)} vertices have degree other than 2.')
    remaining = set(adj)
    loops = []
    while remaining:
        start = min(remaining)
        current, previous = start, None
        ids = []
        while True:
            require(current in remaining, 'Repeated boundary vertex.')
            ids.append(current)
            remaining.remove(current)
            ns = adj[current]
            nxt = ns[0] if ns[0] != previous else ns[1]
            if nxt == start:
                break
            previous, current = current, nxt
        require(len(ids) >= 3, 'Boundary loop has fewer than 3 vertices.')
        loops.append([coords[i].copy() for i in ids])
    return loops


def area(loop):
    # Signed projected area, using a local origin for numerical stability.
    x, y = loop[0][:2]
    return 0.5 * sum((p.x-x)*(q.y-y)-(q.x-x)*(p.y-y)
                     for p, q in zip(loop, loop[1:]+loop[:1]))


def inside(p, loop):
    x, y = p[:2]
    result = False
    for a, b in zip(loop, loop[1:]+loop[:1]):
        if (a.y > y) != (b.y > y):
            if x < a.x + (y-a.y)*(b.x-a.x)/(b.y-a.y):
                result = not result
    return result


def ccw(loop):
    return loop if area(loop) > 0 else list(reversed(loop))


def choose_loops(terrain_loops, model_loops):
    require(len(terrain_loops) >= 2, 'No closed hole in the cut DTM.')
    require(bool(model_loops), 'No closed photogrammetric contour.')
    terrain_loops.sort(key=lambda l: abs(area(l)), reverse=True)
    model_loops.sort(key=lambda l: abs(area(l)), reverse=True)
    print('\n--- Boundary loops ---')
    for label, loops in [('DTM', terrain_loops), ('Model', model_loops)]:
        for i, l in enumerate(loops):
            print(f'{label} {i}: {len(l):,} vertices; XY area={abs(area(l)):.4f} m2')
    inner = model_loops[0]
    require(abs(area(inner)) > 0, 'Model contour has zero projected area.')
    # Reject separate model components outside the principal contour.
    for l in model_loops[1:]:
        require(all(inside(p, inner) for p in l),
                'Additional model boundary outside the principal contour.')
    # The largest DTM loop is its exterior. Find the hole enclosing the model.
    holes = [l for l in terrain_loops[1:]
             if all(inside(p, l) for p in inner)]
    require(len(holes) == 1, 'Expected exactly one DTM hole enclosing the model.')
    outer = holes[0]
    # Additional DTM boundary components in the hole would be islands.
    for l in terrain_loops[1:]:
        if l is not outer:
            require(not any(inside(p, outer) for p in l),
                    'Additional DTM boundary inside selected hole.')
    return ccw(outer), ccw(inner)


def triangulate(outer, inner):
    coords = outer + inner
    origin = coords[0].copy()
    xy = [Vector((p.x-origin.x, p.y-origin.y)) for p in coords]
    n = len(outer)
    rings = [list(range(n)), list(range(n, len(coords)))]
    constraints = [edge(a, b) for r in rings
                   for a, b in zip(r, r[1:]+r[:1])]
    # Output 0 triangulates the convex hull; orig_faces identifies membership
    # of each triangle in the two input polygons (outer and inner).
    v, e, f, ov, oe, of = delaunay_2d_cdt(
        xy, constraints, rings, 0, CDT_EPS, True)
    require(len(v) == len(coords) and all(len(ids) == 1 for ids in ov),
            'CDT added or merged vertices: intersecting/degenerate XY contours.')
    remap = [ids[0] for ids in ov]
    require(len(set(remap)) == len(coords), 'CDT vertex mapping is not bijective.')
    triangles = []
    for face, membership in zip(f, of):
        if 0 not in membership or 1 in membership:
            continue
        require(len(face) == 3, 'Unexpected non-triangle CDT face.')
        t = [remap[i] for i in face]
        ar = area([coords[i] for i in t])
        require(abs(ar) > 1e-10, 'Degenerate transition triangle.')
        if ar < 0:
            t.reverse()
        triangles.append(t)
    require(bool(triangles), 'CDT produced no transition triangles.')
    counts = Counter(edge(a,b) for t in triangles
                     for a,b in zip(t,t[1:]+t[:1]))
    require(all(n <= 2 for n in counts.values()), 'Non-manifold transition.')
    require({e for e,n in counts.items() if n == 1} == set(constraints),
            'Transition boundaries do not match both original loops.')
    expected = abs(area(outer))-abs(area(inner))
    actual = sum(abs(area([coords[i] for i in t])) for t in triangles)
    require(expected > 0 and abs(actual-expected) < max(0.0001, expected*0.00001),
            f'Area mismatch: expected {expected}, got {actual}.')
    require(len(triangles) == len(coords),
            'Unexpected topology for a triangulated annulus without extra vertices.')
    print('\n--- Triangulation validation ---')
    print(f'Outer vertices: {len(outer):,}')
    print(f'Inner vertices: {len(inner):,}')
    print(f'Triangles: {len(triangles):,}')
    print(f'Expected area: {expected:.4f} m2')
    print(f'Actual area: {actual:.4f} m2')
    print('Boundary edge validation: PASS')
    return coords, triangles, origin


def fit_uv(terrain, dg):
    ev = terrain.evaluated_get(dg)
    mesh = ev.data
    layer = mesh.uv_layers.get(UV_NAME)
    require(layer is not None, f'Missing UV map {UV_NAME}.')
    require(len(mesh.loops) >= 3, 'Insufficient UV samples.')
    xyz = np.empty(len(mesh.vertices)*3, dtype=np.float32)
    mesh.vertices.foreach_get('co', xyz)
    xyz = xyz.reshape(-1,3).astype(np.float64)
    m = np.asarray(ev.matrix_world, dtype=np.float64)
    xy = (xyz @ m[:3,:3].T + m[:3,3])[:,:2]
    indices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get('vertex_index', indices)
    uv = np.empty(len(mesh.loops)*2, dtype=np.float32)
    layer.data.foreach_get('uv', uv)
    uv = uv.reshape(-1,2).astype(np.float64)
    center = xy.mean(axis=0)
    samples = xy[indices]-center
    design = np.column_stack((samples, np.ones(len(samples))))
    coeff, _, rank, _ = np.linalg.lstsq(design, uv, rcond=None)
    require(rank == 3, 'UV mapping is degenerate.')
    error = float(np.max(np.abs(design @ coeff-uv)))
    print(f'Maximum UV fit residual: {error:.8f}')
    require(error <= UV_TOL, 'Terrain UV mapping is not sufficiently affine.')
    return center, coeff


def main():
    require(bpy.context.mode == 'OBJECT', 'Use Object Mode.')
    require(bpy.data.objects.get(OUTPUT_NAME) is None,
            f'{OUTPUT_NAME} already exists. Remove only that result to rerun.')
    terrain = bpy.data.objects.get(TERRAIN_NAME)
    root = bpy.data.objects.get(ROOT_NAME)
    require(terrain is not None and terrain.type == 'MESH', 'Cut DTM not found.')
    require(root is not None, 'Model root not found.')
    models = [o for o in root.children_recursive if o.type == 'MESH']
    require(bool(models) and terrain not in models, 'Invalid model hierarchy.')
    require(terrain.visible_get() and all(o.visible_get() for o in models),
            'Make cut DTM and all model meshes visible in the active view layer.')
    material = bpy.data.materials.get(MATERIAL_NAME)
    require(material is not None, f'Material {MATERIAL_NAME} not found.')
    collection = bpy.data.collections.get(OUTPUT_COLLECTION)
    require(collection is not None, 'Output collection not found.')
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    print('\n--- Extracting boundaries ---')
    tc, te = boundary(terrain, dg)
    tl = loops_from_edges(tc, te)
    ml = sampled_model_contour(models, dg)
    outer, inner = choose_loops(tl, ml)
    coords, triangles, origin = triangulate(outer, inner)
    center, coeff = fit_uv(terrain, dg)
    # Use the same geographic mapping as the DTM.
    xy = np.array([p[:2] for p in coords], dtype=np.float64)
    uv = np.column_stack((xy-center, np.ones(len(xy)))) @ coeff
    mesh = bpy.data.meshes.new(OUTPUT_NAME+'_Mesh')
    obj = None
    try:
        mesh.from_pydata([tuple(p-origin) for p in coords], [], triangles)
        mesh.update()
        require(not mesh.validate(verbose=True), 'Generated mesh required repairs.')
        mesh.materials.append(material)
        layer = mesh.uv_layers.new(name=UV_NAME)
        for loop in mesh.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
        obj = bpy.data.objects.new(OUTPUT_NAME, mesh)
        obj.location = origin
        collection.objects.link(obj)
        bpy.context.view_layer.update()
        # Compare actual world-space coordinates against the source boundaries.
        seam_error = max((obj.matrix_world @ v.co - p).length
                         for v,p in zip(mesh.vertices,coords))
        require(seam_error <= SEAM_TOL,
                f'World-space seam error too large: {seam_error}')
    except Exception:
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        raise
    print('\n--- Transition completed ---')
    print(f'Object: {obj.name}')
    print(f'Vertices: {len(mesh.vertices):,}')
    print(f'Faces: {len(mesh.polygons):,}')
    print(f'Maximum generated vertex error: {seam_error:.8f} m')
    print(f'Material: {material.name}; UV: {UV_NAME}')
    print('Original geometries unchanged.')
    print('Inner edge intentionally overlaps the model and is lowered. Inspect for gaps, protrusions and z-fighting.')


if __name__ == '__main__':
    main()
