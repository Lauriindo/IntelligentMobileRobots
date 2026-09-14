# Se for executar no VSCode, executar:
# 1. Criar e ativar o ambiente virtual
# python ou python3 -m venv venv_robotica
# source venv_robotica/bin/activate     # No Linux
# venv_robotica\Scripts\activate        # No Windows
#
# 2. Instalar as dependencias leves
# pip install pygame numpy
#
# Se for rodar no Colab, executar o codigo diretamente

# AULA 04 - Exercicio 1: Validador de Pose em malha aberta (Cinematica Diferencial)

import pygame
import math
import numpy as np

# Constantes de Configuracao
LARGURA_TELA = 800
ALTURA_TELA = 600
FPS = 60
PIXELS_POR_METRO = 100.0          # a fisica e em metros; a tela em pixels
ORIGEM = (150, 300)               # onde fica (x=0, y=0) do mundo, em pixels
COR_FUNDO = (30, 30, 30)
COR_ROBO = (0, 180, 255)
COR_DIRECAO = (255, 50, 50)
COR_TRAJETORIA = (100, 200, 100)


class DiffDriveRobot:
    def __init__(self, x, y, theta=0.0, wheelbase=30.0, radius=15.0):
        # Estado do robo: [x, y, theta] em pixels/rad
        self.x = float(x)
        self.y = float(y)
        self.theta = float(theta)
        self.L = float(wheelbase)
        self.radius = float(radius)
        self.v = 0.0
        self.omega = 0.0
        self.history = []

    def set_direct_velocity(self, v, omega):
        """Comando direto de velocidade linear e angular (padrao cmd_vel)."""
        self.v = v
        self.omega = omega

    def update(self, dt):
        """Integracao numerica da cinematica diferencial."""
        self.theta += self.omega * dt
        self.theta = (self.theta + math.pi) % (2 * math.pi) - math.pi
        self.x += self.v * math.cos(self.theta) * dt
        self.y += self.v * math.sin(self.theta) * dt
        if len(self.history) == 0 or np.hypot(self.x - self.history[-1][0], self.y - self.history[-1][1]) > 5:
            self.history.append((self.x, self.y))
            if len(self.history) > 500:
                self.history.pop(0)

    def draw(self, surface):
        if len(self.history) > 1:
            pygame.draw.lines(surface, COR_TRAJETORIA, False, self.history, 2)
        pos_int = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos_int, int(self.radius))
        linha_frente_x = self.x + (self.radius + 10) * math.cos(self.theta)
        linha_frente_y = self.y + (self.radius + 10) * math.sin(self.theta)
        pygame.draw.line(surface, COR_DIRECAO, pos_int, (int(linha_frente_x), int(linha_frente_y)), 3)


# Sequencia em malha aberta: (duracao_s, v_m/s, omega_rad/s)
SEQUENCIA = [
    (4.0, 0.5, 0.0),      # Trecho 1: para frente
    (2.0, 0.0, 0.7854),   # Trecho 2: giro no proprio eixo (pi/4 rad/s)
    (3.0, 0.4, 0.0),      # Trecho 3: avanca na nova orientacao
]


def pose_final_teorica():
    """Calcula analiticamente a pose final em unidades SI (m, rad)."""
    x, y, th = 0.0, 0.0, 0.0
    for (t, v, w) in SEQUENCIA:
        if abs(w) < 1e-9:
            x += v * math.cos(th) * t
            y += v * math.sin(th) * t
        else:
            th += w * t
    th = (th + math.pi) % (2 * math.pi) - math.pi
    return x, y, th


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    pygame.display.set_caption("Aula 04 - Ex1: Validador de Pose (malha aberta)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    # Robo comeca na origem do mundo (convertida para pixels)
    robot = DiffDriveRobot(x=ORIGEM[0], y=ORIGEM[1], theta=0.0)

    tx, ty, tth = pose_final_teorica()
    print("=== POSE FINAL TEORICA (calculada) ===")
    print(f"x = {tx:.3f} m | y = {ty:.3f} m | theta = {math.degrees(tth):.1f} deg")
    # OBS: pi/4 rad/s por 2 s = 90 graus (o roteiro cita '45'); ver relatorio.

    idx = 0
    t_trecho = 0.0
    terminou = False

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if not terminou:
            dur, v_ms, w = SEQUENCIA[idx]
            # converte v de m/s para px/s para a simulacao visual
            robot.set_direct_velocity(v_ms * PIXELS_POR_METRO, w)
            robot.update(dt)
            t_trecho += dt
            if t_trecho >= dur:
                idx += 1
                t_trecho = 0.0
                if idx >= len(SEQUENCIA):
                    terminou = True
                    robot.set_direct_velocity(0.0, 0.0)
                    sx = (robot.x - ORIGEM[0]) / PIXELS_POR_METRO
                    sy = (robot.y - ORIGEM[1]) / PIXELS_POR_METRO
                    print("=== POSE FINAL SIMULADA ===")
                    print(f"x = {sx:.3f} m | y = {sy:.3f} m | theta = {math.degrees(robot.theta):.1f} deg")

        screen.fill(COR_FUNDO)
        robot.draw(screen)

        sx = (robot.x - ORIGEM[0]) / PIXELS_POR_METRO
        sy = (robot.y - ORIGEM[1]) / PIXELS_POR_METRO
        info_txt = [
            f"Trecho {min(idx + 1, len(SEQUENCIA))}/{len(SEQUENCIA)}"
            + ("  (CONCLUIDO)" if terminou else ""),
            f"Pose Simulada:  x = {sx:.2f} m | y = {sy:.2f} m | theta = {math.degrees(robot.theta):.1f} deg",
            f"Pose Teorica:   x = {tx:.2f} m | y = {ty:.2f} m | theta = {math.degrees(tth):.1f} deg",
        ]
        for i, txt in enumerate(info_txt):
            screen.blit(font.render(txt, True, (220, 220, 220)), (15, 15 + i * 20))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
