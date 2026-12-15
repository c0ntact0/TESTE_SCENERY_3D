# introdução

O Stellarium Scenery 3D está documentado no [Satllarium User Guide (SUG)](https://stellarium.org/files/guide.pdf) no **Chapter 15. Scenery3d - 3D Landscapes**.

Vou usar o caso do Cromeleque dos Almendres para exemplificar. Vou usar o DTM que já tinha importado dos testes [arcAstroVR](https://github.com/c0ntact0/TESTE_ARC_ASTRO_VR) bem como a ortofoto da DGT.  
Neste documento vou usar o termo **DTM** (Digital Terrain Model) mas também posso usar o termo em português **MDT** (Modelo Digital do Terreno).

O modelo do cromeleque é por vezes referido como **fotogrametria**.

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
![](images/pesquisa_maptiler.png)
*Aspeto da pesquisa no Maptiler usando o BlenderGIS*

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
![](images/alinhamento_horizontal01.svg)
*Os pontos T pertencem ao terreno e os pontos M ao modelo. O algoritmo determina a transformação que melhor os faz coincidir.*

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

![](images/alinhamento_vertical01.svg)*Princípio do alinhamento vertical*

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
![](images/alinhamento_vertical03.svg)
*Exemplo conceptual de distribuição dos pontos de referência vertical.*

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

![](images/recorte01.png)
*Vista superior esquemática do processo de recorte.*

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

<img src="images/recorte03.png" width="75%">

*O atributo booleano identifica as faces a eliminar. O modificador pode ser desativado para recuperar a superfície subdividida completa.*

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

![](images/malha_ligacao01.png)
*Exemplo da malha de transição*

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

![](images/malha_ligacao02.png)
*Representação esquemática da amostragem horizontal do modelo fotogramétrico.*

A partir dos resultados, o algoritmo identifica a principal região ocupada pelo modelo, reconstrói o seu contorno e define uma fronteira ligeiramente interior à superfície fotogramétrica.

A resolução espacial adotada para a grelha é de 0.25 m.

Considerando a extensão do modelo dos Almendres, de aproximadamente 72 × 48 m, serão necessários cerca de 56,000 pontos de amostragem, acrescidos da margem periférica da grelha.

#### Sobreposição controlada das superfícies

Para reduzir a possibilidade de pequenas aberturas entre a malha de transição e o modelo fotogramétrico, é utilizada uma sobreposição controlada.

O contorno interior da transição é colocado ligeiramente dentro da área ocupada pelo modelo fotogramétrico e rebaixado verticalmente em 0.02 m relativamente à superfície amostrada.

![](images/malha_ligacao03.png)
*Corte transversal esquemático. Diferenças verticais exageradas para facilitar a representação.*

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

**[Abrir Simulator interativo](https://c0ntact0.github.io/TESTE_SCENERY_3D/simulators/texture_blending.html)**

Utilizaria uma função `Smoothstep`, em vez de uma interpolação linear, para tornar a transição visual mais suave.

#### Implementação no Blender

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

#### Estrutura dos materiais

Cada material fotogramétrico passará a ter uma configuração equivalente à seguinte:

<img src="images/texturas02.svg" width="50%">

*Estrutura conceptual dos Shader Nodes. O atributo blend_weight controla a contribuição das duas imagens.*



Esta configuração permite ajustar e validar a uniformização visual diretamente no Blender, sem alterar os ficheiros das texturas originais.

#### Harmonização da cor e luminosidade

A mistura gradual deverá eliminar a transição abrupta, mas poderão continuar a existir diferenças cromáticas entre as duas fontes.

Podemos acrescentar uma correção de cor à textura fotogramétrica, utilizando os seguintes parâmetros:

| Parâmetro  | Finalidade         | Valor inicial neutro |
| ---------- | ------------------ | -------------------- |
| Hue        | Tonalidade         | 0.5                  |
| Saturation | Saturação          | 1.0                  |
| Value      | Luminosidade       | 1.0                  |
| Gamma      | Distribuição tonal | 1.0                  |

Não aplicar inicialmente nenhuma correção global de cor. Primeiro avaliar o resultado da mistura e só depois verificar se é necessário ajustar estes valores.

Uma abordagem mais rigorosa seria calcular automaticamente a correção cromática através de amostras correspondentes de solo nas duas imagens, excluindo os menires, a vegetação e as sombras.

#### Compatibilidade com o Stellarium

Existe aqui um aspeto fundamental: o formato OBJ/MTL não consegue representar toda esta configuração de Shader Nodes.

Por isso, depois de se obter um resultado visual satisfatório, será necessário efetuar **Texture Baking**.

O Blender permite consolidar a informação de cor de um material numa imagem convencional através do motor Cycles.

<img src="images/texturas03.png">

Para o baking, utilizar:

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

#### Script para blending

O script [06-blend_terrain_textures](scripts/06-blend_terrain_textures.py) é autónomo, não necessita de bibliotecas externas ao Blender e não modifica a geometria, o alinhamento ou os ficheiros das texturas originais.

##### Funcionamento do script


O script realiza automaticamente as seguintes operações:

- Identifica o contorno exterior da fotogrametria através de Ray Casting.
- Calcula a distância horizontal de cada vértice ao contorno.
- Cria um atributo com o peso da mistura das texturas.
- Gera um novo UV Map georreferenciado para a ortofotografia.
- Preserva os UV Maps fotogramétricos originais.
- Cria cópias dos materiais originais com os Shader Nodes necessários à mistura.
- Procura proteger os menires da aplicação indesejada da ortofotografia.

<img src="images/texturas04.png">

##### Parâmetros de configuração

No início do ficheiro encontram-se os seguintes parâmetros:

```python
MODE = 'BLEND'  # BLEND or RESTORE

ROOT_NAME = 'Cromeleque_Origin'
TERRAIN_NAME = 'almendres_dtm_buffer'
GROUND_NAME = 'almendres_dtm'

TERRAIN_MATERIAL = 'rastMat'
TERRAIN_UV = 'rastUVmap'

ORTHO_IMAGE_NAME = ''

BLEND_WIDTH = 2.0
GRID_STEP = 0.25

PROTECT_RAISED_OBJECTS = True
PROTECT_START = 0.35
PROTECT_FULL = 0.90

MAX_GRID_NODES = 500_000
UV_TOL = 0.0001
```

Os parâmetros mais relevantes para os ensaios são:

| Parâmetro                | Valor inicial | Finalidade                                                                 |
| ------------------------ | ------------- | -------------------------------------------------------------------------- |
| `BLEND_WIDTH`            | 2.0 m         | Largura da faixa de mistura                                                |
| `GRID_STEP`              | 0.25 m        | Resolução da amostragem do contorno                                        |
| `PROTECT_RAISED_OBJECTS` | True          | Ativar a proteção de elementos elevados                                    |
| `PROTECT_START`          | 0.35 m        | Altura a partir da qual começa a proteção                                  |
| `PROTECT_FULL`           | 0.90 m        | Altura a partir da qual se preserva integralmente a textura fotogramétrica |

O parâmetro `ORTHO_IMAGE_NAME` pode permanecer vazio. Nesse caso, o script tenta identificar automaticamente a imagem utilizada pelo material `rastMat`.

###### Proteção dos menires

Introduzi uma proteção adicional relativamente à metodologia proposta anteriormente.

Como existem menires próximos do contorno exterior da fotogrametria, a utilização exclusiva da distância horizontal poderia fazer com que estes recebessem parcialmente a textura da ortofotografia.

O script utiliza o MDT original como referência para calcular a altura dos vértices relativamente ao terreno.

<img src="images/texturas05.png">

*Representação esquemática da proteção em função da altura relativamente ao MDT.*

Esta proteção é uma aproximação baseada na altura, não uma classificação semântica dos menires. **Poderá também proteger vegetação ou partes mais elevadas do terreno fotogramétrico**.

##### Shader Nodes gerados

O script acrescenta automaticamente os seguintes nós aos materiais fotogramétricos, preservando as restantes ligações.

<img src="images/texturas06.svg" width="50%">

Os materiais gerados terão o sufixo:

```
_TerrainBlend
```

Também serão criados dois novos atributos nas malhas:

| Atributo                 | Tipo              |
| ------------------------ | ----------------- |
| `almendres_blend_weight` | Float por vértice |
| `almendres_ortho_uv`     | UV Map            |

Os UV Maps originais permanecem ativos para a textura fotogramétrica.

##### Execução no Blender

1. No `Script Editor`dar um nome ao script, `blend_terrain_textures.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["blend_terrain_textures.py"].as_string())
    ```

Não é necessário selecionar objetos nem entrar em `Edit Mode`.

##### Reverter completamente a operação

Se pretendermos recuperar os materiais e UV Maps originais, basta alterar:

```
MODE = 'RESTORE'
```

E executar novamente o script.

Para voltar a efetuar a mistura:

```
MODE = 'BLEND'
```

Este mecanismo permite experimentar diferentes configurações sem acumular sucessivas misturas nos materiais.


#### Script para baking

##### Princípio de funcionamento

<img src="images/texturas07.png">

Utilizaremos o modo de baking `EMIT` do Cycles, ligando temporariamente a saída da mistura de texturas a um shader de emissão.

Esta abordagem permite consolidar a informação de cor sem incorporar iluminação, sombras ou reflexos adicionais calculados pelo Blender.

As sombras que já existem nas fotografias originais, naturalmente, permanecerão nas texturas.

O script [07-bake_terrain_textures.py](scripts/07-bake_terrain_textures.py) foi desenvolvido tendo em conta o código efetivo do `blend_terrain_textures.py` que utilizámos anteriormente, incluindo os nomes dos atributos, mapas UV e materiais gerados.

O procedimento é não destrutivo: cria uma nova coleção com cópias das malhas fotogramétricas e materiais simplificados, destinados exclusivamente à exportação.

##### Operações realizadas

| Etapa | Operação                                         |
| ----- | ------------------------------------------------ |
| 1     | Identificar as malhas fotogramétricas            |
| 2     | Validar os materiais de mistura                  |
| 3     | Identificar os UV Maps fotogramétricos originais |
| 4     | Determinar a resolução das texturas              |
| 5     | Criar cópias independentes das malhas            |
| 6     | Criar materiais temporários de emissão           |
| 7     | Executar o baking através do Cycles              |
| 8     | Guardar as imagens PNG                           |
| 9     | Criar materiais simplificados                    |
| 10    | Remover os UV Maps auxiliares das cópias         |
| 11    | Gerar um manifesto JSON dos resultados           |

O MDT e a malha de transição não necessitam de baking, uma vez que já utilizam diretamente a ortofotografia.

##### Parâmetros de configuração

No início do script encontra-se:

```python
ROOT_NAME = 'Cromeleque_Origin'

OUTPUT_COLLECTION = 'Cromeleque_Baked'
OUTPUT_DIR = '//baked_textures'

RESOLUTION = 0
MARGIN = 16

DEVICE = 'CPU'
HIDE_SOURCE = False

PHOTO_UV = ''

ORTHO_UV = 'almendres_ortho_uv'
MASK = 'almendres_blend_weight'
BLEND_TAG = 'almendres_texture_blend_generated'
```

| Parâmetro     | Valor inicial      | Finalidade                                                   |
| ------------- | ------------------ | ------------------------------------------------------------ |
| `RESOLUTION`  | 0                  | Utilizar as dimensões das texturas fotogramétricas originais |
| `MARGIN`      | 16                 | Margem em pixels em torno das ilhas UV                       |
| `DEVICE`      | CPU                | Dispositivo de processamento do Cycles                       |
| `HIDE_SOURCE` | False              | Manter inicialmente o modelo original visível                |
| `PHOTO_UV`    | Vazio              | Identificar automaticamente o UV Map fotogramétrico          |
| `OUTPUT_DIR`  | `//baked_textures` | Pasta de destino das imagens                                 |

##### Resolução das texturas

O parâmetro `RESOLUTION` permite controlar a resolução das imagens geradas.

| Valor | Resolução                              |
| ----- | -------------------------------------- |
| 0     | Igual à imagem fotogramétrica original |
| 1024  | 1024 × 1024                            |
| 2048  | 2048 × 2048                            |
| 4096  | 4096 × 4096                            |
| 8192  | 8192 × 8192                            |

Para o primeiro ensaio, utilizarar `RESOLUTION = 1024` Assim, podemos validar o funcionamento do script antes de gerar todas as texturas na resolução definitiva.

##### Estrutura dos materiais

###### Antes do baking

<img src="images/texturas08.svg" width="50%">

###### Depois do baking

<img src="images/texturas09.svg" width="50%">

Esta segunda configuração é adequada à exportação do material através de OBJ/MTL, utilizando a propriedade `map_Kd` para referenciar a textura.

##### Execução do script

```python
RESOLUTION = 1024
MARGIN = 16

DEVICE = 'CPU'
HIDE_SOURCE = False
```

O script identifica automaticamente os objetos. Não é necessário selecionar nenhum objeto nem entrar em `Edit Mode`.

Podemos posteriormente experimentar:

```python
DEVICE = 'GPU'
```

Desde que se tenha configurado previamente um dispositivo compatível nas preferências do Cycles.

Para executar o script com output:

1. No `Script Editor`dar um nome ao script, `07-bake_terrain_textures.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["07-bake_terrain_textures.py"].as_string())
    ```

##### Estrutura resultante no Blender**

<img src="images/texturas10.png">

A coleção `Cromeleque_Baked` contém as cópias destinadas à exportação.

As posições globais, a escala e a orientação das malhas são preservadas. O script verifica as matrizes de transformação antes de prosseguir com o baking.

Para comparar visualmente os resultados, ocultar a coleção `Cromeleque` e torna visível a coleção `Cromeleque_Baked`.

##### Ficheiros gerados

Na pasta onde está o ficheiro `.blend`, será criada a seguinte estrutura:

```
Almendres/
├── Almendres.blend
└── baked_textures/
    ├── 01_Object_10_mat00.png
    ├── 02_Object_11_mat00.png
    ├── 03_Object_12_mat00.png
    ├── ...
    └── bake_manifest.json
```

O ficheiro `bake_manifest.json` regista a correspondência entre os objetos, os materiais, os mapas UV e as imagens produzidas, incluindo as respetivas resoluções.

Os caminhos das imagens são definidos relativamente ao ficheiro Blender, facilitando a transferência do projeto para outros computadores.

##### Validação visual

Depois da execução, alternar a visibilidade das duas coleções para comparar:

| Característica          | Modelo original | Modelo baked       |
| ----------------------- | --------------- | ------------------ |
| Geometria               | Original        | Cópia              |
| Posição                 | Alinhada        | Preservada         |
| Mistura das texturas    | Shader Nodes    | Incorporada no PNG |
| UV Maps                 | Dois ou mais    | Um                 |
| Materiais originais     | Preservados     | Simplificados      |
| Compatibilidade OBJ/MTL | Limitada        | Adequada           |

Deve-se verificar principalmente:

- Preservação da textura dos menires.
- Continuidade cromática nas extremidades.
- Ausência de manchas pretas ou texturas incorretas.
- Ausência de diferenças significativas entre a mistura original e o resultado do baking.


##### Gerar as texturas definitivas

Depois de validar o ensaio de baixa resolução, podemos utilizar:
```python
RESOLUTION = 0

OUTPUT_COLLECTION = 'Cromeleque_Baked_Final'
OUTPUT_DIR = '//baked_textures_final'
```


Desta forma, são utilizadas as dimensões das texturas fotogramétricas originais, mantendo também o resultado do primeiro ensaio.

O script não sobrescreve coleções ou pastas de saída existentes, para evitar a perda acidental de resultados.

### Exportação do cenário para Stellarium Scenery3D

Nesta etapa vamos reunir o MDT recortado, a malha de transição e o modelo fotogramétrico com as texturas consolidadas num cenário compatível com o Stellarium.

O procedimento será automatizado, não destrutivo e não exigirá a junção dos objetos no Blender.

#### Objetos a exportar

| Objeto ou coleção      | Exportar                              |
| ---------------------- | ------------------------------------- |
| `almendres_dtm`        | Apenas para a superfície de navegação |
| `almendres_dtm_buffer` | Sim                                   |
| `almendres_transition` | Sim                                   |
| `Cromeleque_Baked`     | Sim                                   |
| `Cromeleque`           | Não                                   |
| `GCP_Terrain`          | Não                                   |
| `GCP_Model`            | Não                                   |
| `GCP_Vertical`         | Não                                   |

O cenário será constituído por dois ficheiros OBJ independentes.

<table style="margin-left: auto; margin-right: auto;">
<tbody>
<tr>
<td style="text-align: center; vertical-align: bottom;"><img src="images/exportar01.svg" width="100%"> </td>
<td style="text-align: center; vertical-align: bottom;"><img src="images/exportar02.svg" width="100%"> </td>
</tr>
<tr>
<td style="text-align: center; vertical-align: bottom;"> <b>almendres.obj</b> </td>
<td style="text-align: center; vertical-align: bottom;"> <b>almendres_ground.obj</b></td>
</tr>
<tr>
<td style="text-align: center; vertical-align: bottom;"> Cenário completo, com materiais e texturas</td>
<td style="text-align: center; vertical-align: bottom;"> Superfície auxiliar para calcular a altura do observador</td>
</tr>
</tbody>
</table>

A separação é importante porque, se não existir uma superfície de navegação independente, o Scenery3D utiliza a superfície mais elevada do cenário para determinar a posição vertical do observador. Isso poderá fazer com que o observador suba para cima dos menires ao atravessá-los.

Nesta primeira implementação, utilizaremos o MDT original, sem recorte, como superfície de navegação. Posteriormente, poderemos melhorar essa superfície caso existam diferenças significativas relativamente ao solo fotogramétrico.

#### Referencial geográfico

Este é o ponto mais importante da exportação, porque o objetivo não é apenas visualizar o cromeleque, mas também estudar os seus alinhamentos astronómicos.

O terreno que preparámos utiliza o sistema ETRS89 / Portugal TM06 (EPSG:3763).

Vamos preservar a seguinte correspondência:

<img src="images/exportar03.svg" width="50%">

| Parâmetro    | Configuração       |
| ------------ | ------------------ |
| Eixo X       | Este               |
| Eixo Y       | Norte cartográfico |
| Eixo Z       | Altitude           |
| Unidade      | Metro              |
| Forward Axis | `-Y`               |
| Up Axis      | `Z`                |
| OBJ Order    | `XYZ`              |
| CRS          | EPSG:3763          |

Não será necessário rodar manualmente nenhum dos objetos.

#### Correção da convergência meridiana

O norte cartográfico do sistema EPSG:3763 não coincide exatamente com o norte geográfico.

Para uma aplicação de arqueoastronomia, esta diferença deve ser considerada.

O meridiano central da projeção Portugal TM06 é:

$$\lambda_0=-8.133108333333^\circ$$

O Stellarium permite aplicar a correção automaticamente através dos parâmetros:

```ini
convergence_angle=from_grid
grid_meridian=-8.133108333333
```

Esta configuração permite manter o modelo no seu referencial cartográfico original e aplicar a correção de orientação no próprio Scenery3D. A opção `from_grid` utiliza uma aproximação esférica, conforme [documentado pelo Stellarium](https://stellarium.org/files/guide.pdf) (página 218).

Não utilizaremos `convergence_angle=from_utm`, uma vez que Portugal TM06 não é uma projeção UTM.

#### Script para exportação export_stellarium_scenery.py`

Descarregar export_stellarium_scenery.py⁠

O script [08-export_stellarium_scenery.py](scripts/08-export_stellarium_scenery.py) foi desenvolvido tendo em consideração os ficheiros efetivamente utilizados nas etapas anteriores, nomeadamente `05-create_terrain_transition.py`, `06-blend_terrain_textures.py` e `07-bake_terrain_textures_fixed.py`.

A exportação é efetuada diretamente para o formato Wavefront OBJ, permitindo controlar explicitamente as coordenadas, os índices dos vértices, as normais, os materiais e as referências às texturas.

##### Operações realizadas

| Etapa | Operação                                                       |
| ----- | -------------------------------------------------------------- |
| 1     | Leitura da georreferenciação do BlenderGIS                     |
| 2     | Validação do sistema de coordenadas                            |
| 3     | Identificação dos objetos a exportar                           |
| 4     | Avaliação do modificador Geometry Nodes do MDT                 |
| 5     | Transformação dos vértices para coordenadas globais do Blender |
| 6     | Triangulação das faces para exportação                         |
| 7     | Exportação das coordenadas UV e normais                        |
| 8     | Exportação dos materiais MTL                                   |
| 9     | Cópia e eventual conversão das texturas                        |
| 10    | Exportação da superfície de navegação                          |
| 11    | Geração do `scenery3d.ini`                                     |
| 12    | Geração do `export_manifest.json`                              |

Não é necessário selecionar objetos, aplicar modificadores ou entrar em `Edit Mode`.

#### Parâmetros de configuração

##### Objetos e localização dos ficheiros

```python
TERRAIN_NAME = 'almendres_dtm_buffer'
TRANSITION_NAME = 'almendres_transition'
GROUND_NAME = 'almendres_dtm'

BAKED_COLLECTION = 'Cromeleque_Baked'
EXPECTED_BAKED_OBJECTS = 17

OUTPUT_DIR = '//stellarium/Almendres'

SCENE_NAME = 'Cromeleque dos Almendres'
AUTHOR = 'Rui Loureiro'

TERRAIN_UV = 'rastUVmap'
```

Se foi utilizada a coleção `Cromeleque_Baked_Final` para o baking definitivo, basta alterar:

```python
BAKED_COLLECTION = 'Cromeleque_Baked_Final'
```

##### Georreferenciação

```python
CRS_OVERRIDE = None

ORIGIN_E = None
ORIGIN_N = None
ORIGIN_H = 0.0

LATITUDE = None
LONGITUDE = None

GRID_MERIDIAN = -8.13310833333333
CONVERGENCE_DEG = None
```

O script procura automaticamente a informação geográfica armazenada pelo BlenderGIS nas propriedades da cena.

| Propriedade BlenderGIS | Parâmetro Stellarium                |
| ---------------------- | ----------------------------------- |
| `SRID`                 | `grid_name` (após validação do CRS) |
| `crs x`                | `orig_E`                            |
| `crs y`                | `orig_N`                            |
| `latitude`             | `latitude`                          |
| `longitude`            | `longitude`                         |
| `scale`                | Validação da escala                 |

Os nomes destas propriedades foram confirmados no [código-fonte do BlenderGIS](https://raw.githubusercontent.com/domlysz/BlenderGIS/master/geoscene.py).

Não foram introduzidos valores estimados para a latitude, longitude ou origem cartográfica do cromeleque. Esses valores serão obtidos diretamente no projeto Blender.

A informação disponível pode ser consultada através da Python Console:

```python
for key in (
    "SRID",
    "crs x",
    "crs y",
    "latitude",
    "longitude",
    "scale"
):
    print(key, bpy.context.scene.get(key))
```

Exemplo de output:
```shell
SRID EPSG:3763
crs x 6272.0
crs y -123315.0
latitude 38.557466828288696
longitude -8.06115154079611
scale None
```
Caso alguma propriedade não esteja disponível, o script interrompe a execução e indica o parâmetro que necessita de ser preenchido manualmente.

##### Altitude

```python
ORIGIN_H = 0.0
```

Este valor parte do princípio de que os vértices do MDT já contêm as altitudes reais.

Por exemplo, um vértice com a seguinte posição no Blender:

```
X = -2.4580
Y =  4.1106
Z = 421.9301
```

Manterá a altitude de 421.9301 m relativamente ao referencial vertical dos dados originais.

A relação entre as coordenadas locais e geográficas será:

$$ E=orig_E+X $$
$$ N=orig_N+Y $$
$$ H=orig_H+Z $$

Não será efetuada uma segunda translação vertical durante a exportação.

##### Posição inicial do observador

```python
START_XY = None
START_EYE = 1.65

START_AZ_ALT_FOV = (0, 0, 90)
```

| Parâmetro          | Valor inicial                           |
| ------------------ | --------------------------------------- |
| Posição horizontal | Centro da bounding box da fotogrametria |
| Altura dos olhos   | 1.65 m                                  |
| Azimute            | 0° — Norte                              |
| Altura angular     | 0°                                      |
| Campo de visão     | 90°                                     |

Também pode ser definida uma posição específica através das coordenadas globais do Blender:

```python
START_XY = (10.0, -5.0)
```

O script converte automaticamente essa posição para as coordenadas cartográficas EPSG:3763.

##### Parâmetros de visualização

```python
CAM_NEAR = 0.1
CAM_FAR = 1000.0

SHADOW_DISTANCE = 100.0
```

São valores iniciais adequados à dimensão do terreno de detalhe que estamos a utilizar.

#### Exportação das texturas

O script identifica as imagens ligadas à entrada `Base Color` dos materiais e gera referências relativas no ficheiro MTL.

A ortofotografia será exportada uma única vez, apesar de ser utilizada por dois objetos diferentes.

<img src="images/exportar04.svg" width="60%">

*Reutilização da ortofotografia e exportação das texturas fotogramétricas consolidadas.*

As imagens PNG e JPEG são copiadas sem recompressão. Outros formatos, como TIFF, são convertidos para PNG.

Considerando a estrutura atual, são esperadas 18 imagens distintas:

- 1 ortofotografia;
- 17 texturas fotogramétricas resultantes do baking.

##### Materiais MTL

Os materiais são simplificados para evitar efeitos especulares indesejados durante a simulação astronómica.

Exemplo de um material gerado:

```
newmtl mat_001
Ka 1 1 1
Kd 1 1 1
Ks 0 0 0
Ns 8
illum 1
map_Kd textures/tex_001.png
```

O script não acrescenta iluminação emissiva às superfícies. A iluminação será calculada pelo Stellarium.

#### Estrutura dos ficheiros exportados

Na pasta onde tens o projeto Blender, será criada a seguinte estrutura:

```
Almendres/
├── Almendres.blend
├── baked_textures/
└── stellarium/
    └── Almendres/
        ├── scenery3d.ini
        ├── almendres.obj
        ├── almendres.mtl
        ├── almendres_ground.obj
        ├── export_manifest.json
        └── textures/
            ├── tex_001.png
            ├── tex_002.png
            ├── tex_003.png
            ├── ...
            └── tex_018.png
```

O formato das extensões das imagens dependerá dos ficheiros originais.

| Ficheiro               | Finalidade                         |
| ---------------------- | ---------------------------------- |
| `scenery3d.ini`        | Configuração do cenário            |
| `almendres.obj`        | Geometria visível completa         |
| `almendres.mtl`        | Materiais e referências às imagens |
| `almendres_ground.obj` | Superfície de navegação            |
| `export_manifest.json` | Registo técnico da exportação      |
| `textures/`            | Imagens utilizadas pelo cenário    |

Toda a pasta poderá ser transferida para outro computador sem necessidade de alterar os caminhos das texturas.

#### Configuração do Stellarium gerada automaticamente

O ficheiro `scenery3d.ini` terá uma estrutura semelhante à seguinte. Os valores geográficos indicados entre parênteses (<>) serão preenchidos automaticamente pelo script.

```ini
[model]
name=Cromeleque dos Almendres
landscape=Zero Horizon
scenery=almendres.obj
ground=almendres_ground.obj
obj_order=XYZ
camNearZ=0.1
camFarZ=1000.0
shadowDistance=100.0
author=Rui Loureiro
description=Modelo integrado do Cromeleque dos Almendres.

[general]
scenery_generate_normals=false
ground_generate_normals=true

[location]
name=Cromeleque dos Almendres
country=Portugal
planetName=Earth
landscapeKey=Zero Horizon
latitude=<BlenderGIS latitude>
longitude=<BlenderGIS longitude>
altitude=from_model
timezone=Europe/Lisbon

[coord]
grid_name=ETRS89 / Portugal TM06 (EPSG:3763)
orig_E=<BlenderGIS crs x>
orig_N=<BlenderGIS crs y>
orig_H=0.0
convergence_angle=from_grid
grid_meridian=-8.133108333333
zero_ground_height=<minimum terrain Z>
start_E=<observer easting>
start_N=<observer northing>
start_Eye=1.65
start_az_alt_fov=0,0,90
```

Foi utilizado `Zero Horizon` como paisagem inicial, para evitar que uma paisagem panorâmica interfira com a visualização do modelo tridimensional.

#### Execução do script

Para executar o script com output:

1. No `Script Editor`dar um nome ao script, `08-export_stellarium_scenery.py`
1. Na consola Python do Blender executar
    ```
    exec(bpy.data.texts["08-export_stellarium_scenery.py"].as_string())
    ```


Não é necessário tornar visível a coleção `Cromeleque_Baked` (ou `Cromeleque_Baked_Final`), porque o script lê diretamente a geometria das respetivas malhas.

No final da execução, dever-se-á obter um output com a seguinte estrutura:

```
--- Georeferencing ---

almendres_dtm_buffer: ... vertices; ... triangles
almendres_transition: ... vertices; ... triangles
01_Object_10_Baked: ... vertices; ... triangles
02_Object_11_Baked: ... vertices; ... triangles
...
almendres_dtm: ... vertices; ... triangles

--- Export completed ---
Objects: 19
Triangles: ...
Textures: 18
Grid convergence (degrees clockwise): ...
Start XY: ...
Output: ...
```

Os números de triângulos e vértices serão calculados durante a exportação.

O script não sobrescreve uma pasta de exportação existente. Para repetir o procedimento, devemos utilizar:

```python
OUTPUT_DIR = '//stellarium/Almendres_v2'
```

Ou apagar a pasta anterior.

## Instalação do cenário no Stellarium

No macOS, a localização habitual dos dados de utilizador do Stellarium é:

```
~/Library/Application Support/Stellarium/
```

Copia toda a pasta `Almendres` para:

```
~/Library/Application Support/Stellarium/scenery3d/Almendres/
```

Podes fazê-lo através do Terminal:

```
mkdir -p "$HOME/Library/Application Support/Stellarium/scenery3d"
```

```
cp -R "/caminho/do/projeto/stellarium/Almendres" \
    "$HOME/Library/Application Support/Stellarium/scenery3d/"
```

No Stellarium:

1. Abre a janela de configuração com `F2`.
2. Seleciona o separador `Plugins`.
3. Seleciona `Scenery3D`.
4. Ativa `Load at startup`.
5. Reinicia o Stellarium, caso necessário.
6. Abre a configuração do Scenery3D e seleciona `Cromeleque dos Almendres`.

## **10. Validação científica do cenário**

Depois de carregar o cenário, será necessário efetuar uma validação que vai além da aparência visual.

**Checklist de validação**

0 de 10

Carregamento de toda a geometria

Carregamento de todas as texturas

Preservação da escala métrica

Preservação das altitudes

Correspondência das coordenadas EPSG:3763

Orientação relativamente ao norte geográfico

Altura correta do observador

Continuidade do terreno durante a navegação

Validação dos azimutes dos alinhamentos

Validação da iluminação e das sombras

&#x20;Copiar checklist em Markdown

## **11. Limitações desta primeira implementação**

| Aspeto                 | Consideração                                                                       |
| ---------------------- | ---------------------------------------------------------------------------------- |
| Horizonte distante     | O terreno de detalhe não representa todo o horizonte real                          |
| Navegação              | Utiliza o MDT original, não o solo fotogramétrico                                  |
| Colisões laterais      | O observador poderá atravessar os menires                                          |
| Iluminação original    | As sombras incorporadas nas fotografias permanecem nas texturas                    |
| Convergência meridiana | Utiliza inicialmente a aproximação esférica do Stellarium                          |
| Altitude               | Pressupõe que o MDT mantém o referencial vertical original                         |
| Licenciamento          | É necessário confirmar as licenças das imagens e do modelo antes da redistribuição |

Para o TFM, será particularmente importante acrescentar posteriormente o terreno de grande extensão, de forma a representar corretamente o horizonte utilizado nas observações astronómicas.

O script passou na validação de sintaxe Python e foi desenvolvido com base na documentação e no código-fonte do Stellarium e do BlenderGIS. Ainda não foi executado no Blender nem testado no Stellarium.

**O próximo ensaio deverá ser o carregamento deste cenário no Stellarium, seguido da validação das coordenadas geográficas e da orientação relativamente ao norte verdadeiro.**