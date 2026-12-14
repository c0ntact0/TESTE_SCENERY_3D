
import bpy
import numpy as np
from mathutils import Matrix, Vector


# ============================================================
# CONFIGURATION
# ============================================================

TERRAIN_NAME = "almendres_dtm"
ROOT_NAME = "Cromeleque_Origin"

GCP_VERTICAL_COLLECTION = "GCP_Vertical"
GCP_MODEL_COLLECTION = "GCP_Model"
GCP_TERRAIN_COLLECTION = "GCP_Terrain"

MODE = "PREVIEW"  # PREVIEW, TRANSLATION or TILT
METHOD = "MEDIAN"  # MEDIAN or MEAN


# ============================================================
# CONFIGURATION VALIDATION
# ============================================================

if MODE not in ("PREVIEW", "TRANSLATION", "TILT"):
    raise ValueError(f"Invalid MODE: {MODE}")

if METHOD not in ("MEDIAN", "MEAN"):
    raise ValueError(f"Invalid METHOD: {METHOD}")

bpy.context.view_layer.update()

terrain = bpy.data.objects[TERRAIN_NAME]
root = bpy.data.objects[ROOT_NAME]

meshes = [
    obj for obj in root.children_recursive
    if obj.type == 'MESH'
]

if not meshes:
    raise RuntimeError("No model meshes found.")

points = sorted(
    [
        obj for obj in
        bpy.data.collections[GCP_VERTICAL_COLLECTION].all_objects
        if obj.type == 'EMPTY'
    ],
    key=lambda obj: obj.name
)

if len(points) < 3:
    raise RuntimeError("Insufficient vertical control points.")


# ============================================================
# RAY CASTING FUNCTIONS
# ============================================================

def prepare(obj, depsgraph):

    evaluated = obj.evaluated_get(depsgraph)
    matrix = evaluated.matrix_world.copy()
    inverse = matrix.inverted()

    return evaluated, matrix, inverse


def refresh_geometry():

    bpy.context.view_layer.update()

    depsgraph = bpy.context.evaluated_depsgraph_get()

    terrain_data = prepare(terrain, depsgraph)

    model_data = [
        prepare(obj, depsgraph)
        for obj in meshes
    ]

    z_top = max(
        (matrix @ Vector(corner)).z
        for obj, matrix, _ in [terrain_data] + model_data
        for corner in obj.bound_box
    ) + 10.0

    return terrain_data, model_data, z_top


def get_z(data, x, y, z_top):

    obj, matrix, inverse = data

    origin = inverse @ Vector((x, y, z_top))

    direction = (
        inverse.to_3x3() @ Vector((0, 0, -1))
    ).normalized()

    hit, location, normal, index = obj.ray_cast(
        origin,
        direction
    )

    if hit:
        return (matrix @ location).z

    return None


def get_model_z(model_data, x, y, z_top):

    values = []

    for data in model_data:

        z = get_z(data, x, y, z_top)

        if z is not None:
            values.append(z)

    return max(values) if values else None


def calculate_rmse(values):

    values = np.asarray(values, dtype=np.float64)

    return float(np.sqrt(np.mean(values ** 2)))


# ============================================================
# INITIAL VERTICAL CONTROL POINTS
# ============================================================

terrain_data, model_data, z_top = refresh_geometry()

samples = []

print("\n--- Vertical control points ---")

for point in points:

    x, y, _ = point.matrix_world.translation

    z_terrain = get_z(
        terrain_data, x, y, z_top
    )

    z_model = get_model_z(
        model_data, x, y, z_top
    )

    if z_terrain is None or z_model is None:

        print(f"{point.name}: No intersection")
        continue

    delta = z_terrain - z_model

    samples.append({
        "name": point.name,
        "x": x,
        "y": y,
        "z_terrain": z_terrain,
        "z_model": z_model,
        "delta": delta
    })

    print(
        f"{point.name}: "
        f"DTM={z_terrain:.3f} m, "
        f"Model={z_model:.3f} m, "
        f"Delta={delta:+.3f} m"
    )

if len(samples) < 3:

    raise RuntimeError(
        "Insufficient valid vertical control points."
    )

deltas = np.array(
    [sample["delta"] for sample in samples],
    dtype=np.float64
)


# ============================================================
# VERTICAL TRANSLATION ANALYSIS
# ============================================================

if METHOD == "MEDIAN":

    dz = float(np.median(deltas))

else:

    dz = float(np.mean(deltas))

translation_residuals = deltas - dz

rmse_before = calculate_rmse(deltas)

rmse_translation = calculate_rmse(
    translation_residuals
)

print("\n--- Vertical alignment ---")

print(f"Valid points: {len(samples)}")
print(f"Method: {METHOD}")
print(f"Translation Z: {dz:+.4f} m")
print(f"RMSE before: {rmse_before:.4f} m")
print(f"RMSE after: {rmse_translation:.4f} m")

print(
    f"Maximum residual: "
    f"{max(abs(translation_residuals)):.4f} m"
)

print("\n--- Translation residual errors ---")

for sample, residual in zip(
    samples,
    translation_residuals
):

    print(
        f"{sample['name']}: "
        f"{residual:+.4f} m"
    )


# ============================================================
# TILT ANALYSIS
# ============================================================

XY = np.array(
    [
        (sample["x"], sample["y"])
        for sample in samples
    ],
    dtype=np.float64
)

DZ = deltas.copy()

# Center coordinates
center = XY.mean(axis=0)

XYc = XY - center

# Least squares plane fitting
A = np.column_stack((
    XYc[:, 0],
    XYc[:, 1],
    np.ones(len(XYc))
))

if np.linalg.matrix_rank(A) < 3:

    raise RuntimeError(
        "Invalid vertical control point distribution."
    )

a, b, c = np.linalg.lstsq(
    A,
    DZ,
    rcond=None
)[0]

# Estimated inclination corrections
rotation_x = np.degrees(np.arctan(b))
rotation_y = -np.degrees(np.arctan(a))

inclination = np.degrees(
    np.arctan(np.hypot(a, b))
)

# Predicted corrections
predicted = A @ np.array([a, b, c])

predicted_residuals = DZ - predicted

rmse_predicted = calculate_rmse(
    predicted_residuals
)

print("\n--- Tilt analysis ---")

print(f"Center X: {center[0]:.4f}")
print(f"Center Y: {center[1]:.4f}")

print(f"Slope X: {a:+.6f} m/m")
print(f"Slope Y: {b:+.6f} m/m")

print(
    f"Estimated rotation X: "
    f"{rotation_x:+.4f} degrees"
)

print(
    f"Estimated rotation Y: "
    f"{rotation_y:+.4f} degrees"
)

print(
    f"Total inclination: "
    f"{inclination:.4f} degrees"
)

print(f"Vertical correction: {c:+.4f} m")

print("\n--- Predicted tilt residual errors ---")

for sample, residual in zip(
    samples,
    predicted_residuals
):

    print(
        f"{sample['name']}: "
        f"{residual:+.4f} m"
    )

print(f"\nPredicted RMSE: {rmse_predicted:.4f} m")

print(
    f"Maximum residual: "
    f"{max(abs(predicted_residuals)):.4f} m"
)


# ============================================================
# BUILD TRANSFORMATION MATRICES
# ============================================================

# Rotation pivot
pivot = Vector((
    float(center[0]),
    float(center[1]),
    float(np.mean([
        sample["z_model"]
        for sample in samples
    ]))
))

# Estimated normal of the correction plane
normal = Vector((
    -float(a),
    -float(b),
    1.0
)).normalized()

# Quaternion rotation
quaternion = Vector(
    (0, 0, 1)
).rotation_difference(normal)

rotation = quaternion.to_matrix().to_4x4()

# Vertical correction associated with tilt
translation = Matrix.Translation(
    Vector((0, 0, float(c)))
)

# Rigid tilt transformation
transform_tilt = (
    translation
    @ Matrix.Translation(pivot)
    @ rotation
    @ Matrix.Translation(-pivot)
)

# Translation-only transformation
transform_z = Matrix.Translation(
    Vector((0, 0, dz))
)


# ============================================================
# HORIZONTAL CONTROL POINTS
# ============================================================

model_collection = bpy.data.collections[
    GCP_MODEL_COLLECTION
]

terrain_collection = bpy.data.collections[
    GCP_TERRAIN_COLLECTION
]

terrain_references = {
    obj.name: obj
    for obj in terrain_collection.all_objects
    if obj.type == 'EMPTY'
}

horizontal_pairs = []

model_points = sorted(
    [
        obj for obj in model_collection.all_objects
        if obj.type == 'EMPTY'
    ],
    key=lambda obj: obj.name
)

for obj in model_points:

    if not obj.name.startswith("M"):
        continue

    target_name = "T" + obj.name[1:]

    target = terrain_references.get(target_name)

    if target is None:

        raise RuntimeError(
            f"Missing horizontal reference: "
            f"{target_name}"
        )

    horizontal_pairs.append({
        "model": obj,
        "terrain": target,
        "original": obj.matrix_world.copy(),
        "target_position": (
            target.matrix_world.translation.copy()
        )
    })

if len(horizontal_pairs) < 3:

    raise RuntimeError(
        "Insufficient horizontal control point pairs."
    )


def horizontal_rmse(transform=None):

    errors = []

    for pair in horizontal_pairs:

        p = pair["original"].translation.copy()

        if transform is not None:
            p = transform @ p

        t = pair["target_position"]

        error = (p - t).to_2d().length

        errors.append(error)

    return calculate_rmse(errors)


# ============================================================
# VALIDATE TRANSFORMATION USING ACTUAL RAY CASTING
# ============================================================

original_matrix = root.matrix_world.copy()


def validate_transformation(transform, label):

    actual_residuals = []

    try:

        # Temporarily transform model
        root.matrix_world = transform @ original_matrix

        # Refresh evaluated geometry
        terrain_data, model_data, z_top = (
            refresh_geometry()
        )

        print(f"\n--- {label} ---")

        for sample in samples:

            x = sample["x"]
            y = sample["y"]

            z_terrain = get_z(
                terrain_data,
                x,
                y,
                z_top
            )

            z_model = get_model_z(
                model_data,
                x,
                y,
                z_top
            )

            if z_terrain is None or z_model is None:

                raise RuntimeError(
                    f"{sample['name']}: "
                    f"No intersection after transformation"
                )

            residual = z_terrain - z_model

            actual_residuals.append(residual)

            print(
                f"{sample['name']}: "
                f"{residual:+.4f} m"
            )

    finally:

        # Always restore original model transformation
        root.matrix_world = original_matrix

        bpy.context.view_layer.update()

    actual_residuals = np.asarray(
        actual_residuals,
        dtype=np.float64
    )

    return {
        "residuals": actual_residuals,
        "rmse": calculate_rmse(actual_residuals),
        "max_residual": float(
            max(abs(actual_residuals))
        )
    }


# Validate translation
translation_result = validate_transformation(
    transform_z,
    "Actual translation residuals"
)

# Validate tilt
tilt_result = validate_transformation(
    transform_tilt,
    "Actual tilt residuals"
)


# ============================================================
# FINAL COMPARISON
# ============================================================

xy_rmse_before = horizontal_rmse()

xy_rmse_translation = horizontal_rmse(
    transform_z
)

xy_rmse_tilt = horizontal_rmse(
    transform_tilt
)

print("\n--- Final vertical comparison ---")

print(f"Pivot: {tuple(pivot)}")

print(
    f"Original RMSE: "
    f"{rmse_before:.4f} m"
)

print(
    f"Predicted translation RMSE: "
    f"{rmse_translation:.4f} m"
)

print(
    f"Actual translation RMSE: "
    f"{translation_result['rmse']:.4f} m"
)

print(
    f"Predicted tilt RMSE: "
    f"{rmse_predicted:.4f} m"
)

print(
    f"Actual tilt RMSE: "
    f"{tilt_result['rmse']:.4f} m"
)

print(
    f"Maximum tilt residual: "
    f"{tilt_result['max_residual']:.4f} m"
)

print("\n--- Horizontal alignment ---")

print(
    f"XY RMSE before: "
    f"{xy_rmse_before:.4f} m"
)

print(
    f"XY RMSE after translation: "
    f"{xy_rmse_translation:.4f} m"
)

print(
    f"XY RMSE after tilt: "
    f"{xy_rmse_tilt:.4f} m"
)

print(
    f"XY RMSE variation after tilt: "
    f"{xy_rmse_tilt - xy_rmse_before:+.4f} m"
)


# ============================================================
# APPLY SELECTED TRANSFORMATION
# ============================================================

selected_transform = None

if MODE == "TRANSLATION":

    selected_transform = transform_z

elif MODE == "TILT":

    selected_transform = transform_tilt


if selected_transform is not None:

    descendants = set(root.children_recursive)

    independent_points = [
        pair for pair in horizontal_pairs
        if pair["model"] not in descendants
    ]

    try:

        root.matrix_world = (
            selected_transform @ original_matrix
        )

        bpy.context.view_layer.update()

        # Transform independent model reference points
        for pair in independent_points:

            pair["model"].matrix_world = (
                selected_transform @ pair["original"]
            )

        bpy.context.view_layer.update()

    except Exception:

        # Restore model and independent reference points
        root.matrix_world = original_matrix

        for pair in independent_points:

            pair["model"].matrix_world = (
                pair["original"]
            )

        bpy.context.view_layer.update()

        raise

    print("\n--- Transformation applied ---")
    print(f"Mode: {MODE}")

else:

    print("\n--- Preview completed ---")
    print("Original transformation restored.")
    print("No permanent changes applied.")
