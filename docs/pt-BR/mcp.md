[Início](../../README.pt-BR.md) · [English](../en/mcp.md)

# Referência MCP · 78

Catálogo extraído do serviço local 1.0.0-rc1. Os identificadores correspondem às ferramentas expostas por stdio. O sinal de interrogação indica um argumento opcional. Omita esse sinal na chamada. Consulte o contrato JSON para tipos, valores padrão e enumerações.

[**Esquemas completos de entrada**](../mcp-tools.json)

Comece com `project_open`. Consulte `project_resume` para obter a revisão atual. Cada `key` identifica uma operação. Reutilize a chave ao repetir a mesma chamada e escolha uma nova para uma edição diferente. O campo `parent` identifica a revisão atual antes de alterar. O campo `revision` seleciona a versão a examinar. A presença de uma ferramenta não autoriza alterações no mundo.

## Projeto e tarefas

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `builder_capabilities` | — | Informa a versão e os recursos disponíveis no ambiente. |
| `project_open` | `project` | Abre ou inicializa um projeto persistente. |
| `project_status` | `project` · `revision?` | Lê a revisão, o desenho e as verificações compartilhadas. |
| `project_resume` | `project` | Mostra progresso, impedimentos e a próxima ação sugerida. |
| `project_page` | `project` · `revision` · `group` · `component?` · `cursor?` · `limit?` | Percorre componentes, blocos, rotas e ambientes por páginas. |
| `job_submit` | `project` · `revision` · `action` · `args` · `key` | Persiste uma tarefa com chave de operação. |
| `job_status` | `project` · `key` · `operation?` | Consulta, cancela ou retoma uma tarefa do cliente. |

## Referências e biblioteca

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `reference_add` | `project` · `path` · `label` | Importa uma referência autorizada e retorna seu hash. |
| `reference_view` | `project` · `asset` | Mostra a imagem guardada em tamanho reduzido. |
| `reference_region` | `project` · `asset` · `box` | Examina uma região da referência importada. |
| `reference_annotate` | `project` · `parent` · `key` · `asset` · `observed` · `inferred` · `constraints` | Registra observações, hipóteses e restrições separadamente. |
| `library_measure` | `project` · `asset` | Mede proporções e materiais de um schematic autorizado. |
| `library_save` | `project` · `revision` · `name` · `author` · `license` · `origin` · `notes` | Guarda uma técnica original aprovada com sua procedência. |
| `library_page` | `project` · `cursor?` | Consulta as receitas locais sem executá-las. |
| `library_candidate` | `project` · `entry` · `params` | Reutiliza um gerador sem copiar ajustes manuais. |

## Desenho e revisões

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `brief_set` | `project` · `parent` · `design` · `key` | Grava um desenho declarativo com origem, tamanho e peças nomeadas. |
| `city_plan` | `project` · `parent` · `lots` · `roads` · `origin` · `size` · `key` · `routes?` | Monta lotes e caminhos fornecidos pelo cliente. |
| `script_register` | `project` · `source` · `params?` · `seed?` | Executa o gerador no SDK isolado e cria uma proposta. |
| `proposal_generate` | `project` · `source` · `options` · `seed?` | Produz alternativas de um gerador com opções diferentes. |
| `design_validate` | `project` · `proposal` | Valida a proposta antes de promovê-la. |
| `proposal_select` | `project` · `parent` · `proposal` · `key` | Promove uma proposta com revisão pai explícita. |
| `parameter_edit` | `project` · `parent` · `changes` · `key` | Reexecuta a receita e preserva correções manuais compatíveis. |
| `component_edit` | `project` · `parent` · `part` · `key` | Insere, altera ou remove um componente pelo identificador. |
| `block_patch` | `project` · `parent` · `rows` · `key` | Sobrepõe blocos mediante conferência do estado anterior. |
| `revision_restore` | `project` · `parent` · `source` · `key` | Cria uma revisão a partir de outra, sem editar o mundo. |
| `revision_compare` | `project` · `before` · `after` | Conta diferenças por componente entre duas revisões. |

## Compilação e exportação

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `build_compile` | `project` · `revision` | Compila o desenho e verifica a exportação. |
| `schem_readback` | `project` · `revision` · `variant?` | Lê dimensões, paleta e quantidade de blocos do arquivo. |
| `schem_export` | `project` · `revision` · `variant?` | Entrega o caminho do schematic base ou de uma variante verificada. |
| `worldedit_package` | `project` · `revision` | Exporta a montagem e peças com seus posicionamentos. |
| `package_export` | `project` · `revision` · `edge?` · `vertical?` | Exporta regiões, mapas de componentes e máscaras de intervenção. |
| `block_registry` | `destination` · `search?` · `cursor?` · `limit?` | Pesquisa o catálogo e os materiais permitidos no destino. |
| `palette_resolve` | `project` · `revision` · `destination` | Gera e relê uma variante para o catálogo escolhido. |
| `variant_changes` | `project` · `variant` · `cursor?` · `limit?` | Lista trocas de materiais e posições sem resolução. |

## Inspeção e qualidade

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `render_views` | `project` · `revision` · `az?` · `el?` · `res?` · `clip?` · `mask?` · `level?` · `eye?` · `fov?` · `night?` | Gera PNG e metadados de câmera, com recorte opcional. |
| `section_view` | `project` · `revision` · `axis` · `level` | Abre um corte perpendicular ao eixo especificado. |
| `inspect_pixel` | `project` · `revision` · `view_id` · `x` · `y` · `crop?` · `display?` | Localiza o bloco visível e seu componente a partir de um pixel. |
| `component_view` | `project` · `revision` · `component` · `margin?` · `az?` · `el?` | Examina um componente com a vizinhança imediata. |
| `spatial_section` | `project` · `revision` · `low` · `high` · `axis?` · `cursor?` · `limit?` | Descreve uma seção por texto em coordenadas locais. |
| `spatial_conflicts` | `project` · `revision` · `cursor?` · `limit?` | Localiza obstruções em espaços que deveriam estar livres. |
| `check_geometry` | `project` · `revision` | Verifica volumes livres e rotas geométricas. |
| `inspection_plan` | `project` · `revision` | Lista lotes, salas, peças e rotas que precisam de inspeção. |
| `inspection_record` | `project` · `revision` · `items` · `status` · `reason` · `views` | Registra evidências e decisões por item. |
| `review_record` | `project` · `revision` · `scope` · `improved` · `passed` · `reason` · `key` | Registra a decisão e a justificativa da revisão. |
| `render_compare` | `project` · `before` · `after` · `az?` · `el?` | Compara revisões com a mesma câmera. |
| `quality_report` | `project` · `revision` | Separa evidências técnicas, cobertura e avaliações humanas e da IA. |
| `aesthetic_review` | `project` · `revision` · `scores` · `views` · `notes` | Registra uma estimativa do modelo, sem atribuir nota humana. |
| `coverage_page` | `project` · `revision` · `cursor?` | Consulta por páginas a cobertura de inspeção de uma obra. |

## Terreno e cidades

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `terrain_inspect` | `destination` · `low` · `high` | Consulta altura e material da superfície em cada coluna carregada. |
| `selection_get` | `destination` · `selection` | Consulta uma seleção registrada pelo operador. |
| `terrain_capture` | `project` · `destination` · `low` · `high` | Captura uma área autorizada e confere as colunas novamente. |
| `terrain_page` | `project` · `snapshot` · `cursor?` · `limit?` | Inspeciona relevo, vegetação, fluidos, suporte e cavidades. |
| `site_compare` | `project` · `snapshot` · `footprint` · `positions` · `limits` | Compara posições e rotações considerando intervenções necessárias. |
| `site_adapt` | `project` · `parent` · `key` · `snapshot` · `anchor` · `limits` | Ajusta o desenho à captura dentro dos limites de obra. |
| `district_plan` | `project` · `parent` · `key` · `side?` · `seed?` · `source?` | Cria o plano principal de uma cidade em regiões de 64 blocos. |
| `region_compile` | `project` · `revision` · `i` · `j` | Compila uma região em um projeto filho editável. |
| `region_update` | `project` · `parent` · `key` · `i` · `j` · `child_revision` | Fixa a revisão do filho em uma nova revisão da cidade. |
| `district_page` | `project` · `revision` · `cursor?` · `limit?` | Consulta o plano da cidade por páginas. |
| `district_export` | `project` · `revision` · `destination` | Exporta as regiões resolvidas para um único catálogo. |
| `district_map` | `project` · `revision` | Produz uma planta ortográfica da cidade compilada. |

## Studio e laboratório

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `studio_start` | — | Inicia o cliente local dedicado do Studio. |
| `studio_capture` | `at?` · `yaw?` · `pitch?` · `time_of_day?` | Captura uma imagem do Studio. |
| `studio_walk` | `points` | Percorre pontos com movimento normal do personagem. |
| `studio_stop` | — | Encerra a instância dedicada do Studio. |
| `studio_worldedit_test` | `project` · `revision` · `anchor` · `angle?` | Testa a colagem via WorldEdit dentro do Studio local. |
| `studio_result` | `project` · `revision` · `route?` | Consulta a inspeção do Studio e o fim de uma rota. |
| `lab_validate` | `project` · `revision` · `destination` · `anchor` · `trial?` · `verify?` | Executa a validação em um laboratório cadastrado. |
| `lab_walk` | `destination` · `points` | Percorre pontos no cliente do laboratório. |
| `lab_capture` | `destination` · `at?` · `yaw?` · `pitch?` | Registra uma captura do laboratório. |
| `lab_result` | `project` · `revision` · `trial` · `route?` | Recupera o resultado de um ensaio específico. |

## Operações no mundo

| Ferramenta | Entradas | Função |
| --- | --- | --- |
| `world_capabilities` | `destination` | Confere o destino cadastrado e as operações disponíveis. |
| `world_snapshot` | `destination` · `positions` | Consulta as posições indicadas em um mundo autorizado. |
| `world_observe` | `destination` | Solicita uma captura ao observador Fabric somente leitura. |
| `world_preview` | `project` · `revision` · `destination` · `anchor` · `baseline?` | Gera uma prévia de implantação e aponta conflitos. |
| `world_apply` | `project` · `preview` | Aplica uma prévia específica sob autorização. |
| `deployment_status` | `project` · `preview` | Mostra lotes confirmados e conflitos de uma prévia. |
| `region_reconcile` | `project` · `revision` · `destination` · `anchor` · `baseline` | Compara um lote filho com o último recibo e preserva divergências. |
| `world_revert` | `project` · `receipt` | Prepara uma prévia de reversão preservando edições posteriores. |

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
