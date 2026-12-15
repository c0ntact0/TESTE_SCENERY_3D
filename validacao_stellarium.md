# Validação do cenário tridimensional no Stellarium

## 1. Objetivos da validação

Após a exportação do cenário tridimensional do Cromeleque dos Almendres para o Stellarium, através do plugin Scenery3D, procedeu-se a um conjunto de ensaios destinados a verificar a preservação da informação geográfica e da orientação espacial do modelo.

A validação foi organizada em quatro componentes:

- Validação funcional do carregamento do cenário;
- Validação das coordenadas geográficas;
- Validação do posicionamento cartográfico e da altitude;
- Validação experimental da orientação relativamente ao norte verdadeiro.

Estas verificações assumem particular importância no contexto da astronomia cultural e da arqueoastronomia, uma vez que a utilização do cenário para a análise de alinhamentos astronómicos depende da correta localização e orientação geográfica do modelo tridimensional.

## 2. Validação funcional do cenário

O cenário foi exportado através do script `export_stellarium_scenery.py`, responsável pela geração dos ficheiros Wavefront OBJ, MTL, das respetivas texturas e do ficheiro de configuração `scenery3d.ini`.

A geometria visível do cenário integrou três componentes:

- O Modelo Digital do Terreno (MDT) recortado;
- A malha de transição entre o MDT e a fotogrametria;
- O modelo fotogramétrico com as texturas consolidadas através de *Texture Baking*.

Foi igualmente exportado o MDT original como superfície auxiliar de navegação, permitindo determinar a altura do observador independentemente da geometria dos menires.

O cenário foi carregado com sucesso no Stellarium, tendo sido possível verificar a representação da geometria, o carregamento das texturas e a apresentação das coordenadas cartográficas do observador.

Esta etapa permitiu validar funcionalmente a compatibilidade dos ficheiros produzidos com o plugin Scenery3D e a cadeia de processamento estabelecida entre o QGIS, o Blender e o Stellarium.

## 3. V1 — Validação das coordenadas geográficas

### 3.1. Coordenadas de referência

O terreno foi preparado utilizando o sistema de referência ETRS89 / Portugal TM06, identificado pelo código EPSG:3763.

As coordenadas da origem cartográfica e a respetiva localização geográfica foram recuperadas através das propriedades de georreferenciação do BlenderGIS.

| Parâmetro | Valor |
|---|---:|
| Sistema de referência | EPSG:3763 |
| Easting | 6,272.00 m |
| Northing | −123,315.00 m |
| Latitude | 38.557466828288696° |
| Longitude | −8.061151540796110° |

Para verificar a consistência da transformação de coordenadas, foi utilizado o QGIS para converter as coordenadas da origem cartográfica do sistema EPSG:3763 para o sistema EPSG:4326, recorrendo à classe `QgsCoordinateTransform` da API Python do QGIS.

### 3.2. Comparação entre aplicações

Após o carregamento do cenário no Stellarium, foram consultadas as coordenadas apresentadas na janela de localização geográfica da aplicação.

| Parâmetro | BlenderGIS | QGIS | Stellarium |
|---|---:|---:|---:|
| Latitude | 38.5574668283° | 38.5574668283° | N 38° 33′ 26.89″ |
| Longitude | −8.0611515408° | −8.0611515408° | W 8° 3′ 40.15″ |

Após a conversão das coordenadas apresentadas pelo Stellarium para graus decimais, foram obtidos os seguintes resultados:

| Parâmetro | QGIS | Stellarium |
|---|---:|---:|
| Latitude | 38.5574668283° | 38.5574694444° |
| Longitude | −8.0611515408° | −8.0611527778° |

As diferenças observadas foram:

| Métrica | Resultado |
|---|---:|
| Diferença na latitude | +0.0000026162° |
| Diferença na longitude | −0.0000012370° |
| Distância geodésica aproximada | 0.31 m |

Os resultados demonstram uma concordância numérica entre as coordenadas obtidas no BlenderGIS e no QGIS até à décima casa decimal apresentada.

Relativamente ao Stellarium, foi identificada uma diferença equivalente a aproximadamente 31 cm, evidenciando uma elevada concordância entre as localizações geográficas apresentadas pelas aplicações.

A origem desta diferença não foi determinada, não sendo possível atribuí-la exclusivamente ao arredondamento das coordenadas na interface do Stellarium.

A validação confirma a consistência da transformação e transferência das coordenadas geográficas entre as aplicações, mas não constitui uma avaliação independente da precisão geográfica absoluta do modelo.

## 4. V2 — Validação do posicionamento cartográfico

### 4.1. Posição inicial do observador

O plugin Scenery3D permite apresentar as coordenadas cartográficas da posição do observador no interior do cenário.

Após o carregamento do modelo, foram registados os seguintes valores:

| Parâmetro | Valor |
|---|---:|
| Sistema de referência | EPSG:3763 |
| Easting | 6,268.66 m |
| Northing | −123,310.39 m |
| Height | 410.13 m |
| Eye | 1.65 m |

A posição inicial do observador foi definida durante a exportação do cenário, utilizando o centro horizontal da caixa envolvente (*bounding box*) do modelo fotogramétrico.

Consequentemente, esta posição não coincide necessariamente com a origem cartográfica definida pelo BlenderGIS.

A relação entre as coordenadas locais do Blender e as coordenadas cartográficas é expressa por:

$$
E=E_0+X
$$

$$
N=N_0+Y
$$

$$
H=H_0+Z
$$

A comparação das coordenadas da origem cartográfica com as coordenadas apresentadas pelo Stellarium permitiu determinar o deslocamento horizontal do observador.

| Coordenada | Origem BlenderGIS | Observador Stellarium | Diferença |
|---|---:|---:|---:|
| Easting | 6,272.00 m | 6,268.66 m | −3.34 m |
| Northing | −123,315.00 m | −123,310.39 m | +4.61 m |

A distância horizontal entre as duas posições é de aproximadamente 5.69 m.

O deslocamento observado é coerente com a metodologia utilizada para definir a posição inicial do observador.

A confirmação quantitativa definitiva deste resultado requer ainda a comparação com as coordenadas exatas da caixa envolvente do modelo e com os parâmetros `start_E` e `start_N` do ficheiro de configuração do cenário.

### 4.2. Referencial vertical e altitude

Durante a validação foram identificados diferentes valores de altitude nas interfaces do Stellarium.

| Parâmetro | Valor |
|---|---:|
| Altitude na janela Location | 406 m |
| Altitude apresentada pelo Scenery3D (Height) | 410.13 m |
| Altura dos olhos (Eye) | 1.65 m |

O cenário foi configurado utilizando o parâmetro:

```ini
altitude=from_model
```

Nesta configuração, a altitude geográfica utilizada pelo Stellarium é determinada a partir da geometria do cenário, não correspondendo necessariamente à altitude local da posição do observador.

A diferença observada não constitui, por si só, evidência de um erro de georreferenciação vertical.

A validação definitiva da altitude deverá considerar o datum altimétrico dos dados geográficos originais, a superfície auxiliar de navegação e a comparação com referências altimétricas independentes.

## 5. V3 — Validação da orientação geográfica

### 5.1. Cálculo da convergência meridiana

O norte cartográfico definido pelo sistema de referência ETRS89 / Portugal TM06 não coincide necessariamente com o norte geográfico verdadeiro.

A diferença angular entre estas duas direções é denominada convergência meridiana.

A consideração desta diferença assume particular relevância na análise de alinhamentos arqueoastronómicos, uma vez que os azimutes utilizados nos cálculos astronómicos são definidos relativamente ao norte verdadeiro.

A convergência meridiana foi calculada utilizando a biblioteca PROJ, através da interface Python disponibilizada pelo `pyproj`.

| Parâmetro | Valor |
|---|---:|
| Sistema de referência | EPSG:3763 |
| Latitude | 38.557466828288696° |
| Longitude | −8.061151540796110° |
| Longitude do meridiano central | −8.133108333333333° |
| Convergência meridiana | +0.0448506307° |
| Convergência em segundos de arco | +161.4623″ |
| Sentido da correção no Stellarium | Horário |

Foi igualmente utilizada uma aproximação esférica para calcular a convergência meridiana:

$$
\gamma=\arctan\left[\tan(\lambda-\lambda_0)\sin(\varphi)\right]
$$

em que:

- $\gamma$ representa a convergência meridiana;
- $\lambda$ representa a longitude da localização;
- $\lambda_0$ representa a longitude do meridiano central;
- $\varphi$ representa a latitude da localização.

Os resultados obtidos pelos dois métodos apresentaram concordância à escala angular relevante para o projeto.

A correção da convergência meridiana foi configurada diretamente no Stellarium através dos parâmetros:

```ini
convergence_angle=from_grid
grid_meridian=-8.133108333333
```

Desta forma, foi possível preservar o referencial cartográfico original das malhas exportadas, evitando a aplicação de uma rotação adicional no Blender.

### 5.2. Influência da convergência meridiana

A ausência de correção da convergência meridiana introduziria um erro sistemático na orientação do cenário.

O desvio transversal correspondente pode ser determinado através da expressão:

$$
\Delta=d\sin(\gamma)
$$

em que $d$ representa a distância horizontal ao observador.

| Distância | Desvio transversal sem correção |
|---|---:|
| 10 m | 7.828 mm |
| 20 m | 15.656 mm |
| 30 m | 23.484 mm |
| 50 m | 39.140 mm |
| 100 m | 78.279 mm |
| 1,000 m | 782.791 mm |

Embora o desvio seja reduzido à escala do monumento, a convergência meridiana constitui uma componente sistemática conhecida, cuja correção contribui para a consistência geográfica e astronómica da simulação.

### 5.3. Metodologia de validação experimental

Para validar experimentalmente a orientação do cenário, foi desenvolvido o script `create_orientation_test.py`.

Este script permitiu gerar dez marcadores verticais de calibração, posicionados a distâncias horizontais de 10 m e 20 m da posição inicial do observador.

Foram consideradas cinco direções de referência, identificadas através de diferentes cores.

| Direção | Cor | Azimute verdadeiro esperado |
|---|---|---:|
| Norte verdadeiro | Azul | 0.000000° |
| Este verdadeiro | Laranja | 90.000000° |
| Sul verdadeiro | Verde | 180.000000° |
| Oeste verdadeiro | Roxo | 270.000000° |
| Norte cartográfico | Amarelo | 0.044851° |

A posição dos marcadores no referencial cartográfico foi determinada através das seguintes expressões:

$$
A_g=A_v-\gamma
$$

$$
X_m=X_o+d\sin(A_g)
$$

$$
Y_m=Y_o+d\cos(A_g)
$$

em que:

- $A_g$ representa o azimute cartográfico;
- $A_v$ representa o azimute verdadeiro;
- $\gamma$ representa a convergência meridiana;
- $(X_o,Y_o)$ representa a posição do observador;
- $(X_m,Y_m)$ representa a posição do marcador;
- $d$ representa a distância horizontal entre o observador e o marcador.

Foram produzidas duas versões independentes do cenário:

- `Almendres_Orientation_Test`, com correção da convergência meridiana;
- `Almendres_Orientation_NoCorrection`, sem correção da convergência meridiana.

Em ambos os cenários foram mantidas as mesmas posições dos marcadores, a mesma geometria do monumento e a mesma posição inicial do observador.

A variável experimental considerada foi a aplicação da correção da convergência meridiana pelo Stellarium.

### 5.4. V3.1 — Ensaio com correção da convergência meridiana

No primeiro ensaio foi mantida ativa a correção da convergência meridiana.

Após o carregamento do cenário, foi ativada a grelha de coordenadas azimutais do Stellarium, permitindo comparar visualmente a posição dos marcadores com os meridianos correspondentes às direções cardeais.

| Marcador | Azimute teórico | Resultado observado |
|---|---:|---|
| Norte verdadeiro | 0.000000° | Coincidência visual com o meridiano |
| Este verdadeiro | 90.000000° | Coincidência visual com o meridiano |
| Sul verdadeiro | 180.000000° | Coincidência visual com o meridiano |
| Oeste verdadeiro | 270.000000° | Coincidência visual com o meridiano |
| Norte cartográfico | 0.044851° | Pequeno desvio positivo em azimute |

A análise das capturas de ecrã permitiu verificar a coincidência visual dos marcadores correspondentes às quatro direções geográficas verdadeiras com os respetivos meridianos da grelha azimutal.

O marcador amarelo, correspondente ao norte cartográfico, apresentou um pequeno desvio para Este relativamente ao marcador azul, correspondente ao norte verdadeiro.

O sentido do desvio observado é consistente com o valor positivo da convergência meridiana calculada para a localização do cenário.

### 5.5. V3.2 — Ensaio sem correção da convergência meridiana

Para verificar experimentalmente o efeito da correção angular, foi realizado um segundo ensaio, no qual a correção da convergência meridiana foi desativada através do parâmetro:

```ini
convergence_angle=0.0
```

As posições dos marcadores foram mantidas inalteradas, permitindo utilizar este cenário como controlo experimental.

| Marcador | Azimute teórico | Resultado observado |
|---|---:|---|
| Norte verdadeiro | 359.955149° | Desvio negativo em azimute |
| Este verdadeiro | 89.955149° | Desvio negativo em azimute |
| Sul verdadeiro | 179.955149° | Desvio negativo em azimute |
| Oeste verdadeiro | 269.955149° | Desvio negativo em azimute |
| Norte cartográfico | 0.000000° | Coincidência visual com o meridiano |

A análise das capturas de ecrã permitiu verificar que os marcadores correspondentes às direções geográficas verdadeiras passaram a apresentar um desvio angular negativo relativamente aos respetivos meridianos.

Simultaneamente, o marcador correspondente ao norte cartográfico passou a coincidir visualmente com o meridiano de azimute 0°.

O comportamento observado é consistente com a ausência da correção da convergência meridiana.

### 5.6. Comparação dos resultados experimentais

A comparação dos dois ensaios permitiu avaliar o efeito da ativação e desativação da correção angular no Stellarium.

| Direção | Azimute teórico com correção | Azimute teórico sem correção | Diferença angular teórica |
|---|---:|---:|---:|
| Norte verdadeiro | 0.000000° | 359.955149° | 0.044851° |
| Este verdadeiro | 90.000000° | 89.955149° | 0.044851° |
| Sul verdadeiro | 180.000000° | 179.955149° | 0.044851° |
| Oeste verdadeiro | 270.000000° | 269.955149° | 0.044851° |
| Norte cartográfico | 0.044851° | 0.000000° | 0.044851° |

A diferença angular foi expressa considerando a natureza circular dos azimutes.

Os resultados obtidos foram qualitativamente consistentes com os valores teóricos previstos, permitindo obter evidência experimental dos seguintes aspetos:

- Preservação da orientação cartográfica durante a exportação do modelo tridimensional;
- Interpretação correta dos eixos espaciais pelo Stellarium;
- Aplicação efetiva da correção da convergência meridiana;
- Sentido correto da rotação aplicada ao cenário;
- Correspondência visual entre as direções geográficas verdadeiras e a grelha azimutal.

A realização do ensaio de controlo permitiu demonstrar que a alteração da configuração da convergência meridiana produz o efeito angular previsto.

Importa salientar que os valores angulares apresentados nas tabelas correspondem aos valores teóricos calculados, não a medições quantitativas efetuadas sobre as capturas de ecrã.

## 6. Limitações da validação

Apesar dos resultados satisfatórios obtidos, devem ser consideradas as seguintes limitações:

- A validação da orientação geográfica foi realizada através de observação visual, estando condicionada pela resolução gráfica, pelo campo de visão e pela projeção utilizada no Stellarium.
- Não foi ainda determinado quantitativamente o erro angular residual entre os marcadores e os meridianos da grelha azimutal.
- A concordância das coordenadas entre aplicações não constitui uma validação independente da precisão geográfica absoluta do modelo fotogramétrico.
- A posição cartográfica inicial do observador ainda necessita de confirmação numérica através dos parâmetros exatos utilizados durante a exportação.
- O referencial vertical e a altitude da superfície de navegação ainda não foram validados relativamente a referências altimétricas independentes.
- Os azimutes dos alinhamentos entre menires ainda não foram comparados com medições geográficas independentes.
- O terreno de detalhe não representa integralmente o horizonte topográfico distante, limitando a validação de fenómenos astronómicos próximos do horizonte.

## 7. Síntese das validações

| Identificador | Componente de validação | Resultado |
|---|---|---|
| V0 | Carregamento do cenário no Stellarium | Validado funcionalmente |
| V1.1 | Transformação EPSG:3763 para EPSG:4326 | Validada numericamente |
| V1.2 | Correspondência BlenderGIS/QGIS | Validada numericamente |
| V1.3 | Localização geográfica no Stellarium | Concordância com desvio de aproximadamente 0.31 m |
| V2.1 | Posicionamento cartográfico do observador | Parcialmente validado |
| V2.2 | Referencial vertical e altitude | Por concluir |
| V3.0 | Cálculo da convergência meridiana | Validado matematicamente |
| V3.1 | Orientação com correção meridiana | Validada qualitativamente |
| V3.2 | Orientação sem correção meridiana | Validada qualitativamente |
| V3.3 | Sentido da correção meridiana | Validado experimentalmente |
| V3.4 | Erro angular residual | Por quantificar |

## 8. Conclusão

As validações realizadas permitiram demonstrar a compatibilidade funcional do cenário tridimensional do Cromeleque dos Almendres com o plugin Scenery3D do Stellarium e a consistência da transferência da informação geográfica entre o QGIS, o Blender e o Stellarium.

A comparação das coordenadas geográficas evidenciou uma elevada concordância entre as aplicações, tendo sido identificada uma diferença equivalente a aproximadamente 0.31 m relativamente à localização apresentada pelo Stellarium.

A validação experimental da orientação geográfica, através da realização de dois ensaios com e sem correção da convergência meridiana, permitiu confirmar qualitativamente a aplicação e o sentido da correção angular prevista para o sistema de referência EPSG:3763.

Os resultados demonstram a viabilidade da metodologia utilizada para a representação de património arqueológico georreferenciado em ambientes de simulação astronómica.

A quantificação do erro angular residual, a validação independente dos alinhamentos entre menires e a representação do horizonte topográfico envolvente constituem etapas complementares necessárias para uma avaliação científica mais abrangente da utilização do cenário em estudos de astronomia cultural e arqueoastronomia.