# Se for executar no VSCode:
# python3 -m venv venv_robotica ; source venv_robotica/bin/activate
# pip install pygame numpy
#
# AULA 04 - Exercicio 4: Braitenberg com conexoes diretas (Agressao/Atracao)

import pygame
import math
import numpy as np

LARGURA, ALTURA = 900, 650
FPS = 60
COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_OBSTACULO = (180, 50, 50)
COR_SENSOR_ESQ = (255, 180, 80)
COR_SENSOR_DIR = (120, 200, 255)
COR_DIRECAO = (255, 50, 50)

D_MAX = 180.0     # alcance do sensor (px)
V0 = 30.0         # velocidade base das rodas (px/s)
ALPHA = 90.0      # ganho


class BraitenbergRobot:
    def __init__(self, x, y, theta=0.0, wheelbase=30.0, radius=15.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)
        self.L = float(wheelbase)
        self.radius = float(radius)
        self.v = 0.0
        self.omega = 0.0
        # convencao da Aula 03: -offset = Esquerda, +offset = Direita
        self.ang_esq = -math.pi / 4
        self.ang_dir = +math.pi / 4

    def set_wheel_velocities(self, v_left, v_right):
        """Cinematica direta: rodas -> (v, omega)."""
        self.v = (v_right + v_left) / 2.0
        self.omega = (v_right - v_left) / self.L

    def distancia(self, beta, obstacles):
        angle = self.theta + beta
        for step in range(5, int(D_MAX), 4):
            rx = self.x + step * math.cos(angle)
            ry = self.y + step * math.sin(angle)
            if rx <= 0 or rx >= LARGURA or ry <= 0 or ry >= ALTURA:
                return float(step)
            for obs in obstacles:
                if obs.collidepoint(rx, ry):
                    return float(step)
        return D_MAX

    def passo(self, obstacles, dt):
        d_esq = self.distancia(self.ang_esq, obstacles)
        d_dir = self.distancia(self.ang_dir, obstacles)
        # Conexao DIRETA: sensor esq -> roda esq, sensor dir -> roda dir
        vL = V0 + ALPHA * (1.0 - d_esq / D_MAX)
        vR = V0 + ALPHA * (1.0 - d_dir / D_MAX)
        self.set_wheel_velocities(vL, vR)
        # integra
        self.theta += self.omega * dt
        self.theta = (self.theta + math.pi) % (2 * math.pi) - math.pi
        self.x += self.v * math.cos(self.theta) * dt
        self.y += self.v * math.sin(self.theta) * dt
        self.x %= LARGURA
        self.y %= ALTURA
        return d_esq, d_dir, vL, vR

    def draw(self, surface, d_esq, d_dir):
        for beta, d, cor in ((self.ang_esq, d_esq, COR_SENSOR_ESQ), (self.ang_dir, d_dir, COR_SENSOR_DIR)):
            angle = self.theta + beta
            ex = self.x + d * math.cos(angle)
            ey = self.y + d * math.sin(angle)
            pygame.draw.line(surface, cor, (int(self.x), int(self.y)), (int(ex), int(ey)), 2)
        pos = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos, int(self.radius))
        fx = self.x + (self.radius + 10) * math.cos(self.theta)
        fy = self.y + (self.radius + 10) * math.sin(self.theta)
        pygame.draw.line(surface, COR_DIRECAO, pos, (int(fx), int(fy)), 3)


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Aula 04 - Ex4: Braitenberg Direto (agressao)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    robot = BraitenbergRobot(200, ALTURA // 2, 0.0)
    obstacles = [pygame.Rect(600, 260, 100, 100)]

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                obstacles = [pygame.Rect(event.pos[0] - 50, event.pos[1] - 50, 100, 100)]

        d_esq, d_dir, vL, vR = robot.passo(obstacles, dt)

        screen.fill(COR_FUNDO)
        for obs in obstacles:
            pygame.draw.rect(screen, COR_OBSTACULO, obs)
            pygame.draw.rect(screen, (255, 100, 100), obs, 2)
        robot.draw(screen, d_esq, d_dir)

        info = [
            f"d_esq = {d_esq:6.1f} px | d_dir = {d_dir:6.1f} px",
            f"vL = {vL:6.1f} | vR = {vR:6.1f}  (roda mais rapida = lado do obstaculo)",
            "Conexao DIRETA -> vira EM DIRECAO ao obstaculo (agressao/atracao).",
            "Oposto da Aula 03 (conexao cruzada -> aversao/medo).",
            "Clique para reposicionar o obstaculo.",
        ]
        for i, t in enumerate(info):
            screen.blit(font.render(t, True, (220, 220, 220)), (15, 12 + i * 20))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
