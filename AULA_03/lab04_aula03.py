# -*- coding: utf-8 -*-
"""
Laboratório 3: Percepção com Múltiplos Sensores de Feixe
Alcance: 200 px, 5 feixes (-60° a +60°), ruído gaussiano.
"""

import pygame
import math
import numpy as np

# Configurações da janela
LARGURA, ALTURA = 900, 650
FPS = 60
COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_OBSTACULO = (180, 50, 50)
COR_RAIO_LIVRE = (0, 255, 100)
COR_RAIO_COLISAO = (255, 200, 0)
COR_TEXTO = (220, 220, 220)

class RoboSensorial:
    def __init__(self, x, y, theta=0.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)

        # 5 feixes: -60°, -30°, 0°, +30°, +60° (em radianos)
        self.sensor_angles = [
            -math.pi / 3,   # -60°
            -math.pi / 6,   # -30°
            0.0,            # 0°
            math.pi / 6,    # +30°
            math.pi / 3     # +60°
        ]
        self.sensor_range = 200.0          # alcance máximo em pixels
        self.sensor_readings = [self.sensor_range] * len(self.sensor_angles)

    def cast_rays(self, obstacles):
        """
        Para cada feixe, calcula a distância até o primeiro obstáculo
        (retângulo ou borda da tela). Depois adiciona ruído gaussiano.
        """
        self.sensor_readings = []

        for beta in self.sensor_angles:
            angle = self.theta + beta
            min_dist = self.sensor_range

            # Amostragem ao longo do raio (raymarch simplificado)
            for step in range(5, int(self.sensor_range), 4):
                rx = self.x + step * math.cos(angle)
                ry = self.y + step * math.sin(angle)

                # Colisão com as bordas da tela
                if rx <= 0 or rx >= LARGURA or ry <= 0 or ry >= ALTURA:
                    min_dist = float(step)
                    break

                # Colisão com retângulos obstáculos
                hit = False
                for obs in obstacles:
                    if obs.collidepoint(rx, ry):
                        min_dist = float(step)
                        hit = True
                        break
                if hit:
                    break

            # --- Aplica ruído gaussiano ---
            ruido = np.random.normal(0.0, 2.0)
            leitura_com_ruido = min_dist + ruido
            # Satura entre 0 e o alcance máximo
            leitura_com_ruido = max(0.0, min(leitura_com_ruido, self.sensor_range))

            self.sensor_readings.append(leitura_com_ruido)

    def draw(self, surface, font):
        """Desenha os raios, o corpo do robô e os valores dos sensores."""
        # Desenha cada feixe
        for i, beta in enumerate(self.sensor_angles):
            angle = self.theta + beta
            dist = self.sensor_readings[i]

            # Ponto final do raio (comprimento da leitura)
            rx = self.x + dist * math.cos(angle)
            ry = self.y + dist * math.sin(angle)

            # Cor do raio: amarelo se colidiu (dist < range), verde se livre
            cor = COR_RAIO_COLISAO if dist < self.sensor_range else COR_RAIO_LIVRE

            # Desenha a linha do raio
            pygame.draw.line(surface, cor,
                             (int(self.x), int(self.y)),
                             (int(rx), int(ry)), 2)
            # Desenha um círculo na extremidade
            pygame.draw.circle(surface, cor, (int(rx), int(ry)), 4)

            # --- Mostra o valor do sensor ao lado do raio ---
            # Posição do texto: um pouco deslocado da extremidade
            offset_x = 20 * math.cos(angle + math.pi/2)   # perpendicular
            offset_y = 20 * math.sin(angle + math.pi/2)
            tx = int(rx + offset_x)
            ty = int(ry + offset_y)
            # Garante que o texto fique dentro da tela
            tx = max(10, min(LARGURA - 10, tx))
            ty = max(10, min(ALTURA - 10, ty))

            texto = font.render(f"{dist:.1f}", True, (255, 255, 255))
            surface.blit(texto, (tx, ty))

        # Desenha o corpo do robô
        pos = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos, 16)

        # Seta indicadora da orientação
        fx = self.x + 24 * math.cos(self.theta)
        fy = self.y + 24 * math.sin(self.theta)
        pygame.draw.line(surface, (255, 50, 50), pos, (int(fx), int(fy)), 3)


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("LAB-3: 5 Sensores com Ruído Gaussiano")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    # Cria o robô na posição inicial
    robot = RoboSensorial(150, 300, 0.0)

    # Obstáculos (retângulos)
    obstacles = [
        pygame.Rect(350, 150, 100, 350),
        pygame.Rect(600, 100, 150, 100),
        pygame.Rect(600, 400, 150, 150)
    ]

    running = True
    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Robô segue o mouse para demonstrar a varredura
        mx, my = pygame.mouse.get_pos()
        dx, dy = mx - robot.x, my - robot.y
        robot.theta = math.atan2(dy, dx)
        robot.x += dx * 0.03
        robot.y += dy * 0.03

        # Atualiza as leituras dos sensores
        robot.cast_rays(obstacles)

        # --- Renderização ---
        screen.fill(COR_FUNDO)

        # Desenha obstáculos
        for obs in obstacles:
            pygame.draw.rect(screen, COR_OBSTACULO, obs)
            pygame.draw.rect(screen, (255, 100, 100), obs, 2)

        # Desenha o robô e os sensores
        robot.draw(screen, font)

        # Informações adicionais na tela
        screen.blit(font.render("Mova o mouse para testar os 5 sensores.", True, (255, 215, 0)), (20, 20))
        screen.blit(font.render("Ruído gaussiano μ=0, σ=2.0 px", True, (200, 200, 200)), (20, 40))

        # Exibe os valores dos sensores também em uma lista à esquerda
        labels = ["Esq(-60°):", "(-30°):", "Frente(0°):", "(+30°):", "Dir(+60°):"]
        for i, (lab, val) in enumerate(zip(labels, robot.sensor_readings)):
            txt = f"{lab} {val:6.1f} px"
            screen.blit(font.render(txt, True, COR_TEXTO), (20, 70 + i * 22))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()