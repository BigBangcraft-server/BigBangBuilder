[Início](../../README.pt-BR.md) · [English](../en/setup.md)

# Primeiros passos no Linux

Se você quer apenas as construções, vá direto à [**galeria**](gallery.md). Este repositório de documentação traz guias, imagens de referência e schematics. Para recriar um projeto, use uma instalação separada do BigBangBuilder 1.0.0-rc1. O motor, o cliente Minecraft, o servidor e os mundos de teste privados ficam fora deste repositório.

## Requisitos por tarefa

| Tarefa | O que usar |
| --- | --- |
| Consultar imagens e plantas | Qualquer navegador |
| Colar um schematic | Mundo Java e editor de schematics compatível |
| Recriar pelo MCP | Testado no Ubuntu 24.04.5 LTS x86-64, Python 3.12, venv, bubblewrap com namespaces de usuário e JAR local do cliente 1.21.1 |
| Compilar o núcleo a partir do código-fonte | C++17, OpenMP, Make |
| Testar em jogo | Fabric 1.21.1 com Java 21 e Fabric API, ou Paper 26.3 com Java 25. O laboratório também exige um cliente compatível. |

## 1 · Instalar a candidata local

Se o BigBangBuilder já está instalado, siga para a etapa 2. Estes comandos usam o instalador Linux offline preparado com a RC. Execute na pasta que contém o instalador de confiança e seu arquivo de verificação. Ajuste o caminho do catálogo.

```bash
app=BigBangBuilder-1.0.0-rc1-linux-x64-offline.pyz
prefix="$HOME/BigBangBuilder-Linux"
jar="$HOME/Documents/curseforge/minecraft/Install/versions/1.21.1/1.21.1.jar"
sha256sum -c BigBangBuilder-1.0.0-rc1-linux-x64-offline.sha256
python3.12 -I "$app" verificar
python3.12 -I "$app" instalar --prefix "$prefix" --jar "$jar"
python3.12 -I "$app" diagnostico --prefix "$prefix" --jar "$jar"
```

O instalador offline inclui 32 pacotes Python. Mantenha o JAR do cliente acessível para consultar os blocos e as texturas. A paleta do Paper é resolvida no destino. Confira se o ambiente, o núcleo de blocos, o renderizador e o catálogo foram detectados. A disponibilidade do isolamento ainda precisa ser confirmada com um teste de execução.

## 2 · Gerar perfis

```bash
profiles="$prefix/profiles"
python3.12 -I "$app" perfis --prefix "$prefix" --jar "$jar" --saida "$profiles"
```

Use uma pasta de saída nova. Em uma instalação existente com apenas o `bbbctl.py`, o comando equivalente para um único perfil é

```bash
python3.12 /path/to/bbbctl.py --prefix "$prefix" setup generic --jar "$jar" --output /path/to/new-generic.json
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

Se a RC não estiver disponível para você, comece pela galeria. O instalador citado aqui é um artefato local de teste e não está anexado ao repositório público.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
