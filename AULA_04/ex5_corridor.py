# Se for executar no VSCode:
# python3 -m venv venv_robotica ; source venv_robotica/bin/activate
# pip install pygame numpy
#
# AULA 04 - Exercicio 5: Centralizacao autonoma em corredor (Controle Proporcional)

import pygame
import math

LARGURA, ALTURA = 900, 500
FPS = 60
COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_PAREDE = (150, 150, 160)
COR_SENSOR_ESQ = (255, 180, 80)
COR_SENSOR_DIR = (120, 200, 255)
COR_DIRECAO = (255, 50, 50)

Kp = 0.01              # ganho proporcional (dado no roteiro)
V = 40.0               # velocidade linear constante (px/s)
ALCANCE = 400.0        # alcance dos feixes laterais
Y_TOPO, Y_BASE = 150, 350   # paredes paralelas do corredor


class RoboCorredor:
    def __init__(self, x, y, theta=0.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)
        self.omega = 0.0

    def distancia_parede(self, beta):
        """Feixe lateral: mede ate encostar em uma das paredes."""
        angle = self.theta + beta
        for step in range(3, int(ALCANCE), 2):
            ry = self.y + step * math.sin(angle)
            if ry <= Y_TOPO or ry >= Y_BASE:
                return float(step)
        return ALCANCE

    def passo(self, dt):
        # Feixes laterais fixos a +90 e -90 graus.
        # NOTA: nesta convencao (theta horario, y para baixo) atribuimos
        # d_esq ao feixe +90 (para baixo) para que omega=Kp*e convirja.
        d_esq = self.distancia_parede(+math.pi / 2)
        d_dir = self.distancia_parede(-math.pi / 2)
        e = d_esq - d_dir            # erro de centralizacao
        self.omega = Kp * e          # lei de controle proporcional (malha fechada)
        self.theta += self.omega * dt
        self.x += V * math.cos(self.theta) * dt
        self.y += V * math.sin(self.theta) * dt
        if self.x > LARGURA:         # reaparece a esquerda mantendo o y (loop)
            self.x = 0.0
        return d_esq, d_dir, e

    def draw(self, surface):
        for beta, cor in ((+math.pi / 2, COR_SENSOR_ESQ), (-math.pi / 2, COR_SENSOR_DIR)):
            angle = self.theta + beta
            d = self.distancia_parede(beta)
            ex = self.x + d * math.cos(angle)
            ey = self.y + d * math.sin(angle)
            pygame.draw.line(surface, cor, (int(self.x), int(self.y)), (int(ex), int(ey)), 2)
        pos = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos, 11)
        fx = self.x + 20 * math.cos(self.theta)
        fy = self.y + 20 * math.sin(self.theta)
        pygame.draw.line(surface, COR_DIRECAO, pos, (int(fx), int(fy)), 3)


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Aula 04 - Ex5: Centralizacao em Corredor (Controle P)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    # Comeca DESALINHADO de proposito (perto da parede de cima)
    robot = RoboCorredor(0, Y_TOPO + 30, 0.0)
    centro = (Y_TOPO + Y_BASE) // 2

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        d_esq, d_dir, e = robot.passo(dt)

        screen.fill(COR_FUNDO)
        pygame.draw.rect(screen, COR_PAREDE, (0, 0, LARGURA, Y_TOPO))
        pygame.draw.rect(screen, COR_PAREDE, (0, Y_BASE, LARGURA, ALTURA - Y_BASE))
        pygame.draw.line(screen, (60, 90, 60), (0, centro), (LARGURA, centro), 1)
        robot.draw(screen)

        info = [
            f"d_esq = {d_esq:6.1f} px | d_dir = {d_dir:6.1f} px",
            f"erro e = d_esq - d_dir = {e:+6.1f}  ->  omega = Kp*e = {robot.omega:+.3f} rad/s",
            f"y = {robot.y:6.1f}  (centro = {centro})   Kp = {Kp}   v = {V:.0f} px/s",
            "Controle P puro oscila em torno do centro (esperado; um termo D amorteceria).",
        ]
        for i, t in enumerate(info):
            screen.blit(font.render(t, True, (220, 220, 220)), (15, 12 + i * 20))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
