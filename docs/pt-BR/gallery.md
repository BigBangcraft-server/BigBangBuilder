[Início](../../README.pt-BR.md) · [English](../en/gallery.md)

# Galeria de construções

Escolha **Fabric 1.21.1** para o catálogo 3955 ou **Paper 26.3** para o catálogo testado 5023. A exportação base corresponde ao arquivo exato do teste de reprodução. Os três usam o formato Sponge v2. Abra o arquivo no GitHub e use **Download raw file** para evitar salvar a página HTML.

Os totais contam blocos diferentes de ar, incluindo fundações. As dimensões são os limites em X × Y × Z. Uma rota corresponde a uma verificação geométrica identificada. As caminhadas em jogo têm contagem própria.

[**Centro Pokémon**](#center)<br>
39 × 38 × 37 · 9.791 blocos · 6 rotas<br>
[Base](../../showcase/base/center.schem) · [Fabric](../../showcase/fabric/center.schem) · [Paper](../../showcase/paper/center.schem) · [Gerador](../../showcase/generators/center.py)

[**Castelo do fosso**](#castle)<br>
65 × 55 × 65 · 28.920 blocos · 4 rotas<br>
[Base](../../showcase/base/castle.schem) · [Fabric](../../showcase/fabric/castle.schem) · [Paper](../../showcase/paper/castle.schem) · [Gerador](../../showcase/generators/interiors.py)

[**Vila japonesa**](#village)<br>
65 × 55 × 65 · 23.412 blocos · 8 rotas<br>
[Base](../../showcase/base/village.schem) · [Fabric](../../showcase/fabric/village.schem) · [Paper](../../showcase/paper/village.schem) · [Gerador](../../showcase/generators/interiors.py)

[**Mansão moderna**](#house)<br>
65 × 55 × 65 · 21.208 blocos · 4 rotas<br>
[Base](../../showcase/base/house.schem) · [Fabric](../../showcase/fabric/house.schem) · [Paper](../../showcase/paper/house.schem) · [Gerador](../../showcase/generators/interiors.py)

[**Chalés de montanha**](#ridge)<br>
65 × 55 × 65 · 50.629 blocos · 9 rotas<br>
[Base](../../showcase/base/ridge.schem) · [Fabric](../../showcase/fabric/ridge.schem) · [Paper](../../showcase/paper/ridge.schem) · [Gerador](../../showcase/generators/interiors.py)

[**Valdória r3**](city.md)<br>
512 × 48 × 512 · 1.090.517 blocos · 309 rotas<br>
[Fabric ZIP](../../showcase/fabric/valdoria-r3.zip) · [Paper ZIP](../../showcase/paper/valdoria-r3.zip)

## Primeira colagem em um mundo descartável

1. Confira se a versão instalada do WorldEdit lê o catálogo escolhido. Comece com um arquivo pequeno na pasta de schematics configurada na instalação.
2. Reserve espaço ao redor da âncora. O Centro começa no deslocamento `(-19, -2, -10)`. Os outros quatro começam em `(-32, -5, -32)`. A frente do Centro aponta para norte, em Z negativo.
3. Para o arquivo `center.schem`, execute os comandos em uma posição livre do mundo de testes. A colagem que ignora ar mantém o terreno existente dentro das salas. Confira o espaço antes.

```text
//schem load center
//paste -a
```

Caminhe da entrada até os fundos, confira as fundações e a âncora. Se a versão mantiver histórico, `//undo` pode desfazer a última edição. Guarde uma cópia do mundo. Para um lote ocupado ou protegido, use o [**fluxo do servidor**](servers.md).

<a id="center"></a>

## Centro Pokémon

Siga o tapete da marquise até o balcão. As janelas laterais iluminam a espera. A ala dos fundos abriga a enfermaria. No corte, acompanhe os caminhos antes de avaliar o telhado por fora.

![center · Paper 26.3](../images/center-front.png)

| Interior no Fabric | Corte horizontal no renderizador |
| --- | --- |
| ![Fabric · center](../images/center-desk.png) | ![center · corte](../images/center-cut.png) |

[**Base**](../../showcase/base/center.schem) · [**Fabric**](../../showcase/fabric/center.schem) · [**Paper**](../../showcase/paper/center.schem)

<a id="castle"></a>

## Castelo do fosso

Uma ponte estreita enquadra o portão vermelho. As quatro torres marcam o perímetro e o tapete central leva ao trono. Confira a chegada, as duas rotas da muralha e a passagem dentro do salão.

![castle · Paper 26.3](../images/castle-exterior.png)

| Interior no Fabric | Corte horizontal no renderizador |
| --- | --- |
| ![Fabric · castle](../images/castle-inside.png) | ![castle · corte](../images/castle-plan.png) |

[**Base**](../../showcase/base/castle.schem) · [**Fabric**](../../showcase/fabric/castle.schem) · [**Paper**](../../showcase/paper/castle.schem)

<a id="village"></a>

## Vila japonesa

O portal define o eixo principal. Lagos e cerejeiras separam quatro pavilhões. Cada um tem um caminho pelo jardim e outro no interior. Confira a altura dos beirais no encontro com a vegetação.

![village · Paper 26.3](../images/village-exterior.png)

| Interior no Fabric | Corte horizontal no renderizador |
| --- | --- |
| ![Fabric · village](../images/village-inside.png) | ![village · corte](../images/village-plan.png) |

[**Base**](../../showcase/base/village.schem) · [**Fabric**](../../showcase/fabric/village.schem) · [**Paper**](../../showcase/paper/village.schem)

<a id="house"></a>

## Mansão moderna

O terraço prolonga a sala até a piscina. A moldura de madeira destaca a entrada em meio ao vidro. A planta mostra o estúdio e a sala distribuídos ao longo da circulação comum.

![house · Paper 26.3](../images/house-exterior.png)

| Interior no Fabric | Corte horizontal no renderizador |
| --- | --- |
| ![Fabric · house](../images/house-inside.png) | ![house · corte](../images/house-plan.png) |

[**Base**](../../showcase/base/house.schem) · [**Fabric**](../../showcase/fabric/house.schem) · [**Paper**](../../showcase/paper/house.schem)

<a id="ridge"></a>

## Chalés de montanha

Quatro chalés sobem a encosta. A escadaria central leva ao cume. O corte horizontal atravessa os chalés de cima e passa pelos telhados mais baixos, por isso as duas fileiras aparecem de formas diferentes.

![ridge · Paper 26.3](../images/ridge-exterior.png)

| Interior no Fabric | Corte horizontal no renderizador |
| --- | --- |
| ![Fabric · ridge](../images/ridge-inside.png) | ![ridge · corte](../images/ridge-plan.png) |

[**Base**](../../showcase/base/ridge.schem) · [**Fabric**](../../showcase/fabric/ridge.schem) · [**Paper**](../../showcase/paper/ridge.schem)

As legendas distinguem capturas reais do Minecraft das vistas do motor. Os arquivos contêm arquitetura e decoração. NPCs, lojas e mecânicas de jogo são configurados separadamente.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)

## Centro P03

Pacote de demonstração com a construção, capturas, percursos e arquivos para o WorldEdit.

[Pacote completo](../../showcase/centro-p03/CentroP03.zip) · [Schematic](../../showcase/centro-p03/CentroP03/P03-Centro-Pokemon.schem) · [Pacote WorldEdit](../../showcase/centro-p03/CentroP03/P03-WorldEdit.zip)
