**Como instalar:** baixa o `Instalar-Tradutor-de-Call.exe` aqui embaixo e roda. Ele não pede administrador e cria o atalho na Área de Trabalho. Na primeira abertura o programa baixa os modelos (uns 2 GB), e em PC com placa NVIDIA baixa também os arquivos da placa (mais 1,3 GB).

Se o Windows mostrar "O Windows protegeu o computador", clica em "Mais informações" e em "Executar assim mesmo". O aviso aparece porque o instalador não tem assinatura paga.

**Novo na 0.2.3:**
- Transcrição menos embolada: um detector de voz decide quando a pessoa parou de falar, e a frase fecha na pausa de verdade. Barulho, música e teclado não seguram mais a frase aberta.
- Corrige frases grudadas: quando a transcrição atrasava um pouco, a pausa entre duas frases passava batida e elas saíam juntas, cortadas no meio da palavra.
- Frase comprida sem pausa agora é cortada no ponto mais quieto, não no meio da palavra.
- Ajustes → Quem transcreve: dá pra ligar Deepgram Nova-3 ou ElevenLabs Scribe pra frase pronta. São pagos (centavos de dólar por hora de call) e usam a chave da API da própria pessoa, que fica só no PC. A prévia ao vivo segue no PC, e se a nuvem falhar a frase sai no PC mesmo.
- Alfinete do lado do X: fixa o app por cima, e o Alt+Tab não tira mais ele da frente. Clica de novo pra soltar.
- Notas: o Limpar apaga no primeiro clique e vira "Desfazer" por 8 segundos. A borracha do desenho pega o traço com mais facilidade.

**Novo na 0.2.2:**
- O app se ajusta ao monitor: ocupa a tela onde está e o tamanho dos painéis acompanha a resolução (num monitor 1366x768 fica menor, num 1440p maior). Se arrastar pra outro monitor, ele se ajusta de novo.
- Ajustes → Tamanho do app: aumenta ou diminui (70% a 150%) por cima do ajuste automático.
- Não fica mais sempre por cima: Alt+Tab ou clicar em outra janela tira ele da frente. Quem quiser o jeito antigo liga em Ajustes → Sempre por cima.
- Ctrl+Shift+H traz o app pra frente quando ele está atrás de outra janela.

**Novo na 0.2.1:**
- Corrige a 0.2.0, que parava de captar o áudio uns segundos depois de ligar.

**Novo na 0.2.0:**
- Não trava mais quando outro programa usa a placa de vídeo (render no Premiere/Media Encoder, jogo). Se a placa estiver ocupada, a transcrição roda no processador e volta pra placa sozinha quando ela liberar.
- Se a placa travar ou der erro no meio da call, a transcrição passa pro processador na hora, sem fechar a janela.
- Abrir o app de novo com um Ponte travado aberto: o novo fecha o travado e assume, em vez de mostrar a janela parada.
- Mais rápido com inglês com sotaque: a frase não é mais cortada em pedaços à toa (cada pedaço custava quase 1 s a mais).

**Novo na 0.1.9:**
- Placa de vídeo forte (RTX 2060 6 GB pra cima) agora baixa de verdade o modelo grande de transcrição (~3 GB, em segundo plano, só na primeira vez). Na 0.1.8 o download não acontecia.
- Se a transcrição travar no meio da call, o app percebe em uns 25 segundos e reabre sozinho.
- Se a placa não aceitar um formato, o app tenta o próximo na própria placa em vez de cair pro processador.

**Novo na 0.1.8:**
- Painéis maiores, com uma alcinha embaixo pra puxar e deixar da altura que quiser.
- Call, Responder, Notas e Ajustes abrem ao mesmo tempo.
- Arrasta Notas ou Responder pelo título pra grudar do lado da call (ou usa o botão no canto). Duplo clique no título volta pra baixo.
- Notas com caneta, marca-texto, borracha, 5 cores, negrito, itálico, sublinhado, grifar e lista.
- A transcrição escolhe o modelo pela tua placa de vídeo: placa mais forte usa um modelo melhor. Ajustes mostra qual está em uso.

**Novo na 0.1.7:**
- Perguntar à call: escreve "o que decidimos sobre a data?" no Responder e aperta Ctrl+Enter. A resposta vem do que foi dito.
- Resumo da call nas Notas: decisões, tarefas e prazos num clique. Salvar as notas em .md.

**Novo na 0.1.6:**
- O app agora se chama Ponte, com ícone de fone e onda de voz. O atalho antigo é trocado sozinho.

**Novo na 0.1.4:**
- Transcrição bem mais certa: quando a pessoa fala com pausas, o app ouve de novo a fala inteira e refaz a linha, em vez de transcrever pedacinho por pedacinho.
- Frases inteiras e com pontuação, o que deixa a tradução melhor.
- Texto parado por padrão (sem palavra subindo). Dá pra ligar a animação em Ajustes → Aparência.
- Mais rápido na frase longa.

**Novo na 0.1.3:**
- Tradução muito melhor: a frase pronta é traduzida pela IA (pelo sentido, com gíria e contexto) em menos de 1 segundo. Usa a chave de IA que você colar em Ajustes (a do Gemini é grátis). Sem chave, fica a tradução offline. Ajustes → Respostas → Motor da tradução.
- Desligado, o app não gasta mais processador (antes ficava ouvindo o áudio parado).
- Rolou pra cima pra ler? A lista não pula mais e aparece o aviso de falas novas.
- Botão pra copiar a call inteira.
- Fontes dentro do app: abre mais rápido e funciona sem internet.

**O que tem:**
- Transcrição do inglês da call e tradução pro português em tempo real, rodando no próprio PC.
- Filtro "só inglês": ignora outras línguas, tosse e risada.
- Respostas sugeridas em inglês e tradução do que você escreve em português.
- Bloco de notas que anota os tópicos da call.
- Barra flutuante com temas e cores, invisível em print e tela compartilhada.
- **Novo na 0.1.2:** atualização automática. Quando sai versão nova, o programa baixa sozinho em segundo plano e instala na próxima vez que você abrir (uns segundos), sem interromper a call.
