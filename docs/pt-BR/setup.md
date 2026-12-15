[Início](../../README.pt-BR.md) · [English](../en/setup.md)

# Primeiros passos no Linux

O repositório inclui o motor, os adaptadores Java e os geradores das construções. Para baixar apenas os arquivos prontos, visite a [**galeria**](gallery.md). Forneça sua própria instalação do jogo para compilar os exemplos.

## Requisitos por tarefa

| Tarefa | O que usar |
| --- | --- |
| Consultar imagens e plantas | Qualquer navegador |
| Colar um schematic | Mundo Java e editor de schematics compatível |
| Recriar pelo MCP | Testado no Ubuntu 24.04.5 LTS x86-64, Python 3.12, venv, bubblewrap com namespaces de usuário e JAR local do cliente 1.21.1 |
| Compilar o núcleo a partir do código-fonte | C++17, OpenMP, Make |
| Testar em jogo | Fabric 1.21.1 com Java 21 e Fabric API, ou Paper 26.3 com Java 25. O laboratório também exige um cliente compatível. |

## 1 · Compilar a partir do código-fonte

Instale Git, Python 3.12 com venv, Make, g++, OpenMP, bubblewrap e libseccomp. A geração procedural usa o Python do sistema e precisa de namespaces de usuário. Ajuste `BBB_JAR` para o caminho absoluto do cliente vanilla 1.21.1 antes de rodar os testes. Execute os comandos na mesma sessão do terminal.

```bash
git clone https://github.com/BigBangcraft-server/BigBangBuilder.git
cd BigBangBuilder
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt pytest
export BBB_JAR="$HOME/Documents/curseforge/minecraft/Install/versions/1.21.1/1.21.1.jar"
test -r "$BBB_JAR" && make test test-contract
```

O Make compila `build/voxel` e `build/view`, executa o pytest e testa três clientes MCP locais. Confira o resumo de testes e o relatório JSON com as 78 ferramentas. Se o isolamento falhar, confira a política de namespaces do sistema antes de executar geradores.

## 2 · Gerar os perfis locais

Use uma pasta nova para os perfis. O comando grava arquivos em `local/profiles` e preserva as configurações dos clientes. Gere os perfis novamente caso mova o repositório.

```bash
mkdir -p local/profiles
for client in codex claude generic
do
  ext=json
  if [ "$client" = codex ]; then ext=toml; fi
  .venv/bin/python bbbctl.py --prefix "$PWD/local" setup "$client" --jar "$BBB_JAR" --output "$PWD/local/profiles/$client.$ext"
done
```


| Cliente | Perfil | Como conectar |
| --- | --- | --- |
| Codex | `codex.toml` | Incorpore a tabela `mcp_servers.bigbangbuilder` e o ambiente na configuração ativa. Confira com `codex mcp get bigbangbuilder`. |
| Claude Code | `claude.json` | Registre a entrada `mcpServers.bigbangbuilder` no projeto desejado. Confira com `claude mcp get bigbangbuilder`. |
| Outros clientes MCP | `generic.json` | Use stdio com os valores exatos de `command`, `args` e `env`. |

Preserve as outras entradas e reinicie a sessão do cliente. Mantenha `BBB_HOME` idêntico se os clientes compartilharem projetos. Atribua um `BBB_CLIENT` estável e diferente a cada cliente. Use caminhos absolutos. Os perfis iniciam processos, então confira o conteúdo antes de importar e mantenha seus perfis pessoais fora do Git.

## 3 · Confirmar a instalação

Abra uma conversa nova e peça ao cliente para executar este teste.

> Use BigBangBuilder. Abra um projeto vazio chamado GateDemo. Consulte builder_capabilities, informe a versão, o catálogo e a disponibilidade do SDK. Faça o exemplo declarativo do portão na oficina, compile a revisão e leia o arquivo resultante. Trabalhe offline.

O teste completo está na [oficina](workshop.md). O arquivo do Centro criado na validação interna está disponível diretamente como [schematic base](../../showcase/base/center.schem). Para baixar as construções prontas não é preciso ter a RC instalada.

## 4 · Recriar o Centro Pokémon

O [script de reprodução](../../showcase/rebuild.py) inicia o processo definido no perfil. Use apenas o JSON local que acabou de conferir. Ele abre um projeto novo, valida os trajetos, compila, lê o schematic e renderiza duas vistas. Funciona sem conectar a um mundo.

```bash
.venv/bin/python -I showcase/rebuild.py "$PWD/local/profiles/generic.json" center
```

Para o Centro, confira `9791` blocos e `"matches": true`. Troque `center` por `castle`, `village`, `house` ou `ridge` para testar os outros geradores. O resultado informa o caminho do arquivo. A comparação usa SHA-256 contra a coluna Base da galeria. As versões convertidas para um servidor podem ter hashes diferentes.

## 5 · Compilar os adaptadores opcionais

- `make fabric` usa o JDK 21 em `BBB_JAVA21` e gera o mod em `bridge/build/libs/`.
- `make paper` usa o JDK 25 em `BBB_JAVA25` e gera o plugin em `paper/build/libs/`.
- `make studio` compila o inspetor de teste em `studio/build/inspector.jar`. Defina `BBB_INSTALL` como a raiz da instalação local com `versions/26.3`, `assets` e `libraries`.
- `make dist` reúne os testes e as três compilações e grava o ZIP da candidata e os checksums em `dist/`.

O Gradle pode baixar dependências no primeiro uso. Consulte [servidores](servers.md) antes de conectar um mundo. O repositório mantém também scripts de pesquisa e aceitação que dependem de mundos privados e arquivos históricos da RC. Os hashes desses ensaios correspondem aos pacotes originais. Use a seção 4 para reproduzir a galeria em uma instalação nova.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
