# BigBangBuilder 1.0.0-rc1

O núcleo Linux usa Python 3.12, ambiente virtual, C++17 e OpenMP. Os laboratórios precisam de Xvfb, xauth, Mesa e dos clientes Minecraft já instalados. O núcleo usa o cliente vanilla 1.21.1 como catálogo de projeto. A variante usa o catálogo e a versão dos dados do servidor. Configure BBB_JAR para o JAR 1.21.1 e BBB_INSTALL para o diretório da instalação que contém versions, assets e libraries. O padrão é ~/Documents/curseforge/minecraft/Install.

## Compilar e instalar

Na raiz, crie o ambiente e compile. Os caminhos padrão dos JDKs no Linux são /usr/lib/jvm/java-21-openjdk-amd64 e /usr/lib/jvm/java-25-openjdk-amd64. Ajuste BBB_JAVA21 e BBB_JAVA25 se necessário.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt pytest
make test test-contract
make paper fabric studio
make dist
```

O wrapper em bridge compila os dois projetos Gradle. Para Paper 26.3 use o plugin bigbangbuilder-paper-1.0.0-rc1.jar de paper/build/libs em plugins, com Java 25. Para Fabric 1.21.1 use bigbangbuilder-1.0.0-rc1.dim1.jar de bridge/build/libs em mods, com Fabric API e Java 21. O inspector.jar é exclusivo do cliente de teste 26.3. Jogadores comuns não precisam dele. Os pacotes não incluem Minecraft, o servidor, mundos, contas ou bibliotecas do launcher.

## Conectar as IAs

Os clientes iniciam o executável bigbangbuilder por stdio. Configure o mesmo BBB_HOME e BBB_CLIENT distintos e estáveis. Sem BBB_CLIENT, a sessão MCP recebe uma identidade temporária. O isolamento da fila organiza os clientes do mesmo operador. Quem controla os arquivos locais pode alterar a configuração.

- Codex usa integrations/codex.toml e skill/SKILL.md. Também é possível registrar com `codex mcp add bigbangbuilder --env BBB_CLIENT=codex -- "$PWD/bigbangbuilder"`.
- Claude Code usa `claude mcp add --scope local -e BBB_CLIENT=claude -- bigbangbuilder "$PWD/bigbangbuilder"`. A skill opcional está em integrations/claude-code/bigbangbuilder.
- Outros clientes usam integrations/mcp.json com os caminhos absolutos corretos. Consulte builder_capabilities. Uma sessão aberta antes da atualização deve ser reiniciada para carregar as ferramentas novas.

O primeiro acesso migra a base SQLite e preserva pre-v2.sqlite. Feche os processos antigos antes da migração e mantenha uma cópia integral. Para recuperar a base anterior em outra pasta, execute `.venv/bin/python tools/restore.py local/projects/NOME /destino/NOVO`. Isso recupera os ativos e revisões do backup. Os recibos históricos permanecem no projeto original. O acesso da versão 0.2 à cópia restaurada inicia nova migração.

## Destinos e aprovação

Crie destinations.json no diretório pai de BBB_HOME. Mantenha cada pasta de mensagens privada com modo 0700, separada da política. O transporte verifica o identificador de inicialização Linux. Não há porta de controle. O Studio Paper usa um servidor de jogo em loopback. Observe só permite endereço de loopback. Pastas remotas e túneis ficam fora do escopo.

```json
{
  "paper-teste": {"mode":"lab","server":"paper-lab","folder":"/ABS/local/lab26/spool"},
  "fabric-teste": {"mode":"lab","server":"studio","folder":"/ABS/local/lab21/run/bbb"},
  "obra": {"mode":"paper","server":"obra","folder":"/ABS/privado/obra"}
}
```

Para um servidor de obras, configure -Dbbb.dir apontando para a pasta privada. A política vai em plugins/BigBangBuilder/policy.json no Paper ou config/bigbangbuilder.json no Fabric. Use o formato de regiões e allowBlocks em EXTERNAL.md. Respeite as margens, chunks carregados e vizinhança. A edição normal protege fluidos e entidades de bloco. Não habilite bbb.lab ou bbb.studio em servidores de obras.

O operador pode criar policies/NOME.json ao lado de destinations.json. O modo auto exige geometria e uma execução técnica aprovada com o mesmo arquivo de destino. O modo review adiciona a aprovação do identificador exato devolvido por world_preview. Sem arquivo, vale o modo legado de revisão visual. A política do servidor ainda pode negar ou exigir hashes por lote. A autorização da IA não substitui nenhuma dessas decisões.

```json
{"mode":"review","approved":[]}
```

Revise o manifesto, o lote, a região e a evidência. O operador inclui manualmente o identificador em approved. Mantenha os arquivos administrativos fora do alcance do cliente. Um novo destino, catálogo, lote ou projeto alterado exige nova prévia. world_revert cria outra prévia. Um lote incerto com estados misturados exige reconciliação. A publicação por lotes não é atômica.

## Laboratório Paper

Use uma pasta nova, o [Paper 26.3 build 277](https://papermc.io/downloads/paper) e uma cópia do eula.txt aceito pelo operador. A preparação verifica o SHA-256. O servidor de testes permite exclusivamente a conta Builder em loopback, com autenticação online desativada para o ensaio. Não exponha essa porta. Aguarde a mensagem Done e inicie o cliente em outro terminal.

```bash
.venv/bin/python tools/prepare_lab.py local/lab26 /caminho/paper.jar /caminho/eula.txt
tools/paper-lab.sh local/lab26
.venv/bin/python tools/studio26.py run local/lab26 25683
```

Para o Fabric, execute tools/fabric-lab.sh e aguarde a entrada de Builder. O mundo de testes integrado fica em local/lab21/run. O comando studio_start existente usa bridge/run. Não execute os dois no mesmo diretório. O cliente Paper usa movimento normal e capturas internas. O posicionamento inicial é permitido somente no laboratório especificado. Para encerrar, feche os clientes de teste e use stop no console Paper.

## Fluxo por texto e variantes

Use project_open e project_page. Informe o nome do componente ao consultar geometry. Para o Centro, consulte spatial_section entre [-4,0,4] e [4,2,4] ao longo de Y. O resultado ##.....## mostra cinco posições livres. Confira spatial_conflicts, altere com component_edit e use block_patch para acabamento. Confira revision_compare. Peças removidas ou estados incompatíveis produzem conflitos explícitos. O gerador hall recebe radius, depth, storey, frame, roof e block.

Consulte block_registry e palette_resolve para cada destino. materials.required impede substituição. materials.alternatives fornece listas ordenadas por identificador de bloco. materials.overrides associa uma peça a um mapa de estado base para estado desejado, inclusive de mods. Use nomes completos com namespace e todas as propriedades relevantes. O registro do servidor valida os estados. Mantenha equivalências funcionais nas regras manuais e confira rotas e colisões no jogo. A renderização offline usa a base visual 1.21.1. A captura do destino mostra o resultado da variante.

Use job_submit com action lab e argumentos destination, anchor e trial. Consulte job_status com a chave original. Cancelamento ocorre entre lotes e percursos. Use lab_result com trial e opcionalmente route. Depois de reiniciar, repita lab_validate com o mesmo trial e verify=true. O operador deve confirmar o reinício. Esse comando relê o mundo e não reinicia servidores. O teste requer volume livre. Separe lotes impedidos em projetos independentes para seguir sem substituir edições humanas.

## Reproduzir os ensaios

Os programas de tools usam PYTHONPATH=. e BBB_HOME apontando para uma cópia isolada. Os ensaios de aceitação esperam local/accept, uma cópia do CentroP03 na revisão 5 e laboratórios vazios. Os pacotes de código não trazem os projetos pessoais. Os arquivos compilados estão no pacote de evidências.

```bash
export PYTHONPATH=. BBB_HOME="$PWD/local/accept"
.venv/bin/python examples/prefeitura.py
.venv/bin/python examples/bairro.py
make test-integration
```

Para cada destino execute tools/corridor.py SPOOL DIRETORIO apply e confira a imagem. Após reiniciar use verify. Execute tools/lab_test.py SPOOL PROJETO ENSAIO X Y Z. Use centro21 em 30 70 0, centro26 em 0 70 0, Prefeitura21 e Prefeitura26 em -42 68 -26, Bairro21 e Bairro26 em -48 62 62. Use labs distintos para cada versão. A prova de interrupção usa tools/recovery_test.py SPOOL DIRETORIO interrupt antes de reiniciar e resume depois. Em seguida rode tools/verify_lab.py SPOOL fabric ou paper para verificar a persistência e importar com mcschematic. tools/load_lab.py SPOOL v2 mede a aplicação de uma cópia temporária do bairro e sua reversão. tools/policy_test.py testa uma política temporária no laboratório Paper.

make acceptance reúne as evidências existentes da máquina de homologação e falha se encontrá-las incompletas. O teste de contrato usa um cliente MCP de teste com três perfis e não chama outros modelos. A análise de desempenho é local, com um jogador. As amostras de MSPT refletem a média exposta por cada servidor. O pico de memória medido é do processo Python.

Para uma família de madeira de mod, materials.tones pode definir uma amostra RGB pela família, por exemplo `{"ebony":[48,30,21]}`. Os tons padrão são aproximações. A seleção conserva a forma e tenta o tom mais próximo entre as alternativas existentes. Uma família desconhecida sem tom nem regra explícita permanece pendente.

## Timelapse ao vivo com AutoDoc

Veja o [guia de timelapse](TIMELAPSE.md).
