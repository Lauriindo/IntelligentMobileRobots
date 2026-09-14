# Se for executar no VSCode:
# python3 -m venv venv_robotica ; source venv_robotica/bin/activate
# pip install pygame numpy
#
# AULA 04 - Exercicio 2: Calculadora de giro Ackermann vs. Diferencial

import pygame
import math
import numpy as np

LARGURA_TELA = 900
ALTURA_TELA = 650
FPS = 60
PIXELS_POR_METRO = 30.0
L = 2.0                          # entre-eixos (m)
PHI_MAX = math.radians(30)       # esterco maximo +-30 graus
COR_FUNDO = (30, 30, 30)
COR_ROBO = (0, 180, 255)
COR_DIRECAO = (255, 50, 50)
COR_TRAJETORIA = (100, 200, 100)


class DiffDriveRobot:
    def __init__(self, x, y, theta=0.0, wheelbase=30.0, radius=15.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)
        self.L = float(wheelbase)
        self.radius = float(radius)
        self.v = 0.0
        self.omega = 0.0
        self.history = []

    def set_direct_velocity(self, v, omega):
        self.v = v
        self.omega = omega

    def update(self, dt):
        self.theta += self.omega * dt
        self.theta = (self.theta + math.pi) % (2 * math.pi) - math.pi
        self.x += self.v * math.cos(self.theta) * dt
        self.y += self.v * math.sin(self.theta) * dt
        # mantem na tela
        self.x %= LARGURA_TELA
        self.y %= ALTURA_TELA
        if len(self.history) == 0 or np.hypot(self.x - self.history[-1][0], self.y - self.history[-1][1]) > 5:
            self.history.append((self.x, self.y))
            if len(self.history) > 500:
                self.history.pop(0)

    def draw(self, surface):
        if len(self.history) > 1:
            pygame.draw.lines(surface, COR_TRAJETORIA, False, self.history, 2)
        pos_int = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos_int, int(self.radius))
        fx = self.x + (self.radius + 10) * math.cos(self.theta)
        fy = self.y + (self.radius + 10) * math.sin(self.theta)
        pygame.draw.line(surface, COR_DIRECAO, pos_int, (int(fx), int(fy)), 3)


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    pygame.display.set_caption("Aula 04 - Ex2: Ackermann vs Diferencial")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    robot = DiffDriveRobot(x=LARGURA_TELA // 2, y=ALTURA_TELA // 2, theta=0.0)
    v_ms = 0.0     # velocidade linear (m/s), definida pelo teclado
    phi = 0.0      # angulo de esterco (rad), definido pelo teclado

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP]:
            v_ms += 0.05
        if keys[pygame.K_DOWN]:
            v_ms -= 0.05
        if keys[pygame.K_LEFT]:
            phi -= 0.01
        if keys[pygame.K_RIGHT]:
            phi += 0.01
        # limites
        phi = max(-PHI_MAX, min(PHI_MAX, phi))     # trava do esterco Ackermann
        v_ms = max(-3.0, min(3.0, v_ms))

        # Modelo Ackermann: omega = (v / L) * tan(phi)
        omega = (v_ms / L) * math.tan(phi)
        robot.set_direct_velocity(v_ms * PIXELS_POR_METRO, omega)
        robot.update(dt)

        # Raio de curvatura: R = L / tan(phi)  (Ackermann nunca zera R)
        if abs(math.tan(phi)) < 1e-6:
            R_txt = "infinito (linha reta)"
        else:
            R_txt = f"{L / math.tan(phi):+.2f} m"
        R_min = L / math.tan(PHI_MAX)

        screen.fill(COR_FUNDO)
        robot.draw(screen)

        info = [
            f"v = {v_ms:+.2f} m/s | phi = {math.degrees(phi):+.1f} deg (trava +-30)",
            f"omega (Ackermann) = {omega:+.3f} rad/s",
            f"Raio de curva R = {R_txt}  |  R_min possivel = {R_min:.2f} m",
            "Diferencial faria R = 0 (giro no eixo). Ackermann NAO.",
            "Controles: Cima/Baixo = v | Esq/Dir = esterco phi",
        ]
        for i, t in enumerate(info):
            screen.blit(font.render(t, True, (220, 220, 220)), (15, 15 + i * 20))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
