# Timelapse ao vivo com AutoDoc

Instale o mod cliente do AutoDoc para Fabric 1.21.1 no perfil de gravação.
Para o Studio padrão, instale o JAR em `bridge/run/mods/` antes de iniciar o Studio.
Use um cliente no mundo alvo, próximo da obra e com os chunks carregados.
O AutoDoc e o BigBangBuilder devem rodar com o mesmo usuário local.
Deixe o FFmpeg disponível para o jogo e o `ffprobe` para o MCP.
O MCP usa `autodoc` no PATH ou o executável indicado por `BBB_AUTODOC`.

1. Consulte `autodoc game clients` ou `game_clients` no AutoDoc para obter o ID do cliente.
2. No Studio, chame `timelapse_record` com projeto, revisão compilada, ID do cliente,
   `anchor` e `camera`. A câmera usa `[x, y, z, yaw, pitch]` em coordenadas absolutas.
   Escolha uma área livre. A montagem para se encontrar blocos conflitantes.
3. Em um servidor Fabric de teste, adicione `capture_server` ao destino cadastrado
   em `destinations.json`, com o endereço exato mostrado pelo cliente AutoDoc.
   Gere `timelapse_preview` e confira a prévia com o fluxo normal de aprovação.
   Chame `timelapse_record` com o identificador autorizado em `preview`,
   a revisão, a câmera e o ID do cliente. A âncora já faz parte da prévia.

O resultado informa o caminho do MP4, o estado da montagem e o diário de lotes.
Um vídeo devolvido com status incompleto pode conter apenas parte da montagem.
Em caso de interrupção, confira o diário e a área aplicada antes de retomar.

## Ritmo e verificação

O MCP grava a 24 FPS. O parâmetro `interval` controla a espera entre lotes em
segundos e aceita valores de 0,1 a 5. O padrão é 0,25. Em servidor, a prévia
aceita `batch_limit` para limitar o tamanho dos lotes. O padrão é 24 blocos.
O tamanho e a ordem dos lotes fazem parte da prévia autorizada.

No ensaio com a mesma revisão, os registros confirmaram 111 blocos no Studio
e no servidor Fabric 1.21.1. A inspeção dos dois MP4s mostrou o terreno vazio,
a base, a estrutura parcial e a obra pronta. O servidor de teste acionou o
watchdog após salvar a gravação. O ensaio deixa em aberto a estabilidade do
servidor após a captura.
