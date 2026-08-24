# Resumo — Aula 02: Fundamentos de Robótica Móvel (IMR)

Resumo das respostas e reflexões obtidas nos três exercícios práticos do simulador

---

## 1. Estado do Robô e Pose 2D

A pose do robô é representada pelo vetor de estado **q = [x, y, θ]**, onde `x` e `y` são a posição no plano e `θ` é a orientação (heading), normalizada no intervalo `[-π, π]`.

- Esse estado é o que a classe `DiffDriveRobot` mantém e atualiza a cada frame (`self.x`, `self.y`, `self.theta`).
- É a base para todos os exercícios seguintes: tanto o controle manual (Exercício 1) quanto o controle autônomo (Exercícios 2 e 3) partem da leitura e atualização desse vetor de estado.
- No Exercício 1, ao expor `v_esq` e `v_dir` na telemetria além de `x, y, θ`, fica visível como comandos de baixo nível (velocidade de cada roda) se propagam para o estado de alto nível do robô.

---

## 2. Cinemática Diferencial

Implementada em `set_wheel_velocities(v_left, v_right)`, convertendo velocidades de roda em velocidade linear/angular do corpo rígido:

```
v     = (v_dir + v_esq) / 2
omega = (v_dir - v_esq) / L
```

**Exercício 1 — Controle por Rodas:**
- Girar em torno do próprio eixo (`v_R = -v_L`) resulta em `v = 0`, `omega ≠ 0` → rotação pura, sem deslocamento do centro do robô.
- Girar em torno de uma roda travada (`v_R = 0, v_L > 0`) resulta em `v ≠ 0` e `omega ≠ 0` simultâneos → o robô descreve um arco de raio `L/2` em torno da roda parada, em vez de girar no próprio centro.
- **Reflexão prática:** o mesmo par de equações da cinemática diferencial explica os dois comportamentos; a diferença está inteiramente em *quais* velocidades de roda são enviadas, não no modelo em si.

---

## 3. Odometria Discreta

A pose é integrada numericamente a cada passo de simulação (integração de Euler):

```
θ(t+dt) = θ(t) + ω·dt
x(t+dt) = x(t) + v·cos(θ)·dt
y(t+dt) = y(t) + v·sin(θ)·dt
```

**Exercício 2 — Quadrado em Malha Aberta:**
- Máquina de estados por tempo (4× mover 100 px/s por 2 s, alternado com 4× girar π/2 rad/s por 1 s) executa o quadrado sem realimentação (malha aberta).
- **Reflexão — o robô fecha o ciclo exatamente?** Não. Mesmo propagando a "sobra" de tempo entre fases, o robô **não** retorna exatamente à pose inicial. Duas causas:
  1. **Erro de discretização temporal**: `dt` vem de `clock.tick(FPS)` e varia frame a frame — "2 segundos" quase nunca é cumprido de forma exata.
  2. **Integração de Euler**: é uma aproximação de primeira ordem; qualquer imprecisão em `dt` se acumula diretamente em `x, y, θ`.
- Isso ilustra por que **odometria pura (malha aberta) acumula erro (drift)** ao longo do tempo e não pode ser a única fonte de localização em um robô real — é preciso realimentação (sensores, correção externa) para fechar o ciclo com precisão.

---

## 4. Navegação "GO-TO-GOAL"

**Exercício 3 — Controle Proporcional para um Ponto (P-Controller):**

Controlador reativo que orienta o robô continuamente na direção de um alvo `(x_alvo, y_alvo)`:

```
θ_desejado = atan2(y_alvo - y, x_alvo - x)
erro_θ     = θ_desejado - θ         (normalizado em [-π, π])
ω          = Kp · erro_θ
```

- `v` é mantido constante (`V_MAX`) enquanto a distância ao alvo for maior que o raio de parada (10 px); ao entrar nesse raio, `v = ω = 0`.
- **Ponto de atenção técnico:** normalizar `erro_θ` para `[-π, π]` é essencial — sem isso, o robô pode escolher o caminho angular mais longo para se orientar (ex.: girar 340° em vez de 20°).
- **Reflexão sobre o ganho `Kp`:** com `Kp` baixo o robô faz uma curva suave até o alvo; com `Kp` muito alto ele tende a "tremer"/oscilar, corrigindo o ângulo de forma agressiva demais (over-correction) — um exemplo direto de sintonia de controlador proporcional e do trade-off entre velocidade de resposta e estabilidade.
- Diferente do Exercício 2 (malha aberta), aqui o controle é **em malha fechada**: a cada frame o erro é recalculado a partir da pose atual do robô, corrigindo continuamente a trajetória — por isso o robô consegue convergir ao alvo mesmo partindo de qualquer orientação inicial.

---

## Síntese

| Exercício | Conceito principal | Tipo de controle |
|---|---|---|
| 1 — Controle por Rodas | Cinemática Diferencial | Manual, malha aberta |
| 2 — Quadrado | Odometria Discreta | Autônomo, malha aberta |
| 3 — Go-to-Goal | Navegação reativa (P-Controller) | Autônomo, malha fechada |

A progressão dos três exercícios ilustra a evolução natural de um sistema de robótica móvel: partindo do **modelo cinemático** (Ex. 1), passando pela **integração/odometria** que acumula erro sem realimentação (Ex. 2), até chegar a um **controlador em malha fechada** que usa a pose atual para corrigir o erro a cada instante (Ex. 3) — a base conceitual de qualquer algoritmo de navegação mais avançado (ex.: seguimento de caminho, evitação de obstáculos, SLAM).