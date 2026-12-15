[Início](../../README.pt-BR.md) · [English](../en/workshop.md)

# Da imagem de referência a uma construção explorável

O exercício usa o Centro Pokémon no canto superior direito da prancha. Comece pela silhueta. A torre fica atrás da cobertura principal, a placa avança pela lateral e a porta tem um arco menor. A fachada dos fundos, as dimensões internas e a escada dependem de decisões de projeto.

[![P03 · canto superior direito](../images/reference-board.png)](../images/reference-board.png)

## 1 · Orientar a IA

Anexe a imagem a um cliente com visão. O cliente interpreta a imagem e decide o que construir. O servidor MCP guarda as referências e compila o projeto. Com um cliente de texto, descreva explicitamente os volumes, as dimensões, os materiais e os caminhos.

> Abra um novo projeto chamado HarborClinic. Use como referência a construção no canto superior direito. Oriente a fachada para norte e respeite 39 × 38 × 37 blocos na ordem X, Y, Z. Mantenha a cobertura vermelha curva, a torre e a placa saliente. Projete uma enfermaria na ala dos fundos. Reserve um caminho da rua até a recepção e outro até a espera. Mostre duas propostas com a mesma câmera e um corte horizontal. Salve a revisão escolhida e exporte um schematic local. Não conecte a um servidor.

Abra o projeto com `project_open` e use `project_resume` antes de editar um projeto existente. Anexe um arquivo local autorizado com `reference_add`. Em `reference_annotate`, registre os elementos visíveis em `observed` e as hipóteses de projeto em `inferred`. A nova revisão retornada será a revisão pai da próxima mudança.

## 2 · Começar com um desenho pequeno

Em um projeto vazio, envie os argumentos abaixo para `brief_set` depois de `project_open`. A base tem nove blocos de largura. Três peças menores deixam o centro livre. Esse desenho declarativo também funciona quando o SDK isolado está indisponível.

```json
{
  "project": "GateDemo",
  "parent": 0,
  "key": "gate01",
  "design": {
    "origin": [0, 0, 0],
    "size": [9, 6, 5],
    "parts": [
      {"id":"floor","kind":"box","block":"stone","to":[8,0,4]},
      {"id":"left","kind":"box","block":"bricks","at":[1,1,2],"to":[0,3,0]},
      {"id":"right","kind":"box","block":"bricks","at":[7,1,2],"to":[0,3,0]},
      {"id":"lintel","kind":"box","block":"dark_oak_planks","at":[1,5,2],"to":[6,0,0]}
    ]
  }
}
```

Chame `build_compile` e `schem_readback` com a revisão retornada. As coordenadas são locais à peça e incluem as extremidades. O exemplo ocupa **60 blocos**. Para examinar o vão por texto, use `spatial_section` ao longo de Z, na posição Z=2.

## 3 · Criar um projeto paramétrico

Use outro projeto. O trecho abaixo entra no campo `source` de `script_register`. O ambiente isolado fornece `scene`, `params`, `math` e `rng` com semente. Não é preciso importar módulos.

```python
height = params.get("height", 4)
scene.bounds([0, 0, 0], [9, height + 2, 5])
scene.part("floor")
scene.box((0, 0, 0), (8, 0, 4), "stone")
scene.part("gate", uses=["floor"])
for x in (1, 7):
    scene.box((x, 1, 2), (x, height, 2), "bricks")
scene.box((1, height + 1, 2), (7, height + 1, 2), "dark_oak_planks")
```

Use `design_validate` com o ID da proposta e `proposal_select` com a revisão pai atual e uma chave inédita. Compile a revisão retornada. Para elevar a viga, chame `parameter_edit` com `changes={"height":6}` e outra chave. Recompile e confira as duas revisões com `revision_compare` e `render_compare`.

| SDK | Aplicação |
| --- | --- |
| `bounds` · `part` | Limites e componentes identificados com dependências |
| `box` · `block` · `cut` | Paredes, detalhes e aberturas. Use `mode="empty"` para ocupar somente espaços vazios. |
| `revolve` · `extrude` | Perfis de torres e plantas irregulares |
| `sweep` · `bezier` | Cumeeiras, caminhos e detalhes curvos |
| `room` · `route` | Ambientes identificados e extremidades de trajetos para validação |

## 4 · Inspecionar por vários ângulos

| Nível 1 · volumes | Nível 2 · materiais |
| --- | --- |
| ![L1](../images/center-preview.png) | ![L2](../images/center-detail.png) |
| **Render noturno** | **Nível 3 · cliente real** |
| ![Iluminação](../images/center-night.png) | ![Recepção](../images/center-desk.png) |

Use `render_views` com `level=1` para os volumes e `level=2` para materiais, luz e vidro. Mantenha `az=29`, `el=12` e `res=640` para repetir a comparação. O terceiro nível exige um cliente real no laboratório autorizado. O renderizador não aceita `level=3`.

Use `inspect_pixel` com a identificação da vista original, a revisão e as coordenadas do pixel. Informe `crop` e `display` se redimensionou a imagem. A consulta revela a qual peça pertence um bloco saliente. Confira o entorno com `component_view` antes de editar.

## 5 · Editar e passar o projeto adiante

Prefira `parameter_edit` em um gerador. A edição direta de componentes desvincula a receita. Para uma mudança manual, use `block_patch` com linhas contendo X, Y, Z, estado esperado e estado novo. Resolva divergências antes de prosseguir. Use `revision_restore` para recuperar um desenho antigo como nova revisão. Isso não desfaz alterações no mundo.

Recompile, confira `check_geometry` e `coverage_page` e use `schem_export` para um arquivo ou `package_export` para regiões com máscaras. Compartilhe o nome do projeto e a revisão. O próximo cliente deve chamar `project_resume` e conferir a revisão pai atual.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
