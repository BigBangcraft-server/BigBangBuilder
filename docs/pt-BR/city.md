[Início](../../README.pt-BR.md) · [English](../en/city.md)

# Valdória · 512 × 512

O [gerador de bairros](../../showcase/generators/district.py) usa a posição de cada região para alinhar as ruas. Para obter a revisão final com os ajustes da torre, use os arquivos da revisão 3 abaixo.

[**Fabric 1.21.1 · ZIP**](../../showcase/fabric/valdoria-r3.zip) · [**Paper 26.3 · ZIP**](../../showcase/paper/valdoria-r3.zip) · [Fabric JSON](../../showcase/fabric/manifest.json) · [Paper JSON](../../showcase/paper/manifest.json)

Uma cidade desse porte é mais fácil de editar como 64 projetos. O projeto principal registra a revisão de cada região que compõe a cidade. Os dois pacotes trazem os 64 schematics finais e os manifestos de posicionamento. Bancos de dados, registros de autoria por bloco e permissões do servidor ficam fora dos pacotes.

| Planta · norte para cima | Setor 3,3 à noite · motor |
| --- | --- |
| ![Valdória](../images/city-map.png) | ![3,3](../images/city-night.png) |

![Setor central durante o dia · render da revisão 3](../images/city-day.png)

## Posicionar uma região

Cada arquivo ocupa 64 × 48 × 64 blocos. Escolha uma âncora comum `(X,Y,Z)`. O arquivo `valdoria_i_j.schem` usa a posição `(X + 64i, Y, Z + 64j)`. O primeiro número cresce para leste e o segundo para sul. Se o importador respeita o deslocamento gravado `(0,-4,0)`, a camada inferior fica quatro blocos abaixo da âncora. Não aplique o deslocamento duas vezes.

| Arquivo | Translação | Exemplo com origem `(100,80,200)` |
| --- | --- | --- |
| `valdoria_0_0.schem` | `0, 0, 0` | `100, 80, 200` |
| `valdoria_3_3.schem` | `192, 0, 192` | `292, 80, 392` |
| `valdoria_4_3.schem` | `256, 0, 192` | `356, 80, 392` |
| `valdoria_7_7.schem` | `448, 0, 448` | `548, 80, 648` |

Teste primeiro as duas regiões centrais em um mundo vazio. Alinhe as ruas e atravesse a divisa nos dois sentidos. Confira o espaço subterrâneo antes de continuar por fileira. Mantenha o mesmo catálogo em toda a cidade. Veja o [**guia de colagem**](gallery.md).

## Um problema de acesso escondido pela cobertura

Na revisão anterior, duas fortalezas tinham oito cantos fechados. Havia piso e altura livre, mas 40 posições eram inacessíveis. A revisão 3 abriu as passagens e instalou pisos iluminados nos setores 3,3 e 4,3. Os outros 62 setores foram mantidos.

| Antes · cantos fechados | Depois · passagens iluminadas |
| --- | --- |
| ![A](../images/city-before.png) | ![B](../images/city-after.png) |
| **Paper · salão de partida** | **Fabric · chegada** |
| ![Paper](../images/city-hall.png) | ![Fabric](../images/city-corner.png) |

Após reinício, a auditoria dos mundos salvos conferiu 1.090.517 blocos colocados, 112 divisas, 172 ambientes e 309 rotas por plataforma. A análise de piso plano conectou 235.615 posições com dois blocos livres acima. Um personagem do Minecraft também caminhou até cada um dos oito cantos corrigidos nos dois servidores.

## Criar seus próprios bairros

1. Abra um projeto novo com `project_open`. Use `district_plan` com `parent=0`, chave inédita, semente 42 e lado múltiplo de 64. Comece com 128. Omita `source` para usar o gerador integrado.
2. Chame `job_submit` com a revisão retornada, `action="districts"`, `args={}` e chave estável. Consulte `job_status` com a mesma chave. Confira `district_page` e `district_map`.
3. Use `region_compile` para localizar o projeto filho. Edite e compile o filho. Fixe a nova revisão do filho com `region_update` no projeto principal e recompile os distritos.
4. Resolva uma variante de paleta para cada filho fixado, com o mesmo catálogo de destino. Use `district_export` no projeto principal. Se aparecer `REGION_CONFLICT`, preserve os arquivos editados e reconcilie as mudanças antes de repetir.

O gerador é o ponto de partida. Os ZIPs também incorporam as edições manuais posteriores das torres.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
