---
name: bigbangbuilder
description: "Projetar, construir, revisar e corrigir arquitetura no Paper 26.3 ou Fabric 1.21.1 através do MCP bigbangbuilder. Use para transformar referências visuais em schematics, editar lotes e cidades, testar no Studio ou reconciliar mudanças em servidores autorizados."
---

# BigBangBuilder

Atue como arquiteto no Codex. A análise de imagens e as decisões estéticas são suas. O MCP guarda o histórico e executa as operações de construção. Limite a tarefa à arquitetura. Trabalhe até obter uma versão utilizável, respeitando o escopo do pedido. Se o MCP ainda não estiver visível, localize a instalação pelo comando `codex mcp get bigbangbuilder` e use o cliente Python local em `tools/smoke.py` como referência para invocar o mesmo transporte stdio.

## Operação local e compatibilidade 0.2

Consulte `builder_capabilities` e use `project_page` para navegar por ambientes, lotes e componentes. Em consultas textuais, use `spatial_section`, `spatial_conflicts` e `terrain_inspect`. O eixo Y sobe. O norte fica no sentido negativo de Z. As imagens e as análises visuais da seção 3 são opcionais para uma sessão de texto. Não registre observações visuais sem conferir as imagens. Um projeto pode exigir aprovação humana.

No destino autorizado, consulte `block_registry`, `palette_resolve` e `variant_changes`. Use a variante exata em `schem_export`. Teste no ambiente isolado com `lab_validate` ou `job_submit` com ação lab. Consulte `lab_result`, `lab_capture` e `lab_walk`. A revisão por destino é obrigatória quando exigida pela política. Mantenha pendências explícitas e prossiga nos demais lotes. O modo legado abaixo usa o Studio Fabric integrado e revisão visual.

## 1. Contexto e desenho

- Inicie por `project_open`. Para retomar use `project_status`, leia design.json, decisões, últimas falhas e `inspection_plan`. Identificadores simples sem espaços. Nunca reutilize uma chave para outra operação. Para retomar uma falha incerta, consulte a mesma chave antes de reenviar.
- Cadastre imagens autorizadas com `reference_add` e examine cada uma com `reference_view`. Distingua medidas exigidas e aspectos observados de suas inferências. Registre em design.references os hashes e descrições, pontos de vista, frente, silhueta, materiais, iluminação, pisos, escala humana e partes ocultas que inventará. Para uma referência sem caminho, interprete visualmente a imagem da conversa e registre a limitação.
- Escolha um estilo coerente. Desenhe circulação e terreno antes dos detalhes. Dê função aos cômodos. Garanta transições entre base, corpo, cobertura e paisagem. Combine geradores com blocos individuais. Evite repetir a mesma fachada pela cidade. Organize distritos, lotes independentes e rotas entre eles. Defina a entrada e um destino interior de cada lote, as escadas e todas as ligações.

## 2. Contrato local

- Use `brief_set` com parent atual ou 0. A estrutura mínima é `{"origin":[-7,0,-7],"size":[15,15,15],"parts":[{"id":"casa","kind":"house","block":"bricks"}],"routes":{"entrada":[[0,0,-4],[0,0,0]]}}`. Eixos X,Y,Z relativos à âncora de colagem. Extensão inclui ar. Y sobe, norte é −Z. A ordem das peças determina sobreposições. Só use blocos vanilla. Confira examples/aurora.json, porto.json e enseada.json na raiz da instalação.
- Cada peça aceita at, rotation em graus de 90, block simples ou lista ponderada com seed no projeto. Tipos box (to inclusivo relativo), blocks (rows de x,y,z,estado), import (asset SHA), tube/cylinder/cone/arch (radius,height), stairs/tree (height), road/line/bridge (path,radius,drop), terrain (floor,columns [x,z,y],surface), house (depth,radius,height,roof). Use `city_plan` para casas e vias, `brief_set` para composição livre. Para reuso exporte uma revisão e importe-a como asset no outro projeto. Cada rooms[] exige id e part. Em lots[] inclua id, district e bounds. Reserve volumes livres em clear[] como pares de cantos inclusivos.
- routes associa cada nome a dois blocos de piso sólidos. waypoints opcional usa posições decimais dos pés a partir do centro da primeira célula até a última. Não pule o caminho real. Configure rotas curtas adicionais onde for preciso. Use `build_compile`, `schem_readback` e `check_geometry`. Para modelos grandes use `job_submit`, consulte `job_status` até terminar. Se exceder o limite do Studio, subdivida em projetos menores com pontos em comum e teste as conexões sobrepostas.

## 3. Observar, testar, corrigir

1. Examine renders da frente, fundo, laterais, cobertura e isométrica com `render_views`. Em cada prédio inspecione peças, cortes de todos os andares com `section_view`, interiores e transições com `component_view`. Confira a lista de texturas ausentes. Compare com a referência nos mesmos ângulos e com a melhor versão conhecida. Para entender uma falha use mask, `inspect_pixel` na resolução original e `revision_compare`.
2. Ajuste a peça na origem com `component_edit`. Para acabamento manual use `block_patch` com estado anterior exato. Recompile e confira todas as peças afetadas. Nunca remova a camada manual sem autorização. Retorne à versão anterior com `revision_restore` criando uma nova revisão.
3. Execute `job_submit(action="validate",args={"anchor":[0,-59,0],"cam":{"at":[19,22,-28],"yaw":26,"pitch":2}})` ajustando a câmera ao projeto. A caixa toda será substituída apenas no Studio. Reserve o volume livre. Inspecione `studio_result` geral e de **cada** rota, o traçado, e `studio_capture` em vistas diurnas e noturnas. Confirme a colagem em uma área de teste livre por `studio_worldedit_test` quando disponível. Feche só o Studio com `studio_stop` após concluir seus trabalhos.
4. Registre observações verificáveis por parte com `inspection_record`, IDs das vistas e status. Somente movimento verificado aprova uma rota. Marque áreas impedidas e prossiga nas demais. Não afirme que inspecionou o que não viu. Use `review_record` por escopo e `release` para o conjunto. Preserve a melhor versão validada após três tentativas consecutivas sem melhoria significativa. Registre por que cada tentativa melhorou ou não. Não reinicie a contagem trocando o nome do escopo para contornar o limite.
5. Entregue links de `schem_export`, `worldedit_package`, comparações visuais, capturas reais, versão, origem, medidas, destino e pendências. Diferencie modelo gerado, percurso verificado, revisão aprovada e publicação.

## 4. Outras instalações na mesma máquina

Nunca matricule um destino automaticamente. Use só a autorização do usuário para o servidor e a região correspondentes. Confira `world_capabilities`. Em observe use `world_snapshot` e `world_observe` apenas com consentimento. Verifique blocos e limites, faça uma prévia `world_preview` com recibo anterior quando houver. Leia conflitos e tente outra implantação que mantenha o jardim, a obra humana e as rotas. Revalide qualquer revisão alterada. Continue os lotes independentes. Respeite deny e review. Use `world_apply` somente para o hash da prévia autorizada. Para desfazer use `world_revert`, inspecione as proteções e aplique o novo hash somente com autorização. Nunca edite política nem execute comandos livres para contornar restrições.

## BigBangBuilder 1.0

Descubra as ferramentas de cada sessão com builder_capabilities. Projetos compartilhados usam project_resume e filas privadas. Registre interpretações e hipóteses em reference_annotate. Crie propostas via script_register ou proposal_generate com o SDK isolado, use design_validate e escolha com proposal_select. Passe source como texto. Exemplos em examples/centro.py e examples/district.py. Só o cliente conectado interpreta imagens. Consulte docs/1.0/GUIDE-pt.md para parâmetros e escopo.

Após build_compile, use render_views com level=1 e 2. Compare vistas equivalentes, confira interiores e cortes. Use parameter_edit para regenerar scripts e preserve as correções manuais. Consulte selection_get e terrain_capture apenas para terrenos autorizados. site_adapt prepara uma nova revisão. Para cidades use district_plan, job_submit com ação districts e district_page. Use quality_report para separar a avaliação do usuário da estimativa da IA. Confirme o destino, a variante, os trajetos e os limites da política antes de qualquer escrita.

Confira runtime em builder_capabilities. Se o SDK estiver indisponível, use brief_set com peças declarativas. Se local_bridge estiver desativado, trabalhe offline e informe o limite da validação. A resposta geometry de build_compile identifica os componentes regenerados. Para entregar uma cidade com paleta específica, use palette_resolve na revisão de cada filho. Exporte o pai com district_export e o mesmo destino. O pacote é local e não altera o servidor. Mantenha separadas as provas de geometria, caminhadas e notas de pessoas.
