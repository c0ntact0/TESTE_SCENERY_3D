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
![Pesquisa no Maptiler](images/pesquisa_maptiler.png)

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
1. Abrir o workspace Scripting, criar um novo script no Text Editor e usar o código de [01-normalizar_modelo_3d.py](scripts/01-normalizar_modelo_3d.py). O script utiliza as propriedades `matrix_world`, `matrix_basis` e `matrix_parent_inverse` da API do Blender para preservar as transformações das malhas durante a alteração da hierarquia.
1. Para executar o script com output:

    1. No `Script Editor`dar um nome ao script,`01-normalizar_modelo_3d.py`
    1. Na consola Python do Blender executar
        ```
        exec(bpy.data.texts["01-normalizar_modelo_3d.py"].as_string())
        ```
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

Este alinhamento é realizado criando objetos `Empty` de referência na ortofoto e no cromeleque. Depois um algoritmo em Python irá determinar transformações necessárias para que os pontos coincidam.

#### Princípio de funcionamento
![Os pontos T pertencem ao terreno e os pontos M ao modelo. O algoritmo determina a transformação que melhor os faz coincidir.](images/alinhamento_horizontal01.svg)

Os pontos T pertencem ao terreno e os pontos M ao modelo. O algoritmo determina a transformação que melhor os faz coincidir.

Utilizei seis pares de pontos, distribuídos pela periferia e pelo interior do cromeleque. Três pontos já permitem efetuar o cálculo, mas utilizar mais pontos permite avaliar melhor os erros de alinhamento.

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

O Outliner deverá apresentar uma estrutura semelhante à seguinte (figura para 5 pontos):

![Estrutura alinhamento horizontal.](images/alinhamento_horizontal02.png)


#### Calcular automaticamente o alinhamento

O seguinte script [02-align_cromeleque.py](scripts/02-align_cromeleque.py) utiliza NumPy, que já está incluído no Blender.

Calcula automaticamente:

- A rotação em torno do eixo Z.
- A escala uniforme.
- A translação nos eixos X e Y.
- O erro residual de cada ponto.
- O erro quadrático médio (RMSE).

A transformação é calculada pelo método dos mínimos quadrados.

Abrir o workspace `Scripting`, criar um novo script no Text Editor e colocar e usar o código de [02-align_cromeleque.py](scripts/02-align_cromeleque.py).

#### Executar o script

Para executar o script com output:

1. No `Script Editor`dar um nome ao script,`02-align_cromeleque.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["02-align_cromeleque.py"].as_string())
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

Vou começar pela segunda abordagem, sem alterar a escala ou a orientação horizontal que já determinámos.

#### Princípio do alinhamento vertical

![Princípio do alinhamento vertical](images/alinhamento_vertical01.svg)

Para cada ponto de controlo calculamos:

$$\Delta Z_i=Z\_{\text{MDT},i}-Z\_{\text{Modelo},i}$$

A partir destas diferenças determinamos a translação vertical a aplicar ao `Cromeleque_Origin`.

#### A solução mais simples: utilizar Ray Casting

Ao contrário do alinhamento horizontal, **não é preciso criar dois conjuntos de pontos de referência**.

Como o alinhamento em X e Y já está efetuado, basta criar pontos numa vista superior e calcular automaticamente a altitude das duas superfícies nessa localização.

O Blender disponibiliza o método `Object.ray_cast()`, que permite determinar o ponto de interseção de um raio com a geometria de um objeto.&#x20;

![Um raio vertical permite obter a altitude de cada superfície nas mesmas coordenadas X e Y.](images/alinhamento_vertical02.svg)

Um raio vertical permite obter a altitude de cada superfície nas mesmas coordenadas X e Y.

O script irá analisar separadamente as duas geometrias, pelo que uma superfície não impede a deteção da outra.

#### Criar os pontos de referência no Blender

1. Colocar o Blender em vista superior ortográfica, com o cromeleque visível
1. Criar entre 8 e 12 Empties, distribuídos pela superfície fotogramétrica, e coloca-los numa coleção denominada `GCP_Vertical`.
1. Utilizar os nomes `Z01`, `Z02`, `Z03`, etc.
![Exemplo conceptual de distribuição dos pontos de referência vertical.](images/alinhamento_vertical03.svg)

Os pontos devem estar sobre zonas de solo sem menires, vegetação ou outros obstáculos. Evitar também as extremidades irregulares do modelo fotogramétrico.

A coordenada Z dos Empties é irrelevante, pois o script apenas utiliza as suas coordenadas X e Y.

#### Script Python para alinhamento vertical

Este script utiliza os objetos e a hierarquia que já criámos anteriormente.

Não necessita de entrar em `Edit Mode`, selecionar faces ou modificar as malhas.

Ir para o workspace Scripting e usar o script [03-align_cromeleque_vertical.py](scripts/03-align_cromeleque_vertical.py).

Executa inicialmente com `MODE = "PREVIEW"`. Se os resultados forem satisfatórios mudar para `MODE = "TILT"`.

Para executar o script com output:

1. No `Script Editor`dar um nome ao script, `03-align_cromeleque_vertical.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["03-align_cromeleque_vertical.py"].as_string())
    ```
Depois de aplicar o `"TILT"`, devemos executar novamente o script com `"PREVIEW"` e verificar as diferenças nos resultados. Se não existirem diferenças significativas não devemos aplicar novamente o `"TILT"`.

### Recorte do MDT

O alinhamento vertical cria zonas sobrepostas entre o modelo do MDT e do cromeleque. Vamos automatizar o recorte do MDT através de um script Python no Blender, utilizando a geometria do cromeleque já alinhado como referência.

Será um procedimento não destrutivo: **o script cria uma cópia do MDT e efetua o recorte nessa cópia**, mantendo o terreno original intacto.

Não será necessário entrar em `Edit Mode`, selecionar faces manualmente ou voltar ao QGIS.

#### Estratégia de recorte

O objetivo é criar uma abertura com uma margem suficiente para a posterior geração de uma malha de transição entre as duas superfícies.

![Vista superior esquemática do processo de recorte.](images/recorte01.png)

O recorte é determinado através de uma estrutura de pesquisa espacial denominada Bounding Volume Hierarchy (BVH), construída a partir dos triângulos do modelo fotogramétrico projetados no plano XY.

Para cada face candidata do MDT, calcula-se a distância horizontal à projeção do modelo fotogramétrico.

O critério conservador de remoção é:


$$
d(C_f,P)\leq B+r_f
$$

Em que:
- \(C_f\) — centro horizontal da face do MDT;
- \(P\) — projeção horizontal do modelo fotogramétrico;
- \(d\) — distância mínima entre o centro da face e a projeção;
- \(B\) — largura pretendida do buffer;
- \(r_f\) — distância horizontal máxima entre o centro da face e os seus vértices.

A inclusão do raio da face permite evitar que partes de faces do MDT permaneçam dentro da margem pretendida. Trata-se de um critério conservador, pelo que a abertura poderá ser ligeiramente maior do que o buffer definido.


Vamos começar com `SAFE`. É preferível manter inicialmente uma pequena sobreposição nas extremidades do que criar um buraco entre as duas superfícies.

#### Script completo — Recorte automático do MDT

O script [04-recorte.py](scripts/04-recorte.py) utiliza a API Python do Blender, nomeadamente BVHTree para a pesquisa de proximidade, SubsurfModifier para a subdivisão linear e Geometry Nodes para a remoção reversível das faces.

#### Executar o script

Utilizar inicialmente a seguinte configuração:

```python
BUFFER = 1.0
SUBDIVISION_LEVEL = 2

APPLY_MODIFIER = False
HIDE_ORIGINAL = True
```

O script criará uma nova coleção e um novo objeto, ficando com a seguinte estrutura:

![Estrutura recorte](images/recorte02.png)

Existem apenas duas versões do MDT:

| Objeto | Finalidade
| --- | ---
| almendres_dtm	| MDT original, preservado como referência
| almendres_dtm_buffer | MDT subdividido e recortado, destinado à integração

Para executar o script com output:

1. No `Script Editor`dar um nome ao script, `04-recorte.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["04-recorte.py"].as_string())
    ```

#### Estrutura dos Geometry Nodes

O modificador Cromeleque Buffer Cut utiliza um atributo booleano associado às faces da malha, denominado cromeleque_buffer_mask.

![O atributo booleano identifica as faces a eliminar. O modificador pode ser desativado para recuperar a superfície subdividida completa.](images/recorte03.png)

O atributo booleano identifica as faces a eliminar. O modificador pode ser desativado para recuperar a superfície subdividida completa.

A utilização de Geometry Nodes permite manter o recorte reversível. Desativar o modificador recupera a malha subdividida completa, enquanto o objeto almendres_dtm conserva a geometria original, sem subdivisões.

### Malha de transição

Após o alinhamento horizontal e vertical do modelo fotogramétrico e o recorte do MDT com uma margem (buffer) de 1.0 m, é necessário preencher o espaço existente entre as duas superfícies.

A malha de transição tem como finalidade estabelecer uma ligação geométrica entre o terreno georreferenciado e o terreno incorporado no modelo fotogramétrico, compensando as diferenças de altitude existentes nas respetivas extremidades.

O procedimento será totalmente automatizado através de Python no Blender, sem necessidade de entrar em Edit Mode, selecionar faces manualmente ou modificar a geometria do monumento.

A metodologia pretende garantir:
- Preservação da geometria original do modelo fotogramétrico.
- Preservação do MDT e do respetivo recorte.
- Preservação do alinhamento horizontal e vertical anteriormente calculado.
- Identificação automática da área ocupada pelo modelo fotogramétrico.
- Geração de uma superfície de transição entre as duas geometrias.
- Continuidade das coordenadas UV e da textura relativamente ao MDT.
- Independência relativamente à organização interna das malhas fotogramétricas.
- Automatização e possibilidade de reprodução do procedimento noutros monumentos.

#### Metodologia

A metodologia baseia-se na combinação de duas técnicas:
- **Ray Casting vertical**, para determinar a área ocupada pelo modelo fotogramétrico e as altitudes da sua superfície.
- **Triangulação de Delaunay condicionada** (*Constrained Delaunay Triangulation — CDT*), para gerar uma superfície entre o contorno do MDT recortado e o contorno amostrado do modelo fotogramétrico.

![Exemplo da malha de transição](images/malha_ligacao01.png)

A utilização de Ray Casting permite determinar a área efetivamente ocupada pelo modelo fotogramétrico, independentemente do número de objetos, da densidade das malhas e da existência de irregularidades topológicas.

#### Identificação dos contornos

##### Contorno exterior da transição — MDT
O contorno exterior da malha de transição corresponde à fronteira interior da abertura criada no almendres_dtm_buffer.

O algoritmo analisa a geometria avaliada do objeto, incluindo o efeito do modificador de Geometry Nodes responsável pelo recorte.

São identificadas as arestas pertencentes a uma única face, permitindo determinar os contornos da malha.

O contorno correspondente à abertura é utilizado como limite exterior da transição, preservando as coordenadas tridimensionais dos seus vértices.

##### Contorno interior da transição — Fotogrametria
Para determinar a área ocupada pelo modelo fotogramétrico, é criada uma grelha virtual de amostragem no plano XY.

Em cada ponto da grelha é lançado um raio vertical descendente, que permite determinar:
- Se existe geometria fotogramétrica nessa posição.
- A altitude da superfície intersectada.

![Representação esquemática da amostragem horizontal do modelo fotogramétrico.](images/malha_ligacao02.png)

A partir dos resultados, o algoritmo identifica a principal região ocupada pelo modelo, reconstrói o seu contorno e define uma fronteira ligeiramente interior à superfície fotogramétrica.

A resolução espacial adotada para a grelha é de 0.25 m.

Considerando a extensão do modelo dos Almendres, de aproximadamente 72 × 48 m, serão necessários cerca de 56,000 pontos de amostragem, acrescidos da margem periférica da grelha.

#### Sobreposição controlada das superfícies

Para reduzir a possibilidade de pequenas aberturas entre a malha de transição e o modelo fotogramétrico, é utilizada uma sobreposição controlada.

O contorno interior da transição é colocado ligeiramente dentro da área ocupada pelo modelo fotogramétrico e rebaixado verticalmente em 0.02 m relativamente à superfície amostrada.

![Corte transversal esquemático. Diferenças verticais exageradas para facilitar a representação.](images/malha_ligacao03.png)

Este procedimento permite:
- Compensar pequenas irregularidades no contorno fotogramétrico.
- Reduzir a possibilidade de aberturas entre as superfícies.
- Reduzir o risco de Z-fighting.
- Evitar alterações à geometria original do monumento.
O bordo exterior da transição utiliza as coordenadas tridimensionais dos vértices do MDT recortado. O bordo interior utiliza as altitudes obtidas através do Ray Casting, com o pequeno rebaixamento definido.

A sobreposição não garante, por si só, a ausência de interseções entre as superfícies, pelo que será necessária uma validação visual posterior.

#### Script completo

O script [05-create_terrain_transition.py](scripts/05-create_terrain_transition.py) utiliza exclusivamente a API Python do Blender, NumPy e as funcionalidades de mathutils. Não necessita da instalação de bibliotecas adicionais.

O procedimento é autónomo e não requer alterações aos scripts utilizados para o alinhamento ou para o recorte do MDT.

A configuração encontra-se no início do script:
```python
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
```

| Parâmetro	| Valor |	Finalidade
| --- | --- | ---
| GRID_STEP	| 0.25 m | Resolução da amostragem horizontal
| INNER_INSET_CELLS	| 1	| Recuo adicional do contorno para o interior do modelo
| INNER_DROP | 0.02 m | Rebaixamento vertical do contorno interior
| MAX_GRID_NODES | 500,000	| Limite de pontos de amostragem
| SEAM_TOL | 0.0001 m	| Tolerância de posicionamento dos vértices gerados
| CDT_EPS | 0.000001	| Tolerância numérica da triangulação
| UV_TOL | 0.0001	| Erro máximo admitido no cálculo das coordenadas UV

Para executar o script com output:

1. No `Script Editor`dar um nome ao script, `05-create_terrain_transition.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["05-create_terrain_transition.py"].as_string())
    ```
##### Sequência de funcionamento
1. Extração da fronteira do MDT
   
   Identificação das arestas que delimitam a abertura criada pelo recorte com buffer.
1. Amostragem do modelo fotogramétrico
   
   Ray Casting vertical sobre uma grelha regular de 0.25 m.
1. Identificação da superfície principal
   
   Análise das regiões ocupadas através de componentes conexas.
1. Construção do contorno interior
   
   Aplicação do recuo horizontal e do rebaixamento vertical.
1. Triangulação condicionada
   
   Preenchimento da região compreendida entre os dois contornos.
1. Validação geométrica
   
   Verificação das áreas, arestas de fronteira, topologia e coordenadas.
1. Cálculo das coordenadas UV
   
   Recuperação do mapeamento geográfico da ortofotografia.
1. Criação do objeto final
   
   Geração de almendres_transition na coleção Terrain_Integration.


#### Validação visual

A validação visual deverá ser efetuada em três perspetivas distintas.

![](images/malha_ligacao04.png)

Se o resultado não for satisfatório, basta eliminar o objeto almendres_transition, ajustar os parâmetros de configuração e executar novamente o script.

### Texturas

Para uniformizar a textura, fazemos uma **fusão gradual das texturas (*texture blending*) na periferia do modelo fotogramétrico**, em vez de alterar a textura de todo o cromeleque.

Neste momento, temos três componentes:

| Objeto                 | Textura                            |
| ---------------------- | ---------------------------------- |
| `almendres_dtm_buffer` | Ortofotografia do QGIS             |
| `almendres_transition` | Ortofotografia do QGIS             |
| `Cromeleque_Origin`    | Texturas fotogramétricas originais |

Os dois primeiros já utilizam o mesmo referencial UV e o mesmo material (`rastMat`). Portanto, o principal problema está na ligação visual entre a malha de transição e o modelo fotogramétrico.

Existem diferenças de resolução, cor, luminosidade, vegetação e sombras entre as duas fontes de imagem.

#### Metodologia

Utilizar uma faixa periférica, no interior do modelo fotogramétrico, onde a textura original é progressivamente substituída pela ortofotografia.

![](images/texturas01.png)

Desta forma, preservamos a elevada definição dos menires e do solo na área arqueológica, reduzindo a descontinuidade visual nas extremidades.

Não é necessário modificar novamente a geometria.

#### Definir a largura da faixa de transição

Começar com uma faixa de 2 m, medida horizontalmente a partir do contorno exterior da fotogrametria.

A contribuição de cada textura será determinada pela distância ao contorno:

$$C=(1-\alpha) \space C\_{\text{ortofoto}}+ \alpha \space C\_{\text{fotogrametria}}$$

Em que $\alpha$ varia progressivamente entre 0 e 1.

##### Simulação da mistura de texturas

Largura da faixa de transição

**2.0 m**

Percentagem de contribuição da textura fotogramétrica em função da distância ao contorno.

<iframe
    src="./texture_blending.html"
    width="100%"
    height="850"
    style="border: none;">
</iframe>

Utilizaria uma função `Smoothstep`, em vez de uma interpolação linear, para tornar a transição visual mais suave.

## **3. Implementação no Blender**

Podemos automatizar a criação dos materiais através de Python, aproveitando a metodologia de amostragem do contorno que já utilizámos para criar a malha de transição.

O script deverá realizar as seguintes operações:

| Etapa | Operação                                                 |
| ----- | -------------------------------------------------------- |
| 1     | Identificar o contorno exterior da fotogrametria         |
| 2     | Calcular a distância horizontal dos vértices ao contorno |
| 3     | Criar um atributo denominado `blend_weight`              |
| 4     | Criar um segundo UV Map denominado `rastUVmap`           |
| 5     | Preservar os UV Maps fotogramétricos originais           |
| 6     | Criar cópias dos materiais originais                     |
| 7     | Acrescentar os nós de mistura das texturas               |
| 8     | Permitir ajustar a largura da transição                  |
| 9     | Consolidar as novas texturas através de baking           |

A utilização de um atributo por vértice permite definir automaticamente o peso da mistura, sem entrar em `Edit Mode` nem pintar manualmente máscaras.

## **4. Estrutura dos materiais**

Cada material fotogramétrico passará a ter uma configuração equivalente à seguinte:

Estrutura conceptual dos Shader Nodes. O atributo blend_weight controla a contribuição das duas imagens.

Esta configuração permite ajustar e validar a uniformização visual diretamente no Blender, sem alterar os ficheiros das texturas originais.

## **5. Harmonização da cor e luminosidade**

A mistura gradual deverá eliminar a transição abrupta, mas poderão continuar a existir diferenças cromáticas entre as duas fontes.

Podemos acrescentar uma correção de cor à textura fotogramétrica, utilizando os seguintes parâmetros:

| Parâmetro  | Finalidade         | Valor inicial neutro |
| ---------- | ------------------ | -------------------- |
| Hue        | Tonalidade         | 0.5                  |
| Saturation | Saturação          | 1.0                  |
| Value      | Luminosidade       | 1.0                  |
| Gamma      | Distribuição tonal | 1.0                  |

Não aplicaria inicialmente nenhuma correção global de cor. Primeiro avaliaria o resultado da mistura e só depois verificaria se é necessário ajustar estes valores.

Uma abordagem mais rigorosa seria calcular automaticamente a correção cromática através de amostras correspondentes de solo nas duas imagens, excluindo os menires, a vegetação e as sombras.

## **6. Compatibilidade com o Stellarium**

Existe aqui um aspeto fundamental: o formato OBJ/MTL não consegue representar toda esta configuração de Shader Nodes.

Por isso, depois de obtermos um resultado visual satisfatório, será necessário efetuar **Texture Baking**.

O Blender permite consolidar a informação de cor de um material numa imagem convencional através do motor Cycles.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://docs.blender.org\&sz=32)

Blender 5.3 Manual+1



**Ortofotografia**

UV georreferenciado

**Fotogrametria**

UV original

**Mix Color + máscara**

Material no Blender

**Texture Baking**

Cycles — apenas informação de cor

**Textura PNG**

Mapeamento UV fotogramétrico

**OBJ + MTL**

Stellarium Scenery3D

Para o baking, utilizaria:

| Parâmetro          | Valor                                   |
| ------------------ | --------------------------------------- |
| Render Engine      | Cycles                                  |
| Bake Type          | Diffuse                                 |
| Color              | Ativo                                   |
| Direct             | Desativado                              |
| Indirect           | Desativado                              |
| Selected to Active | Desativado                              |
| Margin             | 16 px                                   |
| Formato de saída   | PNG                                     |
| Resolução          | Igual à textura fotogramétrica original |

Outra opção é fazer o baking através de `Emission`, ligando temporariamente a saída da mistura a um shader de emissão.

É importante não incorporar iluminação adicional calculada pelo Blender, pois o Stellarium irá calcular a iluminação solar em função da data e da hora da simulação.

Também será necessário verificar se os UV originais dos diferentes objetos se sobrepõem antes de criar as imagens finais.

## **7. Scripts que proponho desenvolver**

Para manter o procedimento modular e reproduzível no TFM, dividiria esta operação em dois scripts independentes.

| Script                      | Finalidade                                                          |
| --------------------------- | ------------------------------------------------------------------- |
| `blend_terrain_textures.py` | Criar a máscara, os UV georreferenciados e os materiais de mistura  |
| `bake_terrain_textures.py`  | Consolidar os materiais em imagens PNG compatíveis com o Stellarium |

O primeiro script permitirá experimentar os seguintes parâmetros:

```
# ConfigurationTERRAIN_NAME = "almendres_dtm_buffer"TRANSITION_NAME = "almendres_transition"ROOT_NAME = "Cromeleque_Origin"TERRAIN_MATERIAL = "rastMat"TERRAIN_UV = "rastUVmap"BLEND_WIDTH = 2.0BLEND_FUNCTION = "SMOOTHSTEP"PRESERVE_ORIGINAL_MATERIALS = True
```

O segundo será executado apenas depois de validarmos visualmente o resultado.

## **8. Metodologia global de integração**

| Operação                   | Técnica                          |
| -------------------------- | -------------------------------- |
| Alinhamento horizontal     | Pontos de controlo               |
| Alinhamento vertical       | Ray Casting                      |
| Correção da inclinação     | Ajuste de plano e rotação rígida |
| Recorte do MDT             | BVH e buffer                     |
| Malha de transição         | Ray Casting e CDT                |
| Uniformização das texturas | Distance-based texture blending  |
| Consolidação dos materiais | Texture Baking                   |
| Exportação                 | OBJ, MTL e PNG                   |

**Recomendo começar pelo script&#x20;**`blend_terrain_textures.py`, mantendo todos os materiais e texturas originais intactos e utilizando uma faixa inicial de 2 m.

Ainda será necessário verificar a organização dos materiais fotogramétricos e dos respetivos UV Maps. A largura de 2 m é uma escolha experimental, não um valor definitivo. A mistura também deverá evitar os menires próximos da periferia, para não lhes aplicar inadvertidamente a textura da ortofotografia.

Não desenvolveria já a componente de baking sem primeiro obtermos um resultado visual satisfatório no Blender.

1. No `Script Editor`dar um nome ao script, `blend_terrain_textures.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["blend_terrain_textures.py"].as_string())
    ```