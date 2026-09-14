# Se for executar no VSCode:
# python3 -m venv venv_robotica ; source venv_robotica/bin/activate
# pip install pygame numpy
#
# AULA 04 - Exercicio 3: Varredura Sensorial com Filtro de Alcance e Desvio de Ruido

import pygame
import math
import numpy as np

LARGURA, ALTURA = 900, 650
FPS = 60
COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_OBSTACULO = (180, 50, 50)
COR_BRUTO = (255, 120, 0)     # leitura crua (com ruido)
COR_TRATADO = (0, 255, 100)   # leitura pos-filtro

N_FEIXES = 7
SENSOR_RANGE = 200.0          # alcance maximo (px)
LIMIAR_MIN = 10.0             # abaixo disso: descartar
LIMIAR_MAX = 200.0            # acima disso: cravar no maximo


class RaycastRobot:
    def __init__(self, x, y, theta=0.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)
        # 7 feixes cobrindo 180 graus: de -pi/2 a +pi/2
        self.sensor_angles = [-math.pi / 2 + i * (math.pi / (N_FEIXES - 1)) for i in range(N_FEIXES)]

    def distancia_real(self, beta, obstacles):
        """Raymarch simplificado (mesmo metodo da Aula 03)."""
        angle = self.theta + beta
        for step in range(5, int(SENSOR_RANGE), 4):
            rx = self.x + step * math.cos(angle)
            ry = self.y + step * math.sin(angle)
            if rx <= 0 or rx >= LARGURA or ry <= 0 or ry >= ALTURA:
                return float(step)
            for obs in obstacles:
                if obs.collidepoint(rx, ry):
                    return float(step)
        return SENSOR_RANGE

    def varrer(self, obstacles):
        brutos, tratados = [], []
        for beta in self.sensor_angles:
            d_real = self.distancia_real(beta, obstacles)
            # ruido gaussiano
            d_ruido = d_real + np.random.normal(0, 5.0)
            brutos.append(d_ruido)
            # Filtro de Limiar (Threshold)
            if d_ruido < LIMIAR_MIN:
                tratados.append(None)          # descartada (erro de leitura)
            elif d_ruido > LIMIAR_MAX:
                tratados.append(LIMIAR_MAX)     # cravada no alcance maximo
            else:
                tratados.append(d_ruido)
        return brutos, tratados

    def draw(self, surface, brutos, tratados):
        for i, beta in enumerate(self.sensor_angles):
            angle = self.theta + beta
            db = max(0.0, brutos[i])
            bx = self.x + db * math.cos(angle)
            by = self.y + db * math.sin(angle)
            pygame.draw.line(surface, COR_BRUTO, (int(self.x), int(self.y)), (int(bx), int(by)), 1)
            dt = tratados[i]
            if dt is not None:
                tx = self.x + dt * math.cos(angle)
                ty = self.y + dt * math.sin(angle)
                pygame.draw.line(surface, COR_TRATADO, (int(self.x), int(self.y)), (int(tx), int(ty)), 2)
                pygame.draw.circle(surface, COR_TRATADO, (int(tx), int(ty)), 4)
        pygame.draw.circle(surface, COR_ROBO, (int(self.x), int(self.y)), 16)


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Aula 04 - Ex3: Filtro de Sensor (bruto vs tratado)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 13)

    robot = RaycastRobot(180, ALTURA // 2, 0.0)
    obstacles = [
        pygame.Rect(400, 150, 120, 120),
        pygame.Rect(520, 380, 160, 120),
        pygame.Rect(300, 470, 100, 90),
    ]

    running = True
    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # robo segue o mouse para variar as leituras (padrao da Aula 03)
        mx, my = pygame.mouse.get_pos()
        robot.x += (mx - robot.x) * 0.03
        robot.y += (my - robot.y) * 0.03

        brutos, tratados = robot.varrer(obstacles)

        screen.fill(COR_FUNDO)
        for obs in obstacles:
            pygame.draw.rect(screen, COR_OBSTACULO, obs)
            pygame.draw.rect(screen, (255, 100, 100), obs, 2)
        robot.draw(screen, brutos, tratados)

        screen.blit(font.render("BRUTO (laranja) vs TRATADO (verde)", True, (255, 215, 0)), (15, 12))
        for i in range(N_FEIXES):
            dt = tratados[i]
            dt_txt = "DESCARTADA" if dt is None else f"{dt:6.1f} px"
            linha = f"Feixe {i} ({math.degrees(robot.sensor_angles[i]):+5.0f} deg): bruto={brutos[i]:6.1f}  tratado={dt_txt}"
            screen.blit(font.render(linha, True, (220, 220, 220)), (15, 36 + i * 18))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
