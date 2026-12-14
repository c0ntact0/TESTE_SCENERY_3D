
import bpy
import numpy as np

from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ============================================================
# CONFIGURATION
# ============================================================

TERRAIN_NAME = "almendres_dtm"
ROOT_NAME = "Cromeleque_Origin"

OUTPUT_NAME = "almendres_dtm_buffer"
OUTPUT_COLLECTION = "Terrain_Integration"

BUFFER = 1.0
SUBDIVISION_LEVEL = 2

APPLY_MODIFIER = False
HIDE_ORIGINAL = True

ATTRIBUTE_NAME = "cromeleque_buffer_mask"


# ============================================================
# VALIDATION
# ============================================================

if bpy.app.version < (4, 0, 0):
    raise RuntimeError("Blender 4.0 or later is required.")

if bpy.context.mode != 'OBJECT':
    raise RuntimeError("Object Mode is required.")

if BUFFER < 0:
    raise ValueError("BUFFER must be non-negative.")

if SUBDIVISION_LEVEL not in range(5):
    raise ValueError("Invalid subdivision level.")

terrain = bpy.data.objects.get(TERRAIN_NAME)
root = bpy.data.objects.get(ROOT_NAME)

if terrain is None:
    raise RuntimeError(
        f"Terrain '{TERRAIN_NAME}' not found."
    )

if root is None:
    raise RuntimeError(
        f"Model root '{ROOT_NAME}' not found."
    )

if terrain.type != 'MESH':
    raise RuntimeError("Terrain must be a mesh.")

if root.type != 'EMPTY':
    raise RuntimeError("Model root must be an Empty.")

if terrain.modifiers:
    raise RuntimeError(
        "Original terrain contains modifiers."
    )

if bpy.data.objects.get(OUTPUT_NAME):
    raise RuntimeError(
        f"Object '{OUTPUT_NAME}' already exists. "
        "Remove it before running again."
    )

model_meshes = [
    obj for obj in root.children_recursive
    if obj.type == 'MESH'
]

if not model_meshes:
    raise RuntimeError("No model meshes found.")

if terrain in model_meshes:
    raise RuntimeError(
        "Terrain belongs to the model hierarchy."
    )

bpy.context.view_layer.update()

depsgraph = bpy.context.evaluated_depsgraph_get()


# ============================================================
# READ WORLD COORDINATES
# ============================================================

def get_world_coordinates(mesh, matrix):

    coords = np.empty(
        len(mesh.vertices) * 3,
        dtype=np.float32
    )

    mesh.vertices.foreach_get("co", coords)

    coords = coords.reshape((-1, 3))

    transform = np.array(
        matrix,
        dtype=np.float64
    )

    return (
        coords @ transform[:3, :3].T
        + transform[:3, 3]
    )


# ============================================================
# BUILD PROJECTED BVH TREES
# ============================================================

def build_projected_bvh(obj):

    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.data

    coords = get_world_coordinates(
        mesh,
        evaluated.matrix_world
    )

    if len(coords) == 0:
        return None

    # Horizontal projection onto the XY plane
    coords[:, 2] = 0.0

    mesh.calc_loop_triangles()

    triangles = []

    for triangle in mesh.loop_triangles:

        indices = tuple(triangle.vertices)

        p0, p1, p2 = coords[list(indices)]

        # Ignore degenerate projected triangles
        area = abs(
            (p1[0] - p0[0]) * (p2[1] - p0[1])
            -
            (p1[1] - p0[1]) * (p2[0] - p0[0])
        )

        if area > 1e-10:
            triangles.append(indices)

    if not triangles:
        return None

    tree = BVHTree.FromPolygons(
        coords.tolist(),
        triangles,
        all_triangles=True
    )

    return {
        "name": obj.name,
        "tree": tree,
        "xmin": float(coords[:, 0].min()),
        "xmax": float(coords[:, 0].max()),
        "ymin": float(coords[:, 1].min()),
        "ymax": float(coords[:, 1].max()),
        "triangles": len(triangles)
    }


print("\n--- Building projected model ---")

projected = []

for obj in model_meshes:

    data = build_projected_bvh(obj)

    if data is not None:

        projected.append(data)

        print(
            f"{obj.name}: "
            f"{data['triangles']:,} triangles"
        )

if not projected:
    raise RuntimeError("Model projection is empty.")


# ============================================================
# MODEL BOUNDS
# ============================================================

xmin = min(d["xmin"] for d in projected)
xmax = max(d["xmax"] for d in projected)

ymin = min(d["ymin"] for d in projected)
ymax = max(d["ymax"] for d in projected)

print("\n--- Model bounds ---")

print(f"X min: {xmin:.4f}")
print(f"X max: {xmax:.4f}")
print(f"Y min: {ymin:.4f}")
print(f"Y max: {ymax:.4f}")

print(f"Width: {xmax - xmin:.4f} m")
print(f"Length: {ymax - ymin:.4f} m")

print(f"Buffer: {BUFFER:.4f} m")


# ============================================================
# HORIZONTAL DISTANCE TEST
# ============================================================

def within_buffer(x, y, distance):

    point = Vector((
        float(x),
        float(y),
        0.0
    ))

    for data in projected:

        # Fast bounding-box rejection
        if not (
            data["xmin"] - distance
            <= x
            <= data["xmax"] + distance
            and
            data["ymin"] - distance
            <= y
            <= data["ymax"] + distance
        ):
            continue

        location, normal, index, dist = (
            data["tree"].find_nearest(
                point,
                float(distance) + 1e-6
            )
        )

        if location is not None:

            if dist <= distance + 1e-6:
                return True

    return False


# ============================================================
# CREATE OUTPUT COLLECTION
# ============================================================

collection = bpy.data.collections.get(
    OUTPUT_COLLECTION
)

if collection is None:

    collection = bpy.data.collections.new(
        OUTPUT_COLLECTION
    )

    bpy.context.scene.collection.children.link(
        collection
    )


# ============================================================
# CREATE OUTPUT TERRAIN
# ============================================================

cut_terrain = terrain.copy()
cut_terrain.data = terrain.data.copy()

cut_terrain.name = OUTPUT_NAME
cut_terrain.data.name = OUTPUT_NAME + "_Mesh"

collection.objects.link(cut_terrain)

cut_terrain.matrix_world = (
    terrain.matrix_world.copy()
)

cut_terrain.hide_viewport = False
cut_terrain.hide_render = False
cut_terrain.hide_set(False)

original_faces = len(terrain.data.polygons)

if original_faces == 0:
    raise RuntimeError("Original terrain has no faces.")

original_uv_maps = [
    uv.name for uv in terrain.data.uv_layers
]

original_materials = [
    mat.name if mat is not None else None
    for mat in terrain.data.materials
]

bpy.ops.object.select_all(action='DESELECT')

cut_terrain.select_set(True)

bpy.context.view_layer.objects.active = (
    cut_terrain
)

bpy.context.view_layer.update()


# ============================================================
# LINEAR SUBDIVISION
# ============================================================

if SUBDIVISION_LEVEL > 0:

    modifier = cut_terrain.modifiers.new(
        name="Linear Subdivision",
        type='SUBSURF'
    )

    modifier.subdivision_type = 'SIMPLE'

    modifier.levels = SUBDIVISION_LEVEL
    modifier.render_levels = SUBDIVISION_LEVEL

    # Preserve linear UV interpolation
    modifier.uv_smooth = 'NONE'

    bpy.ops.object.modifier_apply(
        modifier=modifier.name
    )

bpy.context.view_layer.update()

mesh = cut_terrain.data

n_vertices = len(mesh.vertices)
n_faces = len(mesh.polygons)

print("\n--- Terrain subdivision ---")

print(f"Original faces: {original_faces:,}")
print(f"Subdivision level: {SUBDIVISION_LEVEL}")
print(f"Subdivided vertices: {n_vertices:,}")
print(f"Subdivided faces: {n_faces:,}")

print(
    f"Increase factor: "
    f"{n_faces / original_faces:.2f}"
)


# ============================================================
# READ SUBDIVIDED TERRAIN GEOMETRY
# ============================================================

world_coords = get_world_coordinates(
    mesh,
    cut_terrain.matrix_world
)

loop_vertices = np.empty(
    len(mesh.loops),
    dtype=np.int32
)

mesh.loops.foreach_get(
    "vertex_index",
    loop_vertices
)

loop_start = np.empty(
    n_faces,
    dtype=np.int32
)

mesh.polygons.foreach_get(
    "loop_start",
    loop_start
)

loop_x = world_coords[loop_vertices, 0]
loop_y = world_coords[loop_vertices, 1]

face_xmin = np.minimum.reduceat(
    loop_x,
    loop_start
)

face_xmax = np.maximum.reduceat(
    loop_x,
    loop_start
)

face_ymin = np.minimum.reduceat(
    loop_y,
    loop_start
)

face_ymax = np.maximum.reduceat(
    loop_y,
    loop_start
)


# ============================================================
# FIND CANDIDATE FACES
# ============================================================

# The bounding box is only used as a prefilter.
# The actual cut is determined by the BVH.

candidate_mask = (
    (face_xmax >= xmin - BUFFER)
    &
    (face_xmin <= xmax + BUFFER)
    &
    (face_ymax >= ymin - BUFFER)
    &
    (face_ymin <= ymax + BUFFER)
)

candidates = np.flatnonzero(
    candidate_mask
)

if len(candidates) == 0:
    raise RuntimeError("No candidate faces found.")

print("\n--- Candidate faces ---")

print(f"Candidates: {len(candidates):,}")

print(
    f"Percentage: "
    f"{100 * len(candidates) / n_faces:.2f}%"
)


# ============================================================
# COMPUTE BUFFER CUT MASK
# ============================================================

cut_mask = np.zeros(
    n_faces,
    dtype=np.bool_
)

face_radii = []

print("\n--- Calculating buffer cut ---")

for i, face_index in enumerate(candidates):

    polygon = mesh.polygons[int(face_index)]

    indices = list(polygon.vertices)

    xy = world_coords[indices, :2]

    center = xy.mean(axis=0)

    # Maximum horizontal distance from the
    # face center to any of its vertices
    radius = float(
        np.linalg.norm(
            xy - center,
            axis=1
        ).max()
    )

    face_radii.append(radius)

    # Conservative removal criterion
    distance = BUFFER + radius

    cut_mask[face_index] = within_buffer(
        center[0],
        center[1],
        distance
    )

    if (i + 1) % 5000 == 0:

        print(
            f"Processed: "
            f"{i + 1:,}/{len(candidates):,}"
        )

removed_faces = int(
    np.count_nonzero(cut_mask)
)

if removed_faces == 0:
    raise RuntimeError("No faces selected.")

if removed_faces == n_faces:
    raise RuntimeError("Entire terrain selected.")

expected_faces = n_faces - removed_faces

print("\n--- Cut statistics ---")

print(f"Buffer: {BUFFER:.4f} m")
print(f"Subdivided faces: {n_faces:,}")
print(f"Removed faces: {removed_faces:,}")
print(f"Remaining faces: {expected_faces:,}")

print(
    f"Removed percentage: "
    f"{100 * removed_faces / n_faces:.4f}%"
)

print(
    f"Mean candidate face radius: "
    f"{np.mean(face_radii):.4f} m"
)

print(
    f"Maximum candidate face radius: "
    f"{max(face_radii):.4f} m"
)


# ============================================================
# CREATE FACE ATTRIBUTE
# ============================================================

attribute = mesh.attributes.get(
    ATTRIBUTE_NAME
)

if attribute is not None:

    mesh.attributes.remove(attribute)

attribute = mesh.attributes.new(
    name=ATTRIBUTE_NAME,
    type='BOOLEAN',
    domain='FACE'
)

attribute.data.foreach_set(
    "value",
    cut_mask
)

mesh.update()


# ============================================================
# CREATE GEOMETRY NODES
# ============================================================

group = bpy.data.node_groups.new(
    "Cromeleque_Buffer_Cut",
    'GeometryNodeTree'
)

group.interface.new_socket(
    name="Geometry",
    in_out='INPUT',
    socket_type='NodeSocketGeometry'
)

group.interface.new_socket(
    name="Geometry",
    in_out='OUTPUT',
    socket_type='NodeSocketGeometry'
)

nodes = group.nodes
links = group.links

input_node = nodes.new(
    'NodeGroupInput'
)

output_node = nodes.new(
    'NodeGroupOutput'
)

named_attribute = nodes.new(
    'GeometryNodeInputNamedAttribute'
)

named_attribute.data_type = 'BOOLEAN'

named_attribute.inputs["Name"].default_value = (
    ATTRIBUTE_NAME
)

delete_geometry = nodes.new(
    'GeometryNodeDeleteGeometry'
)

delete_geometry.domain = 'FACE'
delete_geometry.mode = 'ALL'

input_node.location = (-400, 100)
named_attribute.location = (-400, -100)
delete_geometry.location = (-100, 100)
output_node.location = (150, 100)

links.new(
    input_node.outputs["Geometry"],
    delete_geometry.inputs["Geometry"]
)

links.new(
    named_attribute.outputs["Attribute"],
    delete_geometry.inputs["Selection"]
)

links.new(
    delete_geometry.outputs["Geometry"],
    output_node.inputs["Geometry"]
)


# ============================================================
# ADD CUT MODIFIER
# ============================================================

modifier = cut_terrain.modifiers.new(
    name="Cromeleque Buffer Cut",
    type='NODES'
)

modifier.node_group = group

bpy.context.view_layer.update()


# ============================================================
# VALIDATE GEOMETRY
# ============================================================

depsgraph = bpy.context.evaluated_depsgraph_get()

evaluated = cut_terrain.evaluated_get(
    depsgraph
)

actual_faces = len(
    evaluated.data.polygons
)

output_uv_maps = [
    uv.name for uv in evaluated.data.uv_layers
]

output_materials = [
    mat.name if mat is not None else None
    for mat in evaluated.data.materials
]

print("\n--- Geometry validation ---")

print(f"Expected faces: {expected_faces:,}")
print(f"Actual faces: {actual_faces:,}")

if actual_faces != expected_faces:

    raise RuntimeError(
        "Unexpected number of resulting faces."
    )

if not all(
    name in output_uv_maps
    for name in original_uv_maps
):

    raise RuntimeError(
        "Original UV maps were not preserved."
    )

if output_materials != original_materials:

    raise RuntimeError(
        "Original material slots were not preserved."
    )

print("Face count validation: PASS")
print("UV map validation: PASS")
print("Material validation: PASS")


# ============================================================
# OPTIONAL: APPLY CUT MODIFIER
# ============================================================

if APPLY_MODIFIER:

    bpy.ops.object.modifier_apply(
        modifier=modifier.name
    )

    print("Cut modifier applied.")

else:

    print("Cut modifier preserved.")


# ============================================================
# MANAGE VISIBILITY
# ============================================================

if HIDE_ORIGINAL:

    terrain.hide_set(True)
    terrain.hide_render = True


# ============================================================
# FINAL REPORT
# ============================================================

print("\n--- Buffer cut completed ---")

print(f"Original terrain: {terrain.name}")
print(f"Output terrain: {cut_terrain.name}")

print(f"Buffer: {BUFFER:.4f} m")
print(f"Subdivision level: {SUBDIVISION_LEVEL}")

print(f"Original faces: {original_faces:,}")
print(f"Subdivided faces: {n_faces:,}")
print(f"Removed faces: {removed_faces:,}")
print(f"Remaining faces: {actual_faces:,}")

print("UV maps:", output_uv_maps)
print("Materials:", output_materials)

print(f"Cut modifier applied: {APPLY_MODIFIER}")

print("\nOriginal terrain preserved.")
print("Photogrammetric model preserved.")
