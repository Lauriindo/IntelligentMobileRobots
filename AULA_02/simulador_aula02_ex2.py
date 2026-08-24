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
COR_START = (255, 200, 0)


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
            if len(self.history) > 2000:
                self.history.pop(0)

    def draw(self, surface):
        if len(self.history) > 1:
            pygame.draw.lines(surface, COR_TRAJETORIA, False, self.history, 2)

        pos_int = (int(self.x), int(self.y))
        pygame.draw.circle(surface, COR_ROBO, pos_int, int(self.radius))

        linha_frente_x = self.x + (self.radius + 10) * math.cos(self.theta)
        linha_frente_y = self.y + (self.radius + 10) * math.sin(self.theta)
        pygame.draw.line(surface, COR_DIRECAO, pos_int, (int(linha_frente_x), int(linha_frente_y)), 3)


class SquareStateMachine:
    """Máquina de estados simples, controlada por tempo (dt),
    que faz o robô percorrer um quadrado perfeito sem intervenção manual.

    Ciclo repetido 4 vezes:
        1) MOVER : v = 100 px/s, omega = 0        durante 2.0 s
        2) GIRAR : v = 0,        omega = +pi/2 rad/s  durante 1.0 s
    """

    def __init__(self, v_mover=100.0, omega_girar=math.pi / 2, t_mover=2.0, t_girar=1.0, repeticoes=4):
        self.fases = []
        for _ in range(repeticoes):
            self.fases.append(("MOVER", v_mover, 0.0, t_mover))
            self.fases.append(("GIRAR", 0.0, omega_girar, t_girar))

        self.indice_fase = 0
        self.timer_fase = 0.0
        self.concluido = False

    @property
    def fase_atual(self):
        if self.concluido:
            return ("PARADO", 0.0, 0.0, 0.0)
        return self.fases[self.indice_fase]

    def update(self, robot, dt):
        if self.concluido:
            robot.set_direct_velocity(0.0, 0.0)
            return

        nome, v, omega, duracao = self.fases[self.indice_fase]
        robot.set_direct_velocity(v, omega)

        self.timer_fase += dt
        if self.timer_fase >= duracao:
            # Passa o "excesso" de tempo para a próxima fase, em vez de
            # descartá-lo -- ajuda a reduzir (mas não elimina) erro de
            # discretização por conta da taxa de quadros.
            sobra = self.timer_fase - duracao
            self.indice_fase += 1
            self.timer_fase = sobra

            if self.indice_fase >= len(self.fases):
                self.concluido = True
                robot.set_direct_velocity(0.0, 0.0)


def main():
    pygame.init()
    screen = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    pygame.display.set_caption("Aula 02 - Exercicio 2: Quadrado em Malha Aberta")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    robot = DiffDriveRobot(x=LARGURA_TELA // 2, y=ALTURA_TELA // 2, theta=0.0)
    pose_inicial = (robot.x, robot.y, robot.theta)

    maquina = SquareStateMachine()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                # Tecla R: reinicia a demonstração
                robot = DiffDriveRobot(x=LARGURA_TELA // 2, y=ALTURA_TELA // 2, theta=0.0)
                pose_inicial = (robot.x, robot.y, robot.theta)
                maquina = SquareStateMachine()

        # Executa a máquina de estados (sem intervenção manual)
        maquina.update(robot, dt)
        robot.update(dt)

        # Renderização
        screen.fill(COR_FUNDO)

        # Marca visualmente o ponto de partida
        pygame.draw.circle(screen, COR_START, (int(pose_inicial[0]), int(pose_inicial[1])), 5)

        robot.draw(screen)

        nome_fase, v_fase, omega_fase, dur_fase = maquina.fase_atual
        info_txt = [
            f"Pose X: {robot.x:.2f} px | Y: {robot.y:.2f} px | Theta: {math.degrees(robot.theta):.2f} deg",
            f"Fase atual: {nome_fase}  ({maquina.indice_fase + 1}/{len(maquina.fases)})"
            if not maquina.concluido else "Fase atual: CONCLUIDO",
            "Pressione R para reiniciar a demonstracao",
        ]

        if maquina.concluido:
            dx = robot.x - pose_inicial[0]
            dy = robot.y - pose_inicial[1]
            dtheta = math.degrees(robot.theta - pose_inicial[2])
            erro_pos = math.hypot(dx, dy)
            info_txt.append(
                f"Erro final -> dx: {dx:+.2f} px | dy: {dy:+.2f} px | "
                f"erro de posicao: {erro_pos:.2f} px | erro angular: {dtheta:+.2f} deg"
            )

        for i, txt in enumerate(info_txt):
            rendered = font.render(txt, True, (220, 220, 220))
            screen.blit(rendered, (15, 15 + i * 20))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()