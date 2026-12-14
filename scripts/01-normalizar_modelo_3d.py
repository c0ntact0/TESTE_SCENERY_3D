
import bpy
from mathutils import Vector, Matrix

# Configuração
NAME = "Cromeleque_Origin"
COLLECTION = "Cromeleque"

# Objeto principal do modelo importado
root = bpy.context.active_object

if root is None:
    raise RuntimeError("Seleciona o objeto principal do modelo.")

if root.type != 'EMPTY':
    raise RuntimeError("O objeto selecionado deve ser um Empty.")

bpy.context.view_layer.update()

# Obter toda a hierarquia
objects = [root] + list(root.children_recursive)

meshes = [obj for obj in objects if obj.type == 'MESH']
empties = [obj for obj in objects if obj.type == 'EMPTY']

if not meshes:
    raise RuntimeError("Não foram encontradas malhas.")

if len(objects) != len(meshes) + len(empties):
    raise RuntimeError("A hierarquia contém outros tipos de objetos.")

# Guardar as transformações globais
matrices = {
    obj: obj.matrix_world.copy()
    for obj in meshes
}

# Calcular os limites globais do modelo
points = [
    matrices[obj] @ Vector(corner)
    for obj in meshes
    for corner in obj.bound_box
]

xmin = min(p.x for p in points)
xmax = max(p.x for p in points)

ymin = min(p.y for p in points)
ymax = max(p.y for p in points)

zmin = min(p.z for p in points)
zmax = max(p.z for p in points)

# Centro horizontal e base vertical
origin = Vector((
    (xmin + xmax) / 2,
    (ymin + ymax) / 2,
    zmin
))

# Criar coleção
collection = bpy.data.collections.get(COLLECTION)

if collection is None:
    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)

# Criar novo Empty
empty = bpy.data.objects.new(NAME, None)
collection.objects.link(empty)

empty.empty_display_type = 'PLAIN_AXES'
empty.empty_display_size = 5
empty.location = origin

bpy.context.view_layer.update()

inverse = empty.matrix_world.inverted()

# Associar diretamente as malhas ao novo Empty
for obj in meshes:

    obj.parent = empty
    obj.parent_type = 'OBJECT'

    # Preservar a transformação global
    obj.matrix_basis = Matrix.Identity(4)
    obj.matrix_parent_inverse = inverse @ matrices[obj]

    # Mover para a nova coleção
    if collection not in obj.users_collection:
        collection.objects.link(obj)

    for old_collection in list(obj.users_collection):
        if old_collection != collection:
            old_collection.objects.unlink(obj)

bpy.context.view_layer.update()

# Validar as transformações antes de apagar os Empties
for obj in meshes:
    error = max(
        abs(obj.matrix_world[i][j] - matrices[obj][i][j])
        for i in range(4)
        for j in range(4)
    )

    if error > 0.0001:
        raise RuntimeError(
            f"Erro de transformação em {obj.name}: {error}"
        )

# Remover os Empties originais
for obj in empties:
    bpy.data.objects.remove(obj, do_unlink=True)

empty.name = NAME

# Selecionar apenas o novo Empty
bpy.ops.object.select_all(action='DESELECT')
empty.select_set(True)
bpy.context.view_layer.objects.active = empty

# Informação sobre o modelo
print("Normalização concluída.")
print("Meshes:", len(meshes))
print("Origin:", tuple(origin))
print("Width:", xmax - xmin)
print("Length:", ymax - ymin)
print("Height:", zmax - zmin)
