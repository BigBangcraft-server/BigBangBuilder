# BigBangBuilder 1.0.0-rc1

O aplicativo funciona pelo MCP. O Codex, Claude Code ou outro cliente compatível interpreta o pedido e as imagens. O motor local gera arquivos, mantém revisões e verifica a implantação. [Guia inglês](GUIDE.md) · [Compilação e laboratórios](../../LOCAL.md) · [Destinos e permissões](../../EXTERNAL.md)

## Instalação

Use Python 3.12 e o cliente local Minecraft 1.21.1 como catálogo. Defina BBB_JAR se o JAR estiver fora da localização padrão. No Linux, o SDK isolado requer bubblewrap, namespaces de usuário, Python 3 do sistema e libseccomp. Conserve o arquivo bbbctl.py em um caminho estável. Confira a origem e o resumo SHA-256 do ZIP.

```bash
python3.12 bbbctl.py install /caminho/pacote.zip --sha256 RESUMO_ESPERADO
python3.12 bbbctl.py doctor
python3.12 bbbctl.py setup codex
python3.12 bbbctl.py setup claude
python3.12 bbbctl.py setup generic
```

Para outro diretório, passe `--prefix CAMINHO` antes de cada comando. O instalador usa a fonte pip configurada. Para instalar offline, prepare as dependências em uma pasta e defina PIP_NO_INDEX=1 e PIP_FIND_LINKS com o caminho da pasta. Os comandos setup imprimem os perfis. Com `--output ARQUIVO` criam um arquivo novo. Preserve as outras configurações do cliente. Reinicie a sessão após registrar o MCP. Compartilhe BBB_HOME e use BBB_CLIENT diferente em cada cliente.

Feche as sessões antes de usar `update ARQUIVO --sha256 RESUMO` ou `rollback`. A atualização mantém a versão anterior e os projetos. O comando `uninstall` desativa a instalação e conserva os arquivos para recuperação. Retire o perfil do cliente separadamente. Ao compilar da fonte, use o executável bigbangbuilder.

## Fluxo de exemplo

1. Descubra as ferramentas com `builder_capabilities`. Abra um projeto novo com `project_open` ou retome com `project_resume`. Use a revisão pai exata e uma chave diferente por operação.
2. Cadastre apenas referências autorizadas. A IA registra as observações e as partes inferidas. Uma sessão sem visão deve declarar essa limitação.
3. Envie o conteúdo de `examples/centro.py` para `script_register` com parâmetros `{"tower":22,"courtyard":true}` e semente 0. O ambiente fornece scene, params, math e rng. Use `design_validate` e `proposal_select`. Evite executar geradores fora do ambiente isolado.
4. Execute `build_compile`, `check_geometry` e `render_views` nos níveis 1 e 2. O segundo aceita posição dos olhos, azimute, elevação, campo de visão e modo noturno. Use `inspect_pixel` na imagem original. Para mudar um parâmetro, use `parameter_edit`. Concilie correções manuais incompatíveis. Edições diretas em componentes desligam a regeneração automática para impedir perda das alterações.
5. Para o terreno, um operador pode marcar os cantos no mundo principal com `/bbb pos1`, `/bbb pos2` e `/bbb terreno salvar centro`. Consulte a chave devolvida com `selection_get` ou informe os dois cantos diretamente. Leia com `terrain_capture`, analise `terrain_page`, compare posições com `site_compare` e use `site_adapt` com limites explícitos. Faça mudanças de geometria na revisão anterior à adaptação e adapte de novo.
6. Para uma cidade, crie outro projeto com `district_plan` e envie `job_submit` com ação `districts`, revisão do plano, argumentos vazios e chave estável. Consulte, cancele ou retome com `job_status`. Navegue com `district_page` e compile regiões isoladas com `region_compile`. Some a translação do manifesto à âncora antes de posicionar cada arquivo.
7. Use `package_export` para a base regional e `schem_export` para a variante validada. A máscara informa onde colocar, manter ou escavar. A colagem manual depende dos cuidados do operador. Confira os registros, percursos, aprovações e hashes antes de aplicar. Desfazer também requer nova prévia.

## Limites do candidato

O ambiente ensaiado é Linux x86-64. A ponte local depende das verificações Linux de máquina e sistema de arquivos. Os outros sistemas precisam de validação própria. O renderizador detalhado aproxima luz, transparência, correntes e lanternas. Ele usa os recursos da base local. BBB_RESOURCE_PACKS aceita pacotes ZIP locais separados pelo delimitador do sistema. Reinicie a sessão após trocar recursos. A captura real é a referência visual para o destino.

Use `make test test-contract` para os testes, `make paper fabric studio` para os artefatos Java e `make dist` para empacotar localmente.

## Edição de regiões e estudos

Em um novo projeto de cidade, use `region_compile` para obter o nome e a revisão do projeto filho. Edite o filho, confira a geometria e execute `region_update` no pai com a revisão original do plano, as coordenadas i e j, a nova revisão do filho e uma chave única. O motor exige as dimensões da região, vias livres e conexões nas quatro bordas. Execute novamente a tarefa `districts` na nova revisão. As cópias já entregues permanecem intactas. Para planos com mais de 128 regiões por eixo, compile regiões avulsas. O ZIP e o mapa globais têm orçamento próprio.

Use `examples/studies.py` com semente 42 e parâmetro `style` igual a `castle`, `village`, `house` ou `ridge`. Em `castle`, o parâmetro `height` controla a altura das torres. As rotas calculadas são uma triagem de geometria. Registre as caminhadas reais e a avaliação humana separadamente.

## Pacotes e recursos por sistema

| Pacote | Ensaio local | Limite atual |
|---|---|---|
| ZIP principal para Linux x86-64 | Instalação, MCP, SDK, render e jogos | Acesso ao jogo só com ponte local autorizada |
| linux-arm64 | Geometria e duas câmeras em QEMU | Instalação e jogo em máquina ARM pendentes |
| windows-x64 | Geometria, instalação, três perfis MCP e duas vistas em Wine 11 | Verificação nativa no Windows pendente |
| macos-arm64 e macos-x64 | Compilação cruzada e inspeção Mach-O | Execução em Mac pendente |
| Contêiner Linux x86-64 | MCP declarativo por stdio, render e exportação | Sem ponte e sem execução de scripts |

Use o ZIP correspondente à arquitetura. No Windows, substitua `python3.12` por `py -3.12`. O instalador aceita o pacote de outra plataforma se conseguir recompilar os binários com CMake e o compilador local. Confira `builder_capabilities.runtime` após reiniciar o cliente. O instalador oferece `uninstall` para desativar a instalação e preservar as versões e projetos.

### Isolamento opcional do SDK

Em ambiente com Docker Linux local, execute `python tools/container.py sdk`. Configure `BBB_SDK_IMAGE` no processo MCP com o ID sha256 completo da imagem local que acabou de produzir. Reconstrua a imagem se os arquivos do SDK mudarem. O motor rejeita um endpoint TCP, uma etiqueta móvel ou uma imagem com a impressão do SDK divergente. A seleção usa somente imagens locais durante a execução. A montagem da imagem pode precisar obter a base fixada no Dockerfile.

Para o serviço sem janela, prepare as dependências em uma pasta privada usando `python -m pip wheel -r requirements.txt -c constraints.txt -w local/wheels` no Linux. Execute `python tools/container.py service --wheels local/wheels` e verifique com `python tools/headless_contract.py ID_COMPLETO`. O ensaio usa arquivos temporários, o JAR local em leitura e nenhuma conexão de rede. Não forneça o socket Docker ao contêiner.

### Entrega e revisão

- `build_compile` relata componentes gerados, reutilizados e setores invalidados em `geometry`. O motor reproduz na ordem original inclusive as escritas de ar. Partes importadas e sequências com mais de 100 mil escritas são geradas novamente. Um índice antigo ou danificado provoca reconstrução. Rode `PYTHONPATH=. python tools/geometry_contract.py` para comparar uma torre editada com a geração integral.
- Depois de compilar o plano, use `district_page` e resolva a paleta com `palette_resolve` na revisão exata de cada filho. Chame `district_export` com o nome do mesmo destino, projeto pai e revisão. Essa etapa trabalha offline. Exige um resultado único por filho, sem pendências e com um catálogo comum. O ZIP traz a origem, a translação de cada parte, estados, substituições e componentes. A montagem deve ignorar o ar com máscara de preservação. Confira o local antes de qualquer colagem.
- Para uma comparação visual, `python tools/blind_study.py chave.json --form avaliacao.html` usa os conjuntos privados studies2 e studies3. Invoque com Python e guarde a chave separada. Depois de receber notas reais, use `python tools/blind_study.py chave.json --answers respostas.json`. A opção `--estimates arquivo.json` recebe um mapa de SHA-256 de imagem para estimativa previamente registrada. Sem estimativas, a concordância fica pendente.

### Revalidar a prévia

Uma prévia nova inclui o identificador da pasta local, a dimensão, o modo do projeto, as regiões e o recibo anterior, quando informado. Gere outra prévia se esses dados mudarem ou se ela tiver sido criada por uma versão anterior sem o vínculo. A mudança da lista de aprovações do operador pode liberar a mesma prévia. Alterar as regras da região exige uma nova. O motor também relê posições que já satisfaziam o projeto. Se o estado divergir antes da primeira escrita, preserve a edição, consulte `region_reconcile` e avance pelas áreas independentes. Mudanças durante a execução ainda podem interromper um lote posterior. Confira o diário antes de retomar.


## Como conferir um pacote local

Execute em uma cópia extraída de confiança, com o ZIP correspondente à máquina e seu SHA-256 previamente conferido.

```sh
python tools/install_contract.py --archive PACOTE.zip --sha256 HASH --jar CAMINHO/1.21.1.jar
```

O teste usa uma pasta temporária. Instala a mesma RC duas vezes, recusa um resumo incorreto, restaura a primeira cópia e verifica três perfis MCP por stdio. Confere a fila privada, a rejeição de uma revisão antiga, o schematic e duas imagens de 128 × 128. Ao final, desativa o serviço e verifica se o projeto sobreviveu. Sem `--jar`, usa um catálogo sintético e apenas a prévia de nível 1. O comando não inicia o jogo nem altera as configurações dos aplicativos. A instalação usa o pip e admite `PIP_NO_INDEX=1` com `PIP_FIND_LINKS` apontando para as dependências locais da plataforma.

## Seleção de blocos por imagem

Em `inspect_pixel`, use o identificador devolvido por `render_views` e as coordenadas do pixel a partir do canto superior esquerdo. Para uma captura recortada, passe `crop=[esquerda, topo, largura, altura]` em pixels originais. Se a exibição mudou de escala, passe também `display=[largura, altura]` com as dimensões atuais da área visível, excluindo margens. Por exemplo, o pixel (16, 16) do recorte [48, 48, 32, 32] sem redimensionamento corresponde a (64, 64).

O raio central identifica a face externa, o bloco, o componente, os ambientes declarados e sua posição na hierarquia. No nível 2, a primeira superfície continua selecionável mesmo com vidro. `behind` identifica a próxima superfície opaca, o fundo ou o limite de quatro camadas transparentes. O nível 1 trata os volumes como opacos. A leitura usa a cena base, com os cortes aplicados, e valida a revisão, os recursos, o schematic, a imagem, a máscara e o mapa. Depois de atualizar o motor ou os recursos, gere outra vista. Fotos do jogo não contêm o mapa de profundidade offline.

## Retomar uma obra em outro cliente

Use `python bbbctl.py setup codex --jar "/caminho/1.21.1.jar"` ou troque `codex` por `claude` ou `generic`. O perfil registra o caminho absoluto do catálogo local. Se você já definiu `BBB_JAR` ao gerar o perfil, a opção é dispensável. Sem ambos, vale o local padrão do processo. Guarde o perfil localmente, pois ele contém caminhos da máquina. Ao trocar o JAR de pasta, gere o perfil de novo. O teste inicial verifica a presença de estados de bloco e não identifica a versão do jogo.

1. Abra o projeto com `project_open` e consulte `project_resume`. Confira `revision` antes de editar. O campo `winner` preserva a revisão escolhida na avaliação de lançamento e pode estar vazio.
2. Use `next_action` como orientação. A sugestão indica uma ferramenta e pode indicar um foco ou motivo. Consulte a assinatura da ferramenta, inclua o projeto e a revisão e escolha uma chave nova quando necessário. Uma tarefa privada em curso tem prioridade de consulta. A sugestão não autoriza uma publicação.
3. Em uma construção, consulte `coverage_page` para revisar todos os impedimentos. Peças dependentes de uma peça bloqueada ficam fora da sugestão de inspeção. Na cidade, `regions` indica áreas compiladas, pendentes e o total. `blocked_count` conta os impedimentos atuais. A resposta detalha até 12. Use `district_page` para percorrer o restante.
4. A compilação visita as demais regiões mesmo com mais de 32 falhas. O progresso da última execução mantém as primeiras 32 mensagens. Uma divergência no schematic de uma região registrada produz `REGION_CONFLICT`. Preserve a edição em cópia separada e concilie a revisão do projeto filho antes de retomar. Corrigida a origem do impedimento, execute `region_compile` na área afetada e repita a compilação de distritos para fechar o ZIP. A fase `packaging` ainda não confirma conclusão.

### Teste local dos aplicativos

No Linux, use um ambiente com as dependências Python do projeto, bubblewrap e os executáveis de Codex e Claude Code disponíveis. Aponte o prefixo para uma instalação da mesma revisão do código.

```bash
python tools/host_contract.py --prefix "/caminho/instalacao" --jar "/caminho/1.21.1.jar"
```

O ensaio usa diretórios descartáveis, sem rede e sem enviar mensagens a modelos. O Codex cria a obra, registra um impedimento e testa uma edição desatualizada. O Claude Code usa eventos locais de configuração da sessão para chamar `project_open` e `project_resume` pelo MCP. O teste lê as respostas dos eventos nas duas revisões e compara a primeira com a consulta do SDK. O cliente textual edita a peça independente. Isso testa os aplicativos, sem medir a capacidade de decisão de um modelo. Consulte a [documentação dos eventos MCP do Claude Code](https://code.claude.com/docs/en/hooks#mcp-tool-hook-fields).

Em um projeto vazio, a revisão 0 indica que ainda é preciso criar a planta. Um impedimento registrado em peça, sala ou lote sem alteração pode aparecer com `inherited_from` após uma edição independente. A revisão citada guarda as vistas originais. Peças modificadas e suas dependentes voltam para inspeção. Vistas aprovadas, notas e permissões não são transferidas.

O ensaio de instalação confere o SHA-256 do ZIP, o inventário, os arquivos dos verificadores, a arquitetura e os executáveis após o retorno à instalação anterior. O campo `execution` informa o contexto declarado pelo operador em `BBB_TEST_HOST`, ou `unclassified` quando omitido. Ele não certifica execução nativa. Uma prova com `fixture` usa uma versão sintética. Uma prova com catálogo de teste usa nomes de blocos e não valida as texturas do Minecraft. Os cinco ambientes de CI compilam a partir do código. Para conferir a distribuição final, repita o ensaio com o arquivo ZIP correspondente.

### Retomada sem substituir edições

As regiões de uma revisão publicada são imutáveis. Em `districts/.receipts`, o motor guarda o manifesto local e os hashes do schematic, desenho, grafo e mapa de autoria. Uma região antiga com ZIP publicado é conferida contra o arquivo existente antes de receber o registro. Se faltar apenas `tile.json`, os quatro arquivos íntegros permitem recuperar esse índice. Preserve esses registros ao mover o projeto. Em uma região antiga sem ZIP ou registro, a primeira leitura só tem o hash anterior do schematic como referência, portanto revise os demais arquivos antes de migrar.

O armazenamento do projeto precisa permitir links físicos locais. A primeira escrita publica o arquivo sem substituir outro que tenha surgido durante a compilação. A retomada conserva o ZIP quando as entradas são equivalentes, mesmo que compressão e horários difiram. Se houver `REGION_CONFLICT`, conserve a alteração externa, compare com a última entrega verificada e incorpore a mudança desejada em uma nova revisão. Não remova comprovantes para forçar uma recompilação.
