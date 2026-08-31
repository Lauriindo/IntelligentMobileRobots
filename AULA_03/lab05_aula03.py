# -*- coding: utf-8 -*-
"""
Laboratório 5: Navegador Reativo Go‑to‑Goal com Desvio
- Clique com o mouse para definir o alvo.
- Controlador proporcional para atração.
- Desvio reativo quando obstáculo < 60 px.
- Para a menos de 15 px do alvo.
"""

import pygame
import math
import numpy as np

# ===== Configurações da janela =====
LARGURA, ALTURA = 900, 650
FPS = 60
COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_OBSTACULO = (180, 50, 50)
COR_RAIO_LIVRE = (0, 255, 100)
COR_RAIO_COLISAO = (255, 200, 0)
COR_TEXTO = (220, 220, 220)
COR_ALVO = (255, 100, 100)
COR_DESVIO = (255, 0, 255)   # para indicar modo de desvio

# ===== Parâmetros de controle =====
V_MAX = 100.0           # px/s
KP_ANGULAR = 2.0        # ganho proporcional para o ângulo
K_OBS = 800.0           # ganho repulsivo (ajuste fino)
LIMIAR_DESVIO = 60.0    # distância para ativar desvio
LIMIAR_PARADA = 15.0    # distância para parar

class RoboGoToGoal:
    def __init__(self, x, y, theta=0.0):
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)

        # 5 sensores: -60°, -30°, 0°, +30°, +60°
        self.sensor_angles = [
            -math.pi/3, -math.pi/6, 0.0, math.pi/6, math.pi/3
        ]
        self.sensor_range = 200.0
        self.sensor_readings = [self.sensor_range] * len(self.sensor_angles)

        # Alvo (inicialmente nenhum)
        self.target_x = None
        self.target_y = None
        self.alvo_atingido = False

        # Velocidades comandadas
        self.v_linear = 0.0
        self.v_angular = 0.0

        # Modo de operação (para exibição)
        self.modo_desvio = False

    def cast_rays(self, obstacles):
        """Mede distâncias com raymarching e adiciona ruído gaussiano."""
        self.sensor_readings = []
        for beta in self.sensor_angles:
            angle = self.theta + beta
            min_dist = self.sensor_range

            for step in range(5, int(self.sensor_range), 4):
                rx = self.x + step * math.cos(angle)
                ry = self.y + step * math.sin(angle)

                # Colisão com bordas
                if rx <= 0 or rx >= LARGURA or ry <= 0 or ry >= ALTURA:
                    min_dist = float(step)
                    break

                # Colisão com retângulos
                hit = False
                for obs in obstacles:
                    if obs.collidepoint(rx, ry):
                        min_dist = float(step)
                        hit = True
                        break
                if hit:
                    break

            # Adiciona ruído gaussiano (μ=0, σ=2.0)
            ruido = np.random.normal(0.0, 2.0)
            leitura = min_dist + ruido
            leitura = max(0.0, min(leitura, self.sensor_range))
            self.sensor_readings.append(leitura)

    def controlar(self, dt):
        """
        Calcula as velocidades linear e angular com base no alvo
        e nas leituras dos sensores.
        """
        # Se não há alvo, para
        if self.target_x is None or self.target_y is None:
            self.v_linear = 0.0
            self.v_angular = 0.0
            self.alvo_atingido = False
            return

        # Distância e ângulo para o alvo
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy)

        # Se já chegou perto o suficiente, para
        if dist < LIMIAR_PARADA:
            self.v_linear = 0.0
            self.v_angular = 0.0
            self.alvo_atingido = True
            return

        self.alvo_atingido = False

        # Ângulo desejado (direção ao alvo)
        angulo_alvo = math.atan2(dy, dx)
        erro_angulo = angulo_alvo - self.theta
        # Normaliza para [-pi, pi]
        erro_angulo = math.atan2(math.sin(erro_angulo), math.cos(erro_angulo))

        # --- Modo 1: Atração ao alvo (controlador proporcional) ---
        omega_alvo = KP_ANGULAR * erro_angulo
        # Velocidade linear proporcional à distância, limitada
        v_desejada = min(V_MAX, 0.8 * dist)  # 0.8 é um ganho de aproximação

        # --- Modo 2: Desvio de emergência (se algum sensor < limiar) ---
        self.modo_desvio = False
        torque_repulsivo = 0.0
        for i, dist_sensor in enumerate(self.sensor_readings):
            if dist_sensor < LIMIAR_DESVIO:
                self.modo_desvio = True
                beta = self.sensor_angles[i]
                # Evita divisão por zero
                s = max(dist_sensor, 1.0)
                # sign(beta): +1 para ângulos positivos (direita), -1 para negativos (esquerda)
                sinal = 1.0 if beta > 0 else (-1.0 if beta < 0 else 0.0)
                torque_repulsivo += K_OBS / s * sinal

        if self.modo_desvio:
            # Soma o torque repulsivo ao comando angular
            omega_total = omega_alvo + torque_repulsivo
            # Reduz um pouco a velocidade linear durante o desvio (opcional)
            v_total = v_desejada * 0.5
        else:
            omega_total = omega_alvo
            v_total = v_desejada

        # Aplica limites (angular já está em rad/s, mas podemos limitar)
        omega_total = max(-3.0, min(3.0, omega_total))  # limite de giro

        self.v_linear = v_total
        self.v_angular = omega_total

    def atualizar(self, dt, obstacles):
        """Atualiza a pose do robô usando cinemática diferencial."""
        self.cast_rays(obstacles)
        self.controlar(dt)

        # Integração da cinemática
        self.x += self.v_linear * math.cos(self.theta) * dt
        self.y += self.v_linear * math.sin(self.theta) * dt
        self.theta += self.v_angular * dt

        # Mantém theta normalizado
        self.theta = math.atan2(math.sin(self.theta), math.cos(self.theta))

    def draw(self, surface, font):
        """Desenha o robô, os raios, o alvo e informações."""
        # --- Desenha os raios ---
        for i, beta in enumerate(self.sensor_angles):
            angle = self.theta + beta
            dist = self.sensor_readings[i]
            rx = self.x + dist * math.cos(angle)
            ry = self.y + dist * math.sin(angle)
            cor = COR_RAIO_COLISAO if dist < self.sensor_range else COR_RAIO_LIVRE
            pygame.draw.line(surface, cor,
                             (int(self.x), int(self.y)),
                             (int(rx), int(ry)), 2)
            pygame.draw.circle(surface, cor, (int(rx), int(ry)), 4)

            # Mostra o valor do sensor
            tx = int(rx + 15 * math.cos(angle + math.pi/2))
            ty = int(ry + 15 * math.sin(angle + math.pi/2))
            tx = max(10, min(LARGURA-10, tx))
            ty = max(10, min(ALTURA-10, ty))
            texto = font.render(f"{dist:.1f}", True, (255, 255, 255))
            surface.blit(texto, (tx, ty))

        # --- Corpo do robô ---
        pos = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos, 16)
        fx = self.x + 24 * math.cos(self.theta)
        fy = self.y + 24 * math.sin(self.theta)
        pygame.draw.line(surface, (255, 50, 50), pos, (int(fx), int(fy)), 3)

        # --- Alvo (se existir) ---
        if self.target_x is not None and self.target_y is not None:
            pygame.draw.circle(surface, COR_ALVO,
                               (int(self.target_x), int(self.target_y)), 8)
            pygame.draw.circle(surface, COR_ALVO,
                               (int(self.target_x), int(self.target_y)), 12, 2)

        # --- Indicador de modo ---
        if self.modo_desvio:
            modo_texto = "MODO: DESVIO"
            cor_modo = COR_DESVIO
        else:
            modo_texto = "MODO: ATRAÇÃO"
            cor_modo = (0, 255, 0)
        surface.blit(font.render(modo_texto, True, cor_modo), (LARGURA-200, 20))

        # --- Velocidades ---
        surface.blit(font.render(f"v: {self.v_linear:5.1f} px/s", True, COR_TEXTO), (LARGURA-200, 50))
        surface.blit(font.render(f"ω: {math.degrees(self.v_angular):6.1f} °/s", True, COR_TEXTO), (LARGURA-200, 80))

        # --- Estado do alvo ---
        if self.alvo_atingido:
            surface.blit(font.render("ALVO ATINGIDO!", True, (0, 255, 0)), (LARGURA-200, 110))


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Lab 5 - Go‑to‑Goal com Desvio Reativo")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    # Cria o robô
    robot = RoboGoToGoal(150, 300, 0.0)

    # Obstáculos fixos
    obstacles = [
        pygame.Rect(350, 150, 100, 350),
        pygame.Rect(600, 100, 150, 100),
        pygame.Rect(600, 400, 150, 150)
    ]

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0  # segundos

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Define novo alvo na posição do clique
                mx, my = pygame.mouse.get_pos()
                robot.target_x = float(mx)
                robot.target_y = float(my)
                robot.alvo_atingido = False

        # Atualiza o robô
        robot.atualizar(dt, obstacles)

        # --- Renderização ---
        screen.fill(COR_FUNDO)

        # Desenha obstáculos
        for obs in obstacles:
            pygame.draw.rect(screen, COR_OBSTACULO, obs)
            pygame.draw.rect(screen, (255, 100, 100), obs, 2)

        # Desenha robô, sensores, alvo
        robot.draw(screen, font)

        # Instruções
        screen.blit(font.render("Clique com o mouse para definir um alvo.", True, (255, 215, 0)), (20, 20))
        screen.blit(font.render("Desvio ativado se sensor < 60 px", True, (200, 200, 200)), (20, 40))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()