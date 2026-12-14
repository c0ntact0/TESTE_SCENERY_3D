
import bpy
import numpy as np
from mathutils import Matrix

# Configuration
ROOT_NAME = "Cromeleque_Origin"
N_POINTS = 6
APPLY = False

bpy.context.view_layer.update()

root = bpy.data.objects[ROOT_NAME]

# Reference points
terrain_points = [
    bpy.data.objects[f"T{i:02d}"]
    for i in range(1, N_POINTS + 1)
]

model_points = [
    bpy.data.objects[f"M{i:02d}"]
    for i in range(1, N_POINTS + 1)
]

# World coordinates (XY)
T = np.array([
    tuple(obj.matrix_world.translation)[:2]
    for obj in terrain_points
])

M = np.array([
    tuple(obj.matrix_world.translation)[:2]
    for obj in model_points
])

# Centroids
Tc = T.mean(axis=0)
Mc = M.mean(axis=0)

# Centered coordinates
X = M - Mc
Y = T - Tc

if np.linalg.matrix_rank(X) < 2:
    raise RuntimeError("Invalid control point distribution.")

# Calculate rotation using SVD
H = X.T @ Y
U, S, Vt = np.linalg.svd(H)

D = np.eye(2)

if np.linalg.det(Vt.T @ U.T) < 0:
    D[-1, -1] = -1

R = Vt.T @ D @ U.T

# Uniform scale
scale = np.sum(S * np.diag(D)) / np.sum(X ** 2)

# Translation
translation = Tc - scale * (R @ Mc)

# Rotation angle
angle = np.degrees(
    np.arctan2(R[1, 0], R[0, 0])
)

# Residual errors
predicted = scale * (M @ R.T) + translation

errors = np.linalg.norm(
    predicted - T,
    axis=1
)

rmse = np.sqrt(np.mean(errors ** 2))

# Transformation report
print("\n--- Alignment ---")
print(f"Scale: {scale:.6f}")
print(f"Rotation Z: {angle:.6f} degrees")
print(f"Translation X: {translation[0]:.6f}")
print(f"Translation Y: {translation[1]:.6f}")

print("\n--- Residual errors ---")

for i, error in enumerate(errors, start=1):
    print(f"Point {i:02d}: {error:.4f} m")

print(f"\nRMSE: {rmse:.4f} m")

# Preserve the current vertical pivot
z = root.matrix_world.translation.z

# Build transformation matrix
A = Matrix((
    (scale * R[0, 0], scale * R[0, 1], 0, translation[0]),
    (scale * R[1, 0], scale * R[1, 1], 0, translation[1]),
    (0, 0, scale, z * (1 - scale)),
    (0, 0, 0, 1)
))

# Apply transformation
if APPLY:
    root.matrix_world = A @ root.matrix_world

    for obj in model_points:
        obj.matrix_world = A @ obj.matrix_world

    bpy.context.view_layer.update()

    print("\nTransformation applied.")
else:
    print("\nPreview only. No changes applied.")
