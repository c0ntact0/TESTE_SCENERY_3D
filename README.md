Vou usar o caso do Cromeleque dos Almendres para exemplificar. Vou usar o DTM que já tinha importado dos testes [arcAstroVR](https://github.com/c0ntact0/TESTE_ARC_ASTRO_VR) bem como a ortofoto da DGT.  
Neste documento vou usar o termo **DTM** (Digital Terrain Model) mas também posso usar o termo em português **MDT** (Modelo Digital do Terreno).
# Criar terreno de detalhe e textura

Este terreno deve ter o detalhe (definição) suficiente para que seja possível alinhar o modelo 3D com o terreno.

## No QGIS
1. O CRS selecionado (canto inferior direito) deve ser EPSG: 3763
1. Selecionar a layer da ortofoto (`Ortos2018-RGB`) para servir de referência no Map Canvas
1. No Map Canvas, exibir a parte do mapa que deverá ser exportada. Não é a ortofoto que irá ser exportada nesta faze, mas sim a layer DTM (`DGT_MDT-2m`). A área deverá ter $\approx 1\text{km}^2$
1. `Raster->Extraction->Clip Raster by Extent...`
1. Escolher:
    ```
    Input layer: DGT_MDT-2m [EPSG:3763]
    Clipping extent: Use Current Map Canvas Extent
    Clipped (extent): Escolher um ficheiro de saída TIFF
    ```
1. Pressionar `Run` para criar o DTM
1. Clicar com o botão do lado direito na layer da ortofoto e `Export->Save As...`
1. Escolher:
    ```
    Output mode: Rendered Image
    Format GeoTIFF
    Create VRT: Off
    File name: escolher um nome para o ficheiro TIFF
    Calculate from: Layer (escolher a layer do DTM criado anteriormente)
    Resolution (Horizontal/Vertical): 0.25/0.25
    ```
1. Pressionar `OK` para gerar a textura

## No Blender

### Instalar BlenderGIS
Vamos precisar do `BlenderGIS` para importar o DTM e a textura:

1. Ir a [https://github.com/domlysz/BlenderGIS](https://github.com/domlysz/BlenderGIS) e descarregar o repositório como ZIP;
2. No Blender: `Edit->Preferences->Add-ons`
3. Selecionar `Install from Disk`
4. Selecionar o ZIP descarregado
5. Ativar o BlenderGIS se não ficar ativado

### Criar API key para o Maptiler

Esta key será necessária para procurar e escolher o CRS correto no BlenderGIS, neste caso `ETRS89-PRT [1995] / Portugal TM06`. A busca deverá ser feita por `EPSG:3763`
![Pesquisa no Maptiler](images/pesquisa_maptiler.png){width=50%}

### Importar o DTM

1. `GIS->Import->Georeferenced raster`
1. Selecionar o DTM exportado do QGIS
1. Escolher:

    ```
    Mode: DEM raw data build [slow]
    CRS: ETRS89-PRT [1995] / Portugal TM06
    Step: 1
    ```
1. Pressionar `Import georaster` para criar o modelo

### Importar a textura

1. `GIS->Import->Georeferenced raster`
1. Selecionar a textura exportada do QGIS
1. Escolher:

    ```
    Mode: Basemap on Mesh
    Objects: selecionar o objeto criado anteriormente
    Specify raster CRS: On
    CRS: ETRS89-PRT [1995] / Portugal TM06

    Deixar o resto como está. 
    Na geo-referência já deverá estar selecionado CRS: ETRS89-PRT [1995] / Portugal TM06
    ```
1. Pressionar `Import georaster` para importar a textura

### Guardar a textura do terreno em PNG

1. Selecionar o separador UV Editing, na barra superior do Blender. O Image Editor ficará disponível no lado esquerdo.
1. No seletor de imagens do cabeçalho, selecionar a textura TIFF que foi importada através do BlenderGIS.
1. Abrir `Image->Save As...`
1. Selecionar:
    ```
    File Formate: PNG
    Color: RGB
    Color Depth: 8
    ```
1. Pressionar `Save As Image`
1. Confirmar que o nó Image Texture, no Shader Editor, referencia o novo ficheiro PNG.

# Adicionar modelo do cromeleque

Antes de avançar deve ser criada uma cópia do ficheiro Blender apenas com o terreno para backup.

## No Blender

### Importar o modelo

1. `File → Import → glTF 2.0 (.glb/.gltf)`
1. Escolher o modelo do disco e importar

### Normalizar o objeto do cromeleque

Para uniformizar o procedimento, devemos normalizar o objeto, de forma a criar um objeto `Empty` que contenha a hierarquia do objeto. 

1. Selecionar o apenas objeto pai do modelo
1. Abrir o workspace Scripting, criar um novo script no Text Editor e colocar o seguinte código:

    ```python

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

    ```
1. Executar o script através do botão `Run Script` com o cursor sobre o `Text Editor`. O script utiliza as propriedades `matrix_world`, `matrix_basis` e `matrix_parent_inverse` da API do Blender para preservar as transformações das malhas durante a alteração da hierarquia.
1. Para verifica, selecionar o objeto `Cromeleque_origin`, abrir a consola Python (`Shift-F4`) e usar este código:

    ```python
    obj = bpy.context.active_object

    print("Type:", obj.type)
    print("Location:", tuple(obj.location))
    print("Rotation:", tuple(obj.rotation_euler))
    print("Scale:", tuple(obj.scale))
    print("Children:", len(obj.children_recursive))
    ```

    Rotation deve ser (0,0,0) e Scale deve ser (1,1,1)

### Identificar a localização do cromeleque no terreno

1. Oculta temporariamente a coleção Cromeleque através do ícone do olho no Outliner
1. Selecionar o terreno
1. Executar `F3->Frame Selected`
1. Executa `F3->View Top` ou `Numpad 7`
1. Ativar `Material Preview` (`Z->Material Preview`)
1. Fazer zoom sobre a localização do cromeleque na ortofoto
1. Com o terreno visível, colocar o 3D Cursor aproximadamente no centro do monumento, através de Shift + botão direito do rato.

### Deslocar o cromeleque para a localização pretendida

1. Voltar a tornar visível a coleção Cromeleque e selecionar apenas o Cromeleque_Origin no Outliner.
1. Na 3D Viewport, executar:

    `Shift + S->Selection to Cursor`

Todo o modelo será deslocado para a localização do cursor.
Esta é apenas a posição inicial. Ainda será necessário ajustar a orientação, a escala e a altitude.

### Alinhar o cromeleque com a ortofoto (Horizontal)



<!--
O alinhamento deve ser feito usando 3 pontos de referência no modelo do cromeleque que possam ser facilmente identificáveis na ortofoto. Normalmente os menires são a escolha mais obvia.

#### Tornar o modelo parcialmente transparente

Na consola Python (`Shift+F4`)

Tornar o cromeleque transparente

```python
for obj in bpy.data.collections["Cromeleque"].all_objects:
    if obj.type == 'MESH':
        obj.display_type = 'WIRE'
```

Repor a visualização normal

```python
for obj in bpy.data.collections["Cromeleque"].all_objects:
    if obj.type == 'MESH':
        obj.display_type = 'TEXTURED'
```
-->

Para deslocar o cromeleque, selecionar `Cromeleque_Origin` e utilizar:

| Atalho | Operação |
| --- | --- |
| G, Shift + Z | Deslocação horizontal
| R, Z |	Rotação horizontal
| S	| Alteração uniforme da escala
| G, Z | Ajuste da altitude


#### Princípio de funcionamento

Os pontos T pertencem ao terreno e os pontos M ao modelo. O algoritmo determina a transformação que melhor os faz coincidir.

Recomendo utilizar entre quatro e seis pares de pontos, distribuídos pela periferia e pelo interior do cromeleque. Três pontos já permitem efetuar o cálculo, mas utilizar mais pontos permite avaliar melhor os erros de alinhamento.

#### Criar os pontos de referência no terreno

Começar por ocultar a coleção `Cromeleque`, deixando visível apenas o terreno com a ortofotografia.

Colocar a 3D Viewport em vista superior ortográfica (`Numpad 7`).

Para cada menir que consigas identificar claramente:

1. Colocar o 3D Cursor no centro da sua base, utilizando `Shift + botão direito do rato`.
2. Carregar em `Shift + A → Empty → Plain Axes`.
3. Carregar em `F2` e atribuir-lhe o nome `T01`.
4. Repetir o processo para os restantes pontos (`T02`, `T03`, `T04`, etc.).

Criar uma coleção denominada `GCP_Terrain` e colocar nela todos estes Empties.

#### Criar os pontos de referência no cromeleque

Ocultar o terreno e tornar visível a coleção `Cromeleque`.

Manter a vista superior ortográfica e repetir exatamente o mesmo procedimento, identificando os mesmos menires.

Desta vez, utilizar os nomes `M01`, `M02`, `M03`, `M04`, etc., e colocar os Empties numa coleção denominada `GCP_Model`.

É fundamental que cada ponto corresponda ao mesmo elemento físico nas duas representações.

| Terreno | Cromeleque | Correspondência |
| ------- | ---------- | --------------- |
| `T01`   | `M01`      | Menir A         |
| `T02`   | `M02`      | Menir B         |
| `T03`   | `M03`      | Menir C         |
| `T04`   | `M04`      | Menir D         |
| `T05`   | `M05`      | Menir E         |
| `T06`   | `M06`      | Menir F         |

Nesta fase, manter os pontos de referência independentes, sem os associar a objetos pai.

#### Estrutura final no Blender

O Outliner deverá apresentar uma estrutura semelhante à seguinte:

```
Scene Collection
    almendres_dtm
    Cromeleque
        Cromeleque_Origin
            Object_2
            Object_3
            ...
GCP_Terrain
    T01
    T02
    T03
    T04
    T05
    T06
GCP_Model
    M01
    M02
    M03
    M04
    M05
    M06
```

#### Calcular automaticamente o alinhamento

O seguinte script utiliza NumPy, que já está incluído no Blender.

Calcula automaticamente:

- A rotação em torno do eixo Z.
- A escala uniforme.
- A translação nos eixos X e Y.
- O erro residual de cada ponto.
- O erro quadrático médio (RMSE).

A transformação é calculada pelo método dos mínimos quadrados.

Abrir o workspace `Scripting`, criar um novo script no Text Editor e colocar o seguinte código:

```python

import bpy
import numpy as np
from mathutils import Matrix

# Configuration
ROOT_NAME = "Cromeleque_Origin"
N_POINTS = 5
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

```

#### Executar o script

Para executar o script com output:

1. No `Script Editor`dar um nome ao script, e.g. `align_cromeleque.p`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["align_cromeleque.py"].as_string())
    ```

Na primeira execução, manter:

```
APPLY = False
```

Assim, o script apenas calcula os resultados, sem modificar o modelo.

Para ajustar o número de pontos utilizado:

```
N_POINTS = 6
```

Quando o resultado for satisfatório (e.g. RMSE < 0.5):

```
APPLY = True
```

E executar novamente.

O cromeleque e os respetivos pontos de referência serão transformados, enquanto o terreno e os seus pontos permanecerão fixos.

#### Avaliar o rigor do alinhamento

O script deverá produzir um resultado semelhante ao seguinte (valores meramente ilustrativos):

```
--- Alignment ---
Scale: 1.032100
Rotation Z: -12.438000 degrees
Translation X: 2.340000
Translation Y: -1.870000

--- Residual errors ---
Point 01: 0.1200 m
Point 02: 0.2300 m
Point 03: 0.0800 m
Point 04: 0.3100 m
Point 05: 0.1400 m

RMSE: 0.1948 m
```

O RMSE permite quantificar o rigor do alinhamento, o que é particularmente relevante para a documentação científica do TFM.

Convém também reservar alguns pontos adicionais exclusivamente para validação visual, sem os utilizar no cálculo da transformação.

### Alinhamento vertical (eixo Z)

Para o alinhamento em Z, recomendo uma abordagem semelhante à que utilizámos para o alinhamento horizontal, mas com uma diferença importante: **os pontos de referência devem corresponder à superfície do solo e não aos menires**.

Como o modelo fotogramétrico do cromeleque já inclui uma superfície de terreno, podemos utilizar essa superfície para calcular a diferença de altitude relativamente ao MDT.

Existem três abordagens possíveis:

| Método                                | Transformação                       | Recomendação                          |
| ------------------------------------- | ----------------------------------- | ------------------------------------- |
| Ajuste visual                         | Translação Z manual                 | Apenas para ensaios                   |
| Correspondência de pontos de controlo | Translação Z calculada              | Recomendada inicialmente              |
| Ajuste de superfícies                 | Translação Z e eventual rotação X/Y | Se existirem diferenças de inclinação |

Começaria pela segunda abordagem, sem alterar a escala ou a orientação horizontal que já determinámos.

#### Princípio do alinhamento vertical

![Princípio do alinhamento vertical](images/alinhamento_vertical01.svg){width=50%}

Para cada ponto de controlo calculamos:

$$\Delta Z_i=Z\_{\text{MDT},i}-Z\_{\text{Modelo},i}$$

A partir destas diferenças determinamos a translação vertical a aplicar ao `Cromeleque_Origin`.

#### A solução mais simples: utilizar Ray Casting

Ao contrário do alinhamento horizontal, **não é preciso criar dois conjuntos de pontos de referência**.

Como o alinhamento em X e Y já está efetuado, basta criar pontos numa vista superior e calcular automaticamente a altitude das duas superfícies nessa localização.

O Blender disponibiliza o método `Object.ray_cast()`, que permite determinar o ponto de interseção de um raio com a geometria de um objeto.&#x20;

![Um raio vertical permite obter a altitude de cada superfície nas mesmas coordenadas X e Y.](images/alinhamento_vertical02.svg){width=50%}

Um raio vertical permite obter a altitude de cada superfície nas mesmas coordenadas X e Y.

O script irá analisar separadamente as duas geometrias, pelo que uma superfície não impede a deteção da outra.

#### Criar os pontos de referência no Blender

1. Colocar o Blender em vista superior ortográfica, com o cromeleque visível
1. Criar entre 8 e 12 Empties, distribuídos pela superfície fotogramétrica, e coloca-los numa coleção denominada `GCP_Vertical`.
1. Utilizar os nomes `Z01`, `Z02`, `Z03`, etc.
![Exemplo conceptual de distribuição dos pontos de referência vertical.](images/alinhamento_vertical03.svg){width=50%}

Os pontos devem estar sobre zonas de solo sem menires, vegetação ou outros obstáculos. Evita também as extremidades irregulares do modelo fotogramétrico.

A coordenada Z dos Empties é irrelevante, pois o script apenas utiliza as suas coordenadas X e Y.

## **4. Script Python para alinhamento vertical**

Este script utiliza os objetos e a hierarquia que já criámos anteriormente.

Não necessita de entrar em `Edit Mode`, selecionar faces ou modificar as malhas.

```
        f"{point.name}: "        f"DTM={z_terrain:.3f} m, "        f"Model={z_model:.3f} m, "        f"Delta={delta:+.3f} m"    )if len(samples) < 3:    raise RuntimeError(        "Insufficient valid control points."    )deltas = np.array([s[1] for s in samples])# Calculate vertical translationif METHOD == "MEDIAN":    dz = float(np.median(deltas))else:    dz = float(np.mean(deltas))# Residual errorsresiduals = deltas - dzrmse_before = np.sqrt(np.mean(deltas ** 2))rmse_after = np.sqrt(np.mean(residuals ** 2))print("\n--- Vertical alignment ---")print(f"Valid points: {len(samples)}")print(f"Method: {METHOD}")print(f"Translation Z: {dz:+.4f} m")print(f"RMSE before: {rmse_before:.4f} m")print(f"RMSE after: {rmse_after:.4f} m")print(f"Maximum residual: {max(abs(residuals)):.4f} m")print("\n--- Residual errors ---")for (name, _), residual in zip(samples, residuals):    print(f"{name}: {residual:+.4f} m")# Apply vertical translationif APPLY:    matrix = root.matrix_world.copy()    matrix.translation.z += dz    root.matrix_world = matrix    bpy.context.view_layer.update()    print("\nVertical alignment applied.")else:    print("\nPreview only. No changes applied.")
```

Executa inicialmente com `APPLY = False`, tal como fizeste com o script de alinhamento horizontal. Só depois de analisares os resultados deves alterar para `True`.

## **5. Porque utilizar a mediana em vez da média?**

Imagina que obténs as seguintes diferenças de altitude:

### **Diferenças de altitude — exemplo**

Z01

-1.21 m

Z02

-1.15 m

Z03

-1.18 m

Z04

-1.24 m

Z05

-1.19 m

Z06

-3.82 m

Média

# **-1.632 m**

Mediana

# **-1.200 m**

O ponto `Z06` poderá corresponder a um menir, a vegetação ou a um artefacto fotogramétrico.

A mediana é menos sensível a estes valores anómalos. Já a média é a solução que minimiza o erro quadrático quando todos os pontos são considerados igualmente válidos.

Utilizaria inicialmente a mediana e analisaria os pontos com maiores erros residuais.

## **6. E se o modelo estiver inclinado?**

Se, após a translação em Z, verificarmos que os erros apresentam uma distribuição sistemática, poderá existir também uma diferença de inclinação entre as duas superfícies.

**Diferença de altitude**

Resolver com translação Z.

**Diferença de inclinação**

Eventual rotação X e Y.

Nesse caso, poderíamos ajustar um plano às diferenças de altitude:

\\[ \Delta Z(x,y)=ax+by+c \\]

Os coeficientes permitiriam estimar uma eventual inclinação do modelo.

Contudo, não aplicaria automaticamente essa correção, porque uma rotação em X ou Y também pode alterar o alinhamento horizontal que já calculámos e a inclinação dos menires.

## **7. Metodologia que recomendo para o TFM**

| Etapa                  | Método                                 | Resultado                    |
| ---------------------- | -------------------------------------- | ---------------------------- |
| Normalização           | Empty principal                        | Hierarquia uniforme          |
| Alinhamento horizontal | Pontos correspondentes                 | X, Y, rotação Z e escala     |
| Alinhamento vertical   | Ray Casting                            | Translação Z                 |
| Avaliação              | Erros residuais e RMSE                 | Quantificação do alinhamento |
| Correção de inclinação | Ajuste de superfícies                  | Apenas se justificado        |
| Integração final       | Tratamento das superfícies sobrepostas | Cenário contínuo             |

Esta abordagem tem a vantagem de apenas exigir a identificação manual das referências. Todos os cálculos são automatizados.

O script não foi testado no teu ficheiro Blender e assume que o alinhamento horizontal já está concluído, que os objetos estão disponíveis na cena e que uma unidade Blender corresponde a um metro. O Ray Casting deteta a superfície superior do modelo, pelo que a escolha de pontos sobre solo livre é importante.

**Começaria exclusivamente pela translação em Z.** Depois de analisarmos o RMSE e os erros residuais, poderemos decidir se é realmente necessário corrigir a inclinação ou se as diferenças resultam simplesmente da resolução e precisão do MDT.