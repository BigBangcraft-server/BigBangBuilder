---
name: bigbangbuilder
description: Projetar obras, editar plantas por texto e conferir trajetos em instalações locais do Paper e do Fabric através do MCP BigBangBuilder.
---

Use as ferramentas do servidor MCP bigbangbuilder. Consulte builder_capabilities, project_open e project_status. As revisões e as evidências da obra são compartilhadas. Planejamento e tarefas pertencem a cada cliente.

1. Confirme destino, versão, permissões, terreno e limites com world_capabilities e terrain_inspect. Trabalhe apenas com destinos locais autorizados.
2. Consulte project_page por componente e spatial_section por altura. Verifique orientação, entrada, lotes, quartos, rotas e volumes livres. Defina a planta com brief_set ou city_plan. Prefira component_edit e depois block_patch para detalhes. Informe parent e chave única estável por ação.
3. Compile com build_compile. Localize defeitos com check_geometry e spatial_conflicts. Compare revisões e corrija os componentes afetados. Resolva a variante com palette_resolve e confira variant_changes. Um estado ausente nunca deve ser convertido em ar por conveniência.
4. Em destinos de laboratório explícitos, use job_submit com action lab e consulte job_status. Leia lab_result, repita os percursos problemáticos e confira os blocos após reiniciar. Imagens são opcionais. Declare as avaliações que realizou de fato.
5. Entregue a variante por schem_export. Só publique em destinos e regiões autorizados com world_preview e world_apply. Uma prévia pendente exige intervenção do operador. Nunca edite políticas. Para desfazer, world_revert gera outra prévia. Preserve alterações de terceiros e siga nas áreas independentes.

## BigBangBuilder 1.0

Descubra as ferramentas de cada sessão com builder_capabilities. Projetos compartilhados usam project_resume e filas privadas. Registre interpretações e hipóteses em reference_annotate. Crie propostas via script_register ou proposal_generate com o SDK isolado, use design_validate e escolha com proposal_select. Passe source como texto. Exemplos em examples/centro.py e examples/district.py. Só o cliente conectado interpreta imagens. Consulte docs/1.0/GUIDE-pt.md para parâmetros e escopo.

Após build_compile, use render_views com level=1 e 2. Compare vistas equivalentes, confira interiores e cortes. Use parameter_edit para regenerar scripts e preserve as correções manuais. Consulte selection_get e terrain_capture apenas para terrenos autorizados. site_adapt prepara uma nova revisão. Para cidades use district_plan, job_submit com ação districts e district_page. Use quality_report para separar a avaliação do usuário da estimativa da IA. Confirme o destino, a variante, os trajetos e os limites da política antes de qualquer escrita.
