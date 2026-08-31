Etapa 1 – Resultados de cada laboratório

No Lab 1, a parada era bem visual: o robô soltava três raios (esquerda, frente e direita) e a gente via na tela onde eles batiam. Quando batiam em algo, ficavam amarelos; se iam longe, verdes. Foi bom pra entender como o robô “enxerga” o ambiente sem usar câmera, só na base do feixe.

No Lab 2, o foco foi o giro no próprio eixo. Calculei o tempo pra rodar 90 graus com uma velocidade fixa, mandei o comando e o robô girou certinho e parou. Isso confirmou que a conta da cinemática angular tava certa e que o robô obedece ao comando de rotação.

No Lab 3, a gente aumentou pra 5 sensores, com ângulos variados, e ainda colocou um ruído gaussiano pra simular erro de medição. Com isso, os valores ficavam oscilando um pouco, igual um sensor de verdade. Dava pra ver o número da distância escrito do lado de cada raio, o que ajudou a perceber que leitura de sensor nunca é perfeita.

No Lab 4, veio o Braitenberg puro. O robô não tinha destino, só reagia ao que via. Se tinha obstáculo na direita, a roda esquerda acelerava e ele virava pra fugir; se tinha na esquerda, fazia o contrário. E se o sensor do meio enxergasse algo muito perto (menos de 40 px), ele travava uma roda e girava no lugar. O resultado foi um bicho meio “medroso”, mas que não batia em nada.

No Lab 5, a coisa ficou mais completa: ele tinha que ir até um ponto que eu clicava com o mouse, mas desviando dos obstáculos no caminho. Enquanto tava livre, usava um controle proporcional pra ir reto. Se algum sensor apontasse perigo (menos de 60 px), ele somava um torque extra pra jogar o robô pra longe do obstáculo e, assim que passava o perigo, retomava a rota pro alvo. No final, ele parava bonitinho quando chegava a menos de 15 px do destino.

Etapa 2 – Qual foi o mais difícil

Para nós, o mais complicado foi justamente o Lab 5. O problema não é a matemática, mas sim equilibrar as duas forças: uma que puxa o robô pro alvo e outra que empurra ele pra longe dos obstáculos. Se você coloca o ganho do desvio muito alto, ele foge do alvo e nunca chega; se coloca baixo, ele bate. Ficar ajustando esses números até o bicho se comportar direito foi chato, porque ele ficava oscilando ou dando voltas sem necessidade.

Etapa 3 – Impressões gerais sobre as dificuldades até agora

O que mais foi complicado nessa matéria até aqui foi mudar a chave de pensamento. Antes, a gente pensa em robô seguindo um caminho certinho, mas aqui ele não tem mapa e não sabe o que tem na frente. Tudo tem que ser resolvido na hora, com base no que os sensores falam naquele instante. Essa lógica de “reage ao que vê” é bem diferente e exige confiar mais na leitura do momento do que em um plano prévio.