<div align="center">

**[English](README.md)　·　[Português do Brasil](README.pt-BR.md)**

# BigBangBuilder

**Transforme uma ideia de arquitetura em construções editáveis para Minecraft Java.**

Servidor MCP local para Codex, Claude Code e clientes compatíveis<br>
`1.0.0-rc1`　 `Linux x86-64`　 `Fabric 1.21.1`　 `Paper 26.3`

[**Baixar construções**](docs/pt-BR/gallery.md)　·　[**Começar**](docs/pt-BR/setup.md)　·　[**Consultar 78 ferramentas**](docs/pt-BR/mcp.md)

</div>

![P03 · Centro Pokémon pronto no mundo de testes do Paper](docs/images/center-front.png)

*Centro Pokémon, revisão 5. Captura dentro do Paper. Os telhados vermelhos vieram do conceito. A recepção, os caminhos e os fundos foram projetados para que os jogadores pudessem explorar o prédio.*

Comece com uma imagem, uma descrição ou um terreno medido. O cliente de IA interpreta a referência e propõe um projeto. O BigBangBuilder transforma o desenho em blocos, guarda as revisões e gera schematics. Você pode retirar o telhado da visualização, descobrir a qual componente um bloco pertence e editar só aquela peça.

| Referência e primeira versão | Interior da versão final |
| --- | --- |
| ![Conceito e versão inicial](docs/images/reference-comparison.png) | ![Recepção no Fabric](docs/images/center-desk.png) |
| Arte original à esquerda e versão 0.2 à direita. | Captura real no Fabric após a revisão da planta. |

> **Código aberto · Apache 2.0** — [Compile no Linux](docs/pt-BR/setup.md), [leia o gerador do Centro](showcase/generators/center.py) ou [contribua](CONTRIBUTING.md).

## Por onde começar

| Quero… | Abrir |
| --- | --- |
| Testar uma construção pronta | [**Galeria e schematics**](docs/pt-BR/gallery.md) |
| Conectar meu cliente de IA no Linux | [**Instalação e perfis**](docs/pt-BR/setup.md) |
| Projetar a partir de uma imagem ou descrição | [**Oficina prática**](docs/pt-BR/workshop.md) |
| Editar um bairro e preservar os vizinhos | [**Valdória, 512 × 512**](docs/pt-BR/city.md) |
| Adaptar ao relevo, controlar alterações e recuperar blocos | [**Operação do servidor**](docs/pt-BR/servers.md) |
| Criar uma integração | [**Referência MCP**](docs/pt-BR/mcp.md) · [JSON](docs/mcp-tools.json) |
| Conferir os testes | [**Evidências e limitações**](docs/pt-BR/checks.md) |

## De uma sala a uma cidade

| [ Castelo ](docs/pt-BR/gallery.md#castle) | [ Vila japonesa ](docs/pt-BR/gallery.md#village) |
| --- | --- |
| ![Ponte e torres](docs/images/castle-exterior.png) | ![Portal e lagos](docs/images/village-exterior.png) |
| [**Mansão moderna**](docs/pt-BR/gallery.md#house) | [**Chalés de montanha**](docs/pt-BR/gallery.md#ridge) |
| ![Terraço da piscina](docs/images/house-exterior.png) | ![Chalés em patamares](docs/images/ridge-exterior.png) |

[![Bairro central de Valdória na implantação inicial do Paper](docs/images/city-overview.png)](docs/pt-BR/city.md)

A captura acima mostra a cidade inicial no Paper. Os downloads da revisão 3 contêm **64 regiões, 172 ambientes e 1.090.517 blocos colocados**. Oito cantos antes fechados agora têm acesso nas torres revisadas.

> O fluxo começa offline. Uma colagem manual pelo WorldEdit ignora as regras de revisão e preservação do Builder. Use primeiro um mundo de testes vazio.

Documentação original · [Apache-2.0](LICENSE) · Imagens e créditos · [NOTICE](NOTICE)<br>
Projeto independente da comunidade. Minecraft, Pokémon e marcas relacionadas pertencem aos respectivos titulares.

## Timelapse ao vivo

Veja o [guia de timelapse com AutoDoc](TIMELAPSE.md).
