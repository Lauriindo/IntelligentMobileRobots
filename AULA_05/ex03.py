# AULA 05 - AC-2 PARTE FINAL
# EXERCÍCIO 3: Lógica Reativa de Obstáculos (Braitenberg com Trava de Segurança)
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
# 3. Executar (os arquivos ex02.py e sim_mundo.py precisam estar na mesma pasta)
#    python ex03.py                # testes + simulação com janela
#    python ex03.py --sem-janela   # testes + simulação sem janela (salva PNG)

import sys
import numpy as np

from ex02 import processar_scan
import sim_mundo as sm

# Parâmetros do enunciado
DIST_CRITICA = 0.4     # m  - abaixo disso: freia e gira
V_LIVRE = 0.5          # m/s - velocidade com a frente livre
OMEGA_GIRO = 1.0       # rad/s - giro sobre o próprio eixo
K_LATERAL = 0.5        # ganho do ajuste proporcional (rad/s por metro de diferença)


def controle_reativo(distancias, dist_critica=DIST_CRITICA):
    """
    distancias = {'frente': float, 'esquerda': float, 'direita': float}
    dist_critica: padrão 0.4 m (Lab 3). A FSM do Lab 5 passa 0.5 m para que o estado
    DESVIAR_OBSTACULO sempre freie e gire (senão, entre 0.4 e 0.5 m o robô "desviava" andando).
    Retorna (v, omega). Convenção ROS: omega > 0 = vira para a ESQUERDA.

    - Frente < 0.4 m -> TRAVA DE SEGURANÇA: v = 0 e gira (omega = ±1.0)
      para o lado com mais espaço livre.
    - Frente livre   -> v = 0.5 m/s e omega proporcional à diferença lateral:
      omega = K * (d_esq - d_dir). Mais espaço na esquerda -> omega > 0 (vira esquerda).
      O resultado é limitado a ±1.0 rad/s.
    """
    frente = distancias['frente']
    esq = distancias['esquerda']
    dir_ = distancias['direita']

    if frente < dist_critica:
        omega = OMEGA_GIRO if esq >= dir_ else -OMEGA_GIRO
        return 0.0, omega

    omega = K_LATERAL * (esq - dir_)
    omega = float(np.clip(omega, -OMEGA_GIRO, OMEGA_GIRO))
    return V_LIVRE, omega


def testes():
    print("=" * 66)
    print("LAB 3 - Controle reativo (Braitenberg + trava de segurança)")
    print(f"Distância crítica = {DIST_CRITICA} m | v = {V_LIVRE} m/s | K lateral = {K_LATERAL}")
    print("=" * 66)
    casos = [
        ("Tudo livre e simétrico",         5.0, 2.0, 2.0),
        ("Parede à direita (perto)",       5.0, 2.0, 0.5),
        ("Parede à esquerda (perto)",      5.0, 0.5, 2.0),
        ("Corredor estreito, centrado",    5.0, 0.6, 0.6),
        ("Obstáculo à frente, esq. livre", 0.3, 3.0, 0.8),
        ("Obstáculo à frente, dir. livre", 0.3, 0.8, 3.0),
        ("Obstáculo à frente, empate",     0.3, 1.0, 1.0),
        ("Limite exato (frente = 0.4)",    0.4, 2.0, 1.0),
    ]
    print(f"\n{'Caso':<34}{'frente':>7}{'esq':>6}{'dir':>6} |{'v':>6}{'omega':>8} | Ação")
    print("-" * 92)
    for nome, f, e, d in casos:
        v, w = controle_reativo({'frente': f, 'esquerda': e, 'direita': d})
        if v == 0.0:
            acao = "FREIA e gira p/ " + ("ESQUERDA" if w > 0 else "DIREITA")
        elif abs(w) < 1e-9:
            acao = "segue reto"
        else:
            acao = "avança e corrige p/ " + ("ESQUERDA" if w > 0 else "DIREITA")
        print(f"{nome:<34}{f:>7.1f}{e:>6.1f}{d:>6.1f} |{v:>6.2f}{w:>+8.2f} | {acao}")


def decidir(robo, scan, alvo):
    """Elo entre a simulação e o controlador: /scan -> processar_scan -> controle_reativo."""
    d = processar_scan(scan)
    v, omega = controle_reativo(d)
    estado = "GIRANDO (trava)" if v == 0.0 else "AVANCANDO"
    return v, omega, estado


def simular(headless):
    # Arena com obstáculos (x0, y0, x1, y1) em metros
    mundo = sm.Mundo([
        (3.0, 1.5, 3.6, 4.5),
        (5.2, 0.0, 5.8, 2.6),
        (5.2, 3.6, 5.8, 6.0),
    ])
    robo = sm.Robo(x=1.0, y=3.0, theta=0.0)
    print("\n>>> Simulação: robô navegando livre na arena (LiDAR com ruído + dropouts)")
    res = sm.executar("Lab 3 - Controle reativo (Braitenberg + trava)", mundo, robo, decidir,
                      segundos=40.0, headless=headless, png="lab3_evidencia.png",
                      ruido=0.02, falhas=0.01)
    x, y, th = res["pose"]
    print(f"Duração: {res['tempo']:.1f} s | colisões: {res['colisoes']} | encerrou por: {res['motivo']}")
    print(f"Pose final: x={x:.2f} m, y={y:.2f} m, theta={th:.2f} rad")
    print("Passos por estado:", res["estados"])
    print("Imagem salva em:", res["png"])


if __name__ == "__main__":
    testes()
    simular(headless="--sem-janela" in sys.argv)