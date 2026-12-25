# Construção em outra instalação local

Instalação opcional. O pacote local não matricula servidores nem solicita acesso de administrador. Comece em uma cópia de testes. O Studio local não precisa desta configuração.

## Fabric 1.0.0-rc1.dim1

A instalação Fabric dedicada exige `dimension` no destino e em cada região, inclusive no Overworld. Identificadores aceitos são `minecraft:overworld`, `minecraft:the_nether` e `minecraft:the_end`. Use um destino por dimensão. Se a dimensão não existir ou não tiver regiões, o pedido falha. Coordenadas são absolutas e não há conversão de escala no Nether. As seleções do jogador são independentes em cada dimensão.

Atualize os dois lados juntos e recrie as prévias e autorizações Fabric. A resposta cap contém `scopedBatch=true`. Cada aprovação é o SHA-256 de `bbb-dim-v1\n<servidor>\n<dimensão>\n` seguido dos campos do lote, um por linha com LF final, todos em UTF-8. As autorizações anteriores não servem para a nova ponte. Preserve os diários da versão anterior para consulta. Paper continua com o contrato anterior.

O modo `inspect` permite leitura e verificação de vizinhança, nunca gravação. Restrinja a área de gravação ao lote em `review` e às seis faces do contorno em `inspect`. Sobreposições usam a ordem deny, inspect, review, auto. As regras de região não substituem a conferência independente de claims, portais, construções existentes, entidades e terreno. Um lote com conflitos não deve ser aplicado. O histórico registra a dimensão. `world_revert` gera uma nova prévia, sujeita a autorização independente. A aplicação por vários lotes não é atômica.

## Transporte

A ponte usa arquivos JSON com nomes exclusivos, prazo de validade e movimentação atômica em uma pasta privada, sem porta pública. O processo do Codex e a instalação conectada precisam compartilhar essa pasta na mesma máquina Linux, com renomeação atômica. Separe pastas por servidor e por cliente. Use permissões restritas. Quem escreve na pasta pode solicitar todas as operações permitidas pela política. Mantenha a política sob controle do administrador, fora dessa pasta. A ponte não oferece autenticação para redes públicas.

Exemplo para `local/destinations.json` ao lado de projects. Substitua os nomes e caminhos conforme o ambiente autorizado.

```json
{
  "obra": {"server":"teste-obra","folder":"/srv/privado/obra","mode":"fabric","dimension":"minecraft:overworld"},
  "visita": {"server":"127.0.0.1:25565","folder":"/srv/privado/visita","mode":"observe","dimension":"minecraft:overworld"}
}
```

## Módulo do servidor

Instale o JAR remapeado de bridge/build/libs no servidor Fabric Java 1.21.1 com Fabric API e Java 21. Clientes dos jogadores não precisam instalar o módulo nesse modo. Use `-Dbbb.dir=/srv/privado/obra` na JVM. Nunca habilite bbb.studio. Crie a pasta e o arquivo do servidor `config/bigbangbuilder.json`. Exemplo de laboratório com regiões inclusivas e lista de materiais deliberadamente limitada.

```json
{
  "server":"teste-obra",
  "regions":[
    {"dimension":"minecraft:overworld","min":[0,60,0],"max":[63,150,63],"mode":"review"},
    {"dimension":"minecraft:overworld","min":[20,60,20],"max":[24,150,24],"mode":"deny"},
    {"dimension":"minecraft:overworld","min":[80,60,0],"max":[120,150,63],"mode":"auto"}
  ],
  "allowBlocks":["minecraft:stone","minecraft:stone_bricks","minecraft:grass_block","minecraft:dirt","minecraft:oak_planks"],
  "approved":[]
}
```

Somente chunks carregados na dimensão explícita. Sem região válida, a operação é recusada. Em sobreposições prevalece deny, depois inspect, review e por fim auto. O servidor verifica também os seis vizinhos. Reserve margem interna e inclua materiais existentes permitidos. Entidades de bloco e fluidos são recusados na edição. Evite blocos com gravidade, mecanismos e efeitos indiretos. As verificações não substituem os sistemas de proteção de outros mods. Não há integração com economia ou gameplay.

## Observador alternativo

Sem módulo no servidor, instale o mesmo JAR em um cliente Fabric próprio autorizado com Fabric API e inicie-o com `-Dbbb.observe=true -Dbbb.dir=/srv/privado/visita`. Conecte o cliente ao destino cadastrado. O endereço deve coincidir com o do cliente. O observador lê apenas chunks carregados e captura a tela do jogo, que pode incluir HUD e chat. Use um perfil dedicado, sem informações privadas. A câmera fica sob controle do operador. A escrita, os comandos e o movimento automatizado não estão disponíveis nesse modo.

## Operação e recuperação

1. Consulte world_capabilities e world_snapshot. Defina cada lote autônomo como projeto independente. Faça a inspeção completa local e aplique a política da revisão indicada em LOCAL.md.
2. Use world_preview com a âncora e, em atualizações, a chave do recibo anterior. Leia o arquivo da prévia. Mudanças alheias divergentes bloqueiam o lote. Coincidências preexistentes permanecem protegidas. Reprojete ao redor do conflito e prossiga nas outras áreas. O sistema conserva estados observados e não consegue identificar uma troca por um bloco rigorosamente idêntico.
3. Em review, o responsável confere as coordenadas, os estados e os hashes de lote devolvidos em approvals. Somente ele inclui no campo approved os SHA-256 exatos autorizados. Retire-os depois do uso. São permissões reutilizáveis enquanto permanecerem na política. O perfil auto dispensa a lista de hashes dentro de suas regiões. A autorização da tarefa continua valendo somente dentro do escopo concedido.
4. Aplique o identificador exato com world_apply. A verificação prévia passa por todos os lotes de até 1.024 posições. O servidor confere novamente os estados imediatamente antes das alterações. A aplicação completa não é atômica. Em caso de falha confira `config/bigbangbuilder-history.jsonl`, a pasta history local e o mundo. Uma linha do log indica tentativa. O recibo vem após a releitura.
5. Para retomar use a mesma prévia. Lotes confirmados são comparados e pulados. Se o lote sem recibo já corresponder integralmente ao estado solicitado, o núcleo o preserva sem tomar posse. Uma divergência parcial exige nova comparação. Nunca reenvie alterações às cegas. Para desfazer, world_revert gera uma segunda prévia apenas para posições confirmadas que permanecem iguais. Revise a lista protected e submeta o novo hash a world_apply. Verifique as rotas novamente. Faça backup antes de habilitar qualquer publicação.
