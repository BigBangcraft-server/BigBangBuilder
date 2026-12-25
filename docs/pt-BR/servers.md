[Início](../../README.pt-BR.md) · [English](../en/servers.md)

# Servidores locais e terreno

Somente o operador cadastra um destino. A RC usa uma pasta privada na mesma máquina para as mensagens entre o Builder e a ponte. Separe essa pasta das políticas, dos mundos e dos projetos. Faça a primeira implantação em uma cópia isolada com backup.

| Destino | Ambiente | Ponte e política do servidor |
| --- | --- | --- |
| Fabric 1.21.1 | Java 21 + Fabric API | `mods/bigbangbuilder-1.0.0-rc1.dim1.jar` · `config/bigbangbuilder.json` |
| Paper 26.3 | Java 25 · build testada 277 | `plugins/bigbangbuilder-paper-1.0.0-rc1.jar` · `plugins/BigBangBuilder/policy.json` |

Jogadores comuns não precisam do inspetor do Builder. Os clientes de Studio e laboratório devem ficar em instalações dedicadas. Nunca habilite os privilégios do Studio em um servidor compartilhado. A configuração abaixo é destinada a operadores que já possuem a ponte correspondente.

## Conectar um lote de testes

Use uma pasta privada com modo `0700` em um sistema de arquivos local compatível, acessível pelo servidor e pelo Builder. Passe `-Dbbb.dir=/srv/bbb/plot` à JVM do servidor. Crie `destinations.json` na pasta pai de `BBB_HOME`. O apelido será `plot`. A identificação do servidor deve coincidir nos dois arquivos.

```json
{
  "plot": {"mode":"paper","server":"test-plot","folder":"/srv/bbb/plot"}
}
```

Os exemplos desta seção usam Paper. Em um servidor Fabric dedicado, use o modo `fabric` e inclua `"dimension":"minecraft:overworld"` no destino e em **cada** região. Para os demais mundos use `minecraft:the_nether` ou `minecraft:the_end`, com um destino por dimensão. Informe coordenadas absolutas. No Fabric prevalece `deny`, seguido de `inspect` (somente leitura), `review` e `auto`. Atualize cliente e ponte juntos e refaça prévias e aprovações de lote.

A política mínima abaixo atende ao exercício do portão e aceita poucos materiais de propósito. O Centro completo precisaria de uma paleta própria revisada.

```json
{
  "server": "test-plot",
  "regions": [
    {"min":[0,60,0],"max":[63,130,63],"mode":"review"},
    {"min":[40,60,40],"max":[49,130,49],"mode":"deny"}
  ],
  "allowBlocks":["minecraft:stone","minecraft:bricks","minecraft:dark_oak_planks","minecraft:dirt","minecraft:grass_block"],
  "approved":[]
}
```

As regiões incluem os limites. Uma proibição prevalece sobre revisão, e revisão prevalece sobre aplicação automática. A ponte recusa edições fora das regiões configuradas. Reserve margem para os seis blocos vizinhos. Confira o material existente e o substituto. A escrita normal protege fluidos e entidades de bloco. Mantenha os chunks carregados.

## Adaptar a construção à encosta

1. Em um lote autorizado do mundo principal, fique em um canto e execute `/bbb pos1`. Vá ao canto oposto, execute `/bbb pos2` e depois `/bbb terreno salvar plot`. Inclua a fundação e toda a altura do telhado.
2. Passe a chave retornada a `selection_get`. Use os cantos inclusivos em `terrain_capture`. Cada captura aceita até 1.048.576 células. Procure água, vegetação, colunas protegidas e vazios em `terrain_page`. Uma célula desconhecida não equivale a ar.
3. Use `site_compare` com as dimensões em X e Z. Teste várias posições `(x,z,rotação)` em passos de 90°. As posições indicam o canto mínimo da planta. Converta para a âncora usando o deslocamento do projeto e confira a orientação real antes da adaptação.
4. Adapte uma revisão compilada ainda sem ajuste de terreno usando `site_adapt`. Defina `cut`, `fill`, `support` e `budget`. Os valores iniciais proíbem corte e aterro. Recompile, inspecione as fundações e repita a verificação de geometria.

![Valdória · acesso ao piso](../images/city-corner.png)

## Revisar, aplicar e recuperar

| Etapa | Ação e evidência |
| --- | --- |
| Leitura | Confira `world_capabilities`, examine `world_snapshot` e consulte `block_registry`. Um observador nunca pode aplicar uma construção. |
| Materiais | Execute `palette_resolve` e percorra `variant_changes`. Resolva estados pendentes antes de exportar. |
| Laboratório | Use `lab_validate` somente em um laboratório cadastrado. Confira `lab_result`, `lab_walk` e `lab_capture`. Teste o mesmo arquivo que será aplicado. |
| Prévia | Use `world_preview` com destino e âncora exatos. Em atualizações, informe o recibo anterior em `baseline`. Examine cada conflito. |
| Aplicação | Somente após autorização, passe a prévia exata a `world_apply`. Cada lote contém até 1.024 posições. A operação pode parar entre lotes. |
| Retomada | Consulte `deployment_status` antes de repetir. Reconcilie divergências parciais e preserve edições manuais. Repita a prévia inalterada apenas quando apropriado. |
| Reversão | Passe um recibo a `world_revert`. Confira e autorize separadamente a prévia resultante. Somente as posições compatíveis podem ser restauradas com segurança. |

A revisão do projeto e a do servidor são separadas. Em modo de revisão do projeto, o operador aprova o identificador da prévia em `policies/PROJETO.json`, ao lado de `destinations.json`. Nas regiões do servidor sob revisão, o operador aprova os hashes exatos dos lotes na política do servidor. Remova-os após o uso. Mudanças de escopo exigem nova prévia. O sistema compara estados e não identifica quem trocou um bloco por outro idêntico.

---

[Instalação](setup.md) · [Oficina](workshop.md) · [Galeria](gallery.md) · [Valdória](city.md) · [Servidores](servers.md) · [MCP](mcp.md) · [Verificação](checks.md)
