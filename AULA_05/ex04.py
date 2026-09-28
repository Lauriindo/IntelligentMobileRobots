# AULA 05 - AC-2 PARTE FINAL
# EXERCÍCIO 4: Controlador Proporcional para Atração ao Alvo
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
# 3. Executar (sim_mundo.py precisa estar na mesma pasta)
#    python lab4_alvo.py                # testes + simulação com janela (clique define o alvo)
#    python lab4_alvo.py --sem-janela   # testes + simulação sem janela (salva PNG)

import math
import sys

import sim_mundo as sm

KP = 1.5


def normalizar_angulo(a):
    """Leva o ângulo para o intervalo [-pi, pi] (sempre o menor caminho de giro)."""
    return math.atan2(math.sin(a), math.cos(a))


def calcular_orientacao_alvo(x, y, theta, x_alvo, y_alvo, Kp=1.5):
    """
    Retorna omega (rad/s) que alinha o robô com o alvo.

    1. theta_alvo = atan2(y_alvo - y, x_alvo - x)
    2. e_theta    = theta_alvo - theta, normalizado em [-pi, pi]
    3. omega      = Kp * e_theta
       (o enunciado escreve "Kp * theta", mas o certo é multiplicar pelo ERRO e_theta)
    """
    theta_alvo = math.atan2(y_alvo - y, x_alvo - x)
    e_theta = normalizar_angulo(theta_alvo - theta)
    omega = Kp * e_theta
    return omega


def testes():
    print("=" * 66)
    print("LAB 4 - Controlador proporcional de orientação (Kp = 1.5)")
    print("=" * 66)
    pi = math.pi
    casos = [
        # nome,                          x, y, theta,   x_alvo, y_alvo
        ("Alvo à frente",                0, 0, 0.0,     5, 0),
        ("Alvo à esquerda (90°)",        0, 0, 0.0,     0, 3),
        ("Alvo à direita (-90°)",        0, 0, 0.0,     0, -3),
        ("Alvo a 45°",                   0, 0, 0.0,     2, 2),
        ("Alvo atrás (180°)",            0, 0, 0.0,    -4, 0),
        ("Cruzando o ±pi (theta=170°)",  0, 0, math.radians(170), -5, -1),
        ("Cruzando o ±pi (theta=-170°)", 0, 0, math.radians(-170), -5, 1),
        ("Já alinhado (theta=45°)",      1, 1, pi / 4,  4, 4),
        ("Robô fora da origem",          2, 1, pi / 2,  5, 1),
    ]
    print(f"\n{'Caso':<30}{'theta_alvo':>11}{'e_theta':>10}{'omega':>9} | Giro")
    print("-" * 78)
    for nome, x, y, th, xa, ya in casos:
        theta_alvo = math.atan2(ya - y, xa - x)
        e = normalizar_angulo(theta_alvo - th)
        w = calcular_orientacao_alvo(x, y, th, xa, ya, KP)
        giro = "nenhum" if abs(w) < 1e-9 else ("anti-horário (esq.)" if w > 0 else "horário (dir.)")
        print(f"{nome:<30}{math.degrees(theta_alvo):>10.1f}°{math.degrees(e):>9.1f}°{w:>+9.3f} | {giro}")

    print("\nSem normalizar, o caso theta=170° -> alvo a ~-169° daria e = -339° (giro enorme e errado).")
    print("Com normalizar: e = +21° -> giro curto pelo menor caminho.")


def decidir(robo, scan, alvo):
    """v segue o alinhamento (para de andar reto se estiver de costas); omega vem do lab."""
    if alvo is None:
        return 0.0, 0.0, "SEM ALVO (clique na tela)"
    dist = math.hypot(alvo[0] - robo.x, alvo[1] - robo.y)
    if dist < 0.1:
        return 0.0, 0.0, "CHEGOU"
    omega = calcular_orientacao_alvo(robo.x, robo.y, robo.theta, alvo[0], alvo[1], KP)
    e = omega / KP
    v = min(0.6, 1.0 * dist) * max(0.0, math.cos(e))   # reduz v quando desalinhado
    return v, omega, "IR_PARA_ALVO"


def simular(headless):
    mundo = sm.Mundo([])
    robo = sm.Robo(x=1.0, y=1.0, theta=math.radians(200))   # começa "de costas" para o alvo
    alvo = (6.5, 4.5)
    print("\n>>> Simulação: robô parte de theta=200° e vai até o alvo", alvo)
    res = sm.executar("Lab 4 - Controle proporcional ao alvo", mundo, robo, decidir, alvo=alvo,
                      segundos=30.0, headless=headless, png="lab4_evidencia.png",
                      clique_define_alvo=True,
                      parar=(lambda r, a: a is not None and math.hypot(a[0] - r.x, a[1] - r.y) < 0.1)
                      if headless else None)
    x, y, th = res["pose"]
    print(f"Duração: {res['tempo']:.1f} s | encerrou por: {res['motivo']}")
    print(f"Pose final: x={x:.2f} m, y={y:.2f} m, theta={math.degrees(th):.1f}°")
    print(f"Distância ao alvo: {math.hypot(alvo[0] - x, alvo[1] - y):.3f} m")
    print("Imagem salva em:", res["png"])


if __name__ == "__main__":
    testes()
    simular(headless="--sem-janela" in sys.argv)