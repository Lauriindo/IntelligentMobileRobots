# Se for executar no VSCode, executar:
# 1. Criar e ativar o ambiente virtual
# python ou python3 -m venv venv_robotica
# source venv_robotica/bin/activate     # No Linux
# venv_robotica\Scripts\activate        # No Windows
#
# 2. Instalar as dependências leves
# pip install pygame numpy

# Se for rodar no Colab, executar o código diretamente

import pygame
import math
import numpy as np

# Constantes de Configuração
LARGURA_TELA = 800
ALTURA_TELA = 600
FPS = 60
COR_FUNDO = (30, 30, 30)
COR_ROBO = (0, 180, 255)
COR_DIRECAO = (255, 50, 50)
COR_TRAJETORIA = (100, 200, 100)
COR_ALVO = (255, 200, 0)
COR_ALVO_ATINGIDO = (100, 255, 100)

# Parâmetros do controlador proporcional
KP = 4.0                # Ganho proporcional do controle angular (omega = Kp * erro_theta)
V_MAX = 100.0            # Velocidade linear enquanto o robô se aproxima do alvo (px/s)
DISTANCIA_PARADA = 10.0  # Raio de tolerância para considerar o alvo alcançado (px)


class DiffDriveRobot:
    def __init__(self, x, y, theta=0.0, wheelbase=30.0, radius=15.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)

        self.L = float(wheelbase)
        self.radius = float(radius)

        self.v = 0.0
        self.omega = 0.0

        self.v_esq = 0.0
        self.v_dir = 0.0

        self.history = []

    def set_wheel_velocities(self, v_left, v_right):
        self.v_esq = v_left
        self.v_dir = v_right
        self.v = (v_right + v_left) / 2.0
        self.omega = (v_right - v_left) / self.L

    def set_direct_velocity(self, v, omega):
        self.v = v
        self.omega = omega

    def update(self, dt):
        self.theta += self.omega * dt
        self.theta = (self.theta + math.pi) % (2 * math.pi) - math.pi

        self.x += self.v * math.cos(self.theta) * dt
        self.y += self.v * math.sin(self.theta) * dt

        if len(self.history) == 0 or np.hypot(self.x - self.history[-1][0], self.y - self.history[-1][1]) > 5:
            self.history.append((self.x, self.y))
            if len(self.history) > 1000:
                self.history.pop(0)

    def draw(self, surface):
        if len(self.history) > 1:
            pygame.draw.lines(surface, COR_TRAJETORIA, False, self.history, 2)

        pos_int = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos_int, int(self.radius))

        linha_frente_x = self.x + (self.radius + 10) * math.cos(self.theta)
        linha_frente_y = self.y + (self.radius + 10) * math.sin(self.theta)
        pygame.draw.line(surface, COR_DIRECAO, pos_int, (int(linha_frente_x), int(linha_frente_y)), 3)


def controlador_proporcional(robot, x_alvo, y_alvo, kp=KP, v_max=V_MAX, dist_parada=DISTANCIA_PARADA):
    """Calcula (v, omega) para levar o robô até (x_alvo, y_alvo).

    theta_desejado = atan2(y_alvo - y, x_alvo - x)
    erro_theta      = theta_desejado - theta   (normalizado em [-pi, pi])
    omega           = Kp * erro_theta
    """
    dx = x_alvo - robot.x
    dy = y_alvo - robot.y
    distancia = math.hypot(dx, dy)

    if distancia < dist_parada:
        # Já está perto o suficiente: para o robô
        return 0.0, 0.0, distancia

    theta_desejado = math.atan2(dy, dx)

    erro_theta = theta_desejado - robot.theta
    # Normaliza o erro angular para o intervalo [-pi, pi]
    # (evita que o robô gire pelo caminho mais longo)
    erro_theta = (erro_theta + math.pi) % (2 * math.pi) - math.pi

    omega = kp * erro_theta
    v = v_max

    return v, omega, distancia


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    pygame.display.set_caption("Aula 02 - Exercicio 3: Controle Proporcional para um Ponto (P-Controller)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    robot = DiffDriveRobot(x=LARGURA_TELA // 2, y=ALTURA_TELA // 2, theta=0.0)

    alvo = None          # (x, y) do ponto clicado, ou None se nenhum alvo definido
    alvo_atingido = False

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN:
                # Clique esquerdo define um novo alvo
                if event.button == 1:
                    alvo = event.pos
                    alvo_atingido = False

        # Controle proporcional em direção ao alvo
        distancia = None
        erro_theta_deg = None
        if alvo is not None and not alvo_atingido:
            v_cmd, omega_cmd, distancia = controlador_proporcional(robot, alvo[0], alvo[1])
            robot.set_direct_velocity(v_cmd, omega_cmd)
            if distancia < DISTANCIA_PARADA:
                alvo_atingido = True
        else:
            robot.set_direct_velocity(0.0, 0.0)

        robot.update(dt)

        # Renderização
        screen.fill(COR_FUNDO)

        if alvo is not None:
            cor_alvo = COR_ALVO_ATINGIDO if alvo_atingido else COR_ALVO
            pygame.draw.circle(screen, cor_alvo, alvo, 6)
            pygame.draw.circle(screen, cor_alvo, alvo, int(DISTANCIA_PARADA), 1)

        robot.draw(screen)

        info_txt = [
            f"Pose X: {robot.x:.1f} px | Y: {robot.y:.1f} px | Theta: {math.degrees(robot.theta):.1f} deg",
            f"v = {robot.v:.1f} px/s | omega = {robot.omega:.2f} rad/s | Kp = {KP}",
            "Clique com o botao esquerdo do mouse para definir o alvo",
        ]
        if alvo is not None:
            status = "ALVO ATINGIDO" if alvo_atingido else f"Distancia ate o alvo: {distancia:.1f} px"
            info_txt.append(status)

        for i, txt in enumerate(info_txt):
            rendered = font.render(txt, True, (220, 220, 220))
            screen.blit(rendered, (15, 15 + i * 20))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()