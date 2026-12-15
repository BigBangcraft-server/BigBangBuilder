[Início](../../README.pt-BR.md) · [English](../en/checks.md)

# Verificação e solução de problemas

Os exemplos vêm do BigBangBuilder 1.0.0-rc1 no Ubuntu 24.04.5 LTS x86-64. Os dados abaixo resumem testes locais de 15 de dezembro de 2026. Eles descrevem construções, clientes e mundos específicos. O desempenho pode variar em outras máquinas.

## Conferir o download

Baixe o repositório como ZIP ou clone-o. Execute na raiz extraída, no Linux.

```bash
cd showcase
sha256sum -c SHA256SUMS
unzip -t fabric/valdoria-r3.zip
unzip -t paper/valdoria-r3.zip
```

Cada entrada deve retornar `OK` e os dois arquivos devem passar. Também é possível comparar o hash de um único arquivo com o [**índice das construções**](../../showcase/index.json). Os manifestos da cidade registram o hash do schematic de cada região após a extração. As exportações base, Fabric e Paper podem ter bytes diferentes. Compare sempre com a coluna e o arquivo corretos.

## O que os testes cobriram

| Escopo | Resultado observado |
| --- | --- |
| Instalação Linux | Instalação limpa offline, 32 dependências Python, 144 entradas do manifesto conferidas, pacote incorreto recusado, retorno à instalação anterior e preservação do projeto testados. |
| MCP | 78 ferramentas anunciadas. Codex CLI 0.174.0 e Claude Code 2.1.347 compartilharam um projeto de teste via stdio local com filas separadas. O teste dispensou chamadas a modelos. |
| Schematics base | Os cinco arquivos regenerados coincidiram com os SHA-256 originais. Os dois exemplos do portão também produziram 60 blocos ocupados cada. |
| Centro, revisão 5 | Seis caminhos por servidor. As 12 caminhadas passaram. Após reinício, cada mundo salvo correspondeu aos 9.791 blocos da própria variante. |
| Quatro estudos de arquitetura | 11 interiores mobiliados, 25 rotas identificadas por servidor e 50 caminhadas bem-sucedidas no total. |
| Valdória r3 | 64 setores por plataforma, 309 rotas geométricas, 112 divisas, 172 ambientes e oito caminhadas até os cantos por servidor. |
| Recuperação | 35 alterações manuais em uma cópia descartável permaneceram intactas. Os outros 29 setores foram verificados de forma independente. A reconciliação reproduziu o pacote original. |

Uma rota geométrica valida o modelo. Uma caminhada exige o cliente do jogo. A comparação com o mundo salvo verifica a persistência. A avaliação visual foi qualitativa, sem nota individual por obra.

## Problemas comuns

| Sintoma | O que conferir |
| --- | --- |
| Cliente sem ferramentas | Confira caminhos absolutos, ambiente virtual e stdio. Mantenha logs em stderr. Reinicie o cliente após mudar o cadastro. |
| `No verified isolation backend` | Confira bubblewrap e namespaces de usuário no Linux. Use o exemplo declarativo enquanto o isolamento estiver indisponível. Não execute um gerador desconhecido diretamente. |
| Blocos errados ou sem textura | Confira se `BBB_JAR` aponta para o cliente 1.21.1, examine catálogo e substituições da variante e gere outra vista. |
| Revisão recusada | Consulte `project_resume`, compare as alterações com a revisão pai mais recente e envie a edição revisada com outra chave. |
| `REGION_CONFLICT` | Guarde o setor alterado. Confira o projeto filho e seu recibo. Retome separadamente as regiões livres. |
| Construção suspensa ou enterrada | Confira o deslocamento do schematic e se o importador já o aplicou. Verifique o suporte na captura do terreno. |
| Prévia bloqueada | Confira destino, revisão, aprovações, vizinhos carregados e limites de material. Se o mundo mudou, compare os estados antes de gerar outra prévia. |

Ao relatar um erro, inclua versão da RC, sistema, ferramenta, catálogo de destino, resultado esperado, resultado obtido e exemplo mínimo. Remova nomes de usuário, caminhos locais, mensagens, dados de jogadores, tokens e informações privadas do servidor.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
