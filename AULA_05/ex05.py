# AULA 05 - AC-2 PARTE FINAL
# EXERCÍCIO 5: Máquina de Estados Finitos do Robô Autônomo
#
# Como rodar (VSCode):
# 1. Criar e ativar o ambiente virtual
#    python3 -m venv venv_robotica
#    source venv_robotica/bin/activate     # Linux / Mac
#    venv_robotica\Scripts\activate        # Windows
#
# 2. Instalar as dependências leves
#    pip install numpy pygame
#
# 3. Executar (ex02.py, ex03.py, ex04.py e sim_mundo.py na mesma pasta)
#    python ex05.py                # testes + simulação com janela (clique define o alvo)
#    python ex05.py --sem-janela   # testes + simulação sem janela (salva PNG)

import math
import sys

from ex02 import processar_scan
from ex03 import controle_reativo
from ex04 import calcular_orientacao_alvo
import sim_mundo as sm

# Estados
IR_PARA_ALVO = 'IR_PARA_ALVO'
DESVIAR_OBSTACULO = 'DESVIAR_OBSTACULO'
OBJETIVO_ALCANCADO = 'OBJETIVO_ALCANÇADO'

# Parâmetros do enunciado
DIST_OBSTACULO = 0.5    # m - frente menor que isso -> DESVIAR_OBSTACULO
DIST_OBJETIVO = 0.2     # m - alvo mais perto que isso -> OBJETIVO_ALCANÇADO
V_ALVO = 0.5            # m/s - velocidade máxima indo para o alvo
DIST_LATERAL = 0.45     # m - trava lateral: não vira em direção a um lado mais perto que isso
KP = 1.5


def maquina_de_estados(x, y, theta, x_alvo, y_alvo, dist_frente, dist_esq, dist_dir):
    """
    Decide o estado e o comando a partir da telemetria. Retorna (estado, v, omega).

    Ordem de prioridade (a primeira condição verdadeira vence):
      1. dist até o alvo < 0.2 m  -> OBJETIVO_ALCANÇADO (v = 0, omega = 0)
      2. dist_frente < 0.5 m      -> DESVIAR_OBSTACULO  (usa controle_reativo do Lab 3, com limiar de 0.5 m)
      3. caso contrário           -> IR_PARA_ALVO       (usa a lei P do Lab 4, com uma
                                       trava lateral para não raspar em cantos de obstáculos)
    O objetivo vem primeiro: se o robô já chegou, não faz sentido desviar de nada.
    """
    dist_alvo = math.sqrt((x_alvo - x) ** 2 + (y_alvo - y) ** 2)

    if dist_alvo < DIST_OBJETIVO:
        return OBJETIVO_ALCANCADO, 0.0, 0.0

    if dist_frente < DIST_OBSTACULO:
        v, omega = controle_reativo({'frente': dist_frente, 'esquerda': dist_esq, 'direita': dist_dir},
                                  dist_critica=DIST_OBSTACULO)
        return DESVIAR_OBSTACULO, v, omega

    omega = calcular_orientacao_alvo(x, y, theta, x_alvo, y_alvo, KP)
    e_theta = omega / KP
    # Trava lateral (extra): os setores do Lab 2 não enxergam cantos a ~30°. Se o alvo está
    # para um lado mas esse lado tem obstáculo muito perto, não vira para lá (segue reto e passa).
    if omega > 0 and dist_esq < DIST_LATERAL:
        omega = 0.0
    elif omega < 0 and dist_dir < DIST_LATERAL:
        omega = 0.0
    v = V_ALVO * max(0.0, math.cos(e_theta))   # desalinhado (>90°) -> só gira, não anda
    return IR_PARA_ALVO, v, omega


def testes():
    print("=" * 66)
    print("LAB 5 - Máquina de estados finitos (FSM)")
    print(f"Obstáculo: frente < {DIST_OBSTACULO} m | Objetivo: alvo < {DIST_OBJETIVO} m")
    print("=" * 66)
    casos = [
        # nome,                                x,   y,  theta,   xa,  ya,  frente, esq, dir
        ("Caminho livre, alinhado",           0.0, 0.0, 0.0,    5.0, 0.0,  3.0,  2.0, 2.0),
        ("Caminho livre, alvo à esquerda",    0.0, 0.0, 0.0,    0.0, 4.0,  3.0,  2.0, 2.0),
        ("Alvo atrás (só gira)",              0.0, 0.0, 0.0,   -4.0, 0.0,  3.0,  2.0, 2.0),
        ("Obstáculo à frente, esq. livre",    0.0, 0.0, 0.0,    5.0, 0.0,  0.45, 3.0, 0.8),
        ("Obstáculo à frente, dir. livre",    0.0, 0.0, 0.0,    5.0, 0.0,  0.30, 0.8, 3.0),
        ("Objetivo com obstáculo (prioridade)", 4.9, 0.0, 0.0,  5.0, 0.0,  0.30, 1.0, 1.0),
        ("Objetivo alcançado (0.15 m)",       4.85, 0.0, 0.0,   5.0, 0.0,  3.0,  2.0, 2.0),
        ("Limite do objetivo (0.20 m)",       4.80, 0.0, 0.0,   5.0, 0.0,  3.0,  2.0, 2.0),
        ("Limite do obstáculo (0.50 m)",      0.0, 0.0, 0.0,    5.0, 0.0,  0.50, 2.0, 2.0),
    ]
    print(f"\n{'Caso':<38}{'estado':<22}{'v':>6}{'omega':>8}")
    print("-" * 76)
    for nome, x, y, th, xa, ya, f, e, d in casos:
        estado, v, w = maquina_de_estados(x, y, th, xa, ya, f, e, d)
        print(f"{nome:<38}{estado:<22}{v:>6.2f}{w:>+8.2f}")


def decidir_factory():
    """Cria a função decidir e um registro das transições de estado (para o terminal)."""
    ultimo = {'estado': None}
    transicoes = []

    def decidir(robo, scan, alvo):
        if alvo is None:
            return 0.0, 0.0, "SEM ALVO (clique na tela)"
        d = processar_scan(scan)
        estado, v, omega = maquina_de_estados(robo.x, robo.y, robo.theta, alvo[0], alvo[1],
                                              d['frente'], d['esquerda'], d['direita'])
        if estado != ultimo['estado']:
            transicoes.append(estado)
            ultimo['estado'] = estado
        return v, omega, estado

    return decidir, transicoes


def simular(headless):
    # Um bloco no caminho do robô e outro perto do alvo
    mundo = sm.Mundo([
        (3.4, 2.4, 4.0, 3.6),
        (5.4, 0.0, 6.0, 1.6),
    ])
    robo = sm.Robo(x=0.8, y=3.0, theta=0.0)
    alvo = (7.0, 2.5)
    decidir, transicoes = decidir_factory()

    print(f"\n>>> Simulação: robô em ({robo.x}, {robo.y}) indo ao alvo {alvo} com obstáculos no caminho")
    res = sm.executar("Lab 5 - FSM (IR_PARA_ALVO / DESVIAR / OBJETIVO)", mundo, robo, decidir,
                      alvo=alvo, segundos=60.0, headless=headless, png="lab5_evidencia.png",
                      clique_define_alvo=True,
                      parar=(lambda r, a: a is not None and math.hypot(a[0] - r.x, a[1] - r.y) < DIST_OBJETIVO)
                      if headless else None)
    x, y, th = res["pose"]
    print(f"Duração: {res['tempo']:.1f} s | colisões: {res['colisoes']} | encerrou por: {res['motivo']}")
    print(f"Pose final: x={x:.2f} m, y={y:.2f} m | distância ao alvo: {math.hypot(alvo[0] - x, alvo[1] - y):.3f} m")
    print("Passos por estado:", res["estados"])
    resumo = []
    for e in transicoes:
        if not resumo or resumo[-1] != e:
            resumo.append(e)
    print(f"Transições ({len(transicoes)}): " + " -> ".join(resumo[:12]) + (" ..." if len(resumo) > 12 else ""))
    print("Imagem salva em:", res["png"])


if __name__ == "__main__":
    testes()
    simular(headless="--sem-janela" in sys.argv)