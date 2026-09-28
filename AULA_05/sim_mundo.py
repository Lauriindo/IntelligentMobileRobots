# AULA 05 - Módulo de apoio da simulação 2D (usado pelos labs 3, 4 e 5)
#
# Convenções (as mesmas do ROS, para bater com o /cmd_vel e o /scan):
#   - Unidades em metros e radianos; eixo Y aponta PARA CIMA no "mundo".
#   - theta = 0 aponta para +X; omega > 0 gira anti-horário (vira para a ESQUERDA).
#   - /scan: 360 leituras, índice = ângulo em graus (0° frente, 90° esquerda, 270° direita).
#   - Só na hora de desenhar o Y é invertido para a tela do Pygame.
#
# Dependências: pip install numpy pygame

import math
import numpy as np
import pygame

# Mundo
MUNDO_L = 8.0          # largura (m)
MUNDO_A = 6.0          # altura (m)
ESCALA = 100           # pixels por metro
LARGURA_TELA = int(MUNDO_L * ESCALA)
ALTURA_TELA = int(MUNDO_A * ESCALA)
FPS = 60

# Sensor
LIDAR_ALCANCE = 5.0

# Cores
COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 180, 255)
COR_DIRECAO = (255, 50, 50)
COR_TRAJETORIA = (100, 200, 100)
COR_ALVO = (255, 215, 0)
COR_OBSTACULO = (180, 50, 50)
COR_RAIO = (0, 120, 70)
COR_TEXTO = (220, 220, 220)


def normalizar_angulo(a):
    """Normaliza para [-pi, pi)."""
    return (a + math.pi) % (2 * math.pi) - math.pi


def para_tela(x, y):
    """Mundo (m, Y para cima) -> pixels da tela (Y para baixo)."""
    return int(x * ESCALA), int(ALTURA_TELA - y * ESCALA)


class Robo:
    def __init__(self, x, y, theta=0.0, raio=0.15):
        self.x, self.y, self.theta = float(x), float(y), float(theta)
        self.raio = raio
        self.v = 0.0
        self.omega = 0.0
        self.historico = []

    def comando(self, v, omega):
        self.v, self.omega = v, omega

    def atualizar(self, dt):
        self.theta = normalizar_angulo(self.theta + self.omega * dt)
        self.x += self.v * math.cos(self.theta) * dt
        self.y += self.v * math.sin(self.theta) * dt
        if not self.historico or math.hypot(self.x - self.historico[-1][0],
                                            self.y - self.historico[-1][1]) > 0.05:
            self.historico.append((self.x, self.y))
            if len(self.historico) > 1500:
                self.historico.pop(0)


class Mundo:
    """Retângulos (xmin, ymin, xmax, ymax) em metros + paredes externas."""

    def __init__(self, obstaculos):
        e = 1.0  # espessura das paredes externas (ficam fora da área visível)
        self.paredes = [
            (-e, -e, MUNDO_L + e, 0.0),
            (-e, MUNDO_A, MUNDO_L + e, MUNDO_A + e),
            (-e, 0.0, 0.0, MUNDO_A),
            (MUNDO_L, 0.0, MUNDO_L + e, MUNDO_A),
        ]
        self.obstaculos = list(obstaculos)

    @property
    def todos(self):
        return self.paredes + self.obstaculos

    def colide(self, robo):
        """Colisão círculo (robô) x retângulos."""
        for (x0, y0, x1, y1) in self.todos:
            cx = min(max(robo.x, x0), x1)
            cy = min(max(robo.y, y0), y1)
            if math.hypot(robo.x - cx, robo.y - cy) < robo.raio:
                return True
        return False

    def lidar(self, robo, ruido=0.0, falhas=0.0, rng=None):
        """
        Simula o /scan: 360 raios (1 por grau). Interseção raio x retângulo pelo
        método das "lajes" (slab). Sem retorno dentro do alcance -> inf.
        ruido  : desvio padrão gaussiano (m) somado às leituras
        falhas : probabilidade de uma leitura vir 0.0 (dropout do sensor real)
        """
        rng = rng or np.random.default_rng()
        scan = np.full(360, np.inf)
        for i in range(360):
            ang = robo.theta + math.radians(i)
            dx, dy = math.cos(ang), math.sin(ang)
            melhor = np.inf
            for (x0, y0, x1, y1) in self.todos:
                tmin, tmax = 0.0, np.inf
                ok = True
                for o, d, lo, hi in ((robo.x, dx, x0, x1), (robo.y, dy, y0, y1)):
                    if abs(d) < 1e-12:
                        if o < lo or o > hi:
                            ok = False
                            break
                    else:
                        t1, t2 = (lo - o) / d, (hi - o) / d
                        if t1 > t2:
                            t1, t2 = t2, t1
                        tmin, tmax = max(tmin, t1), min(tmax, t2)
                        if tmin > tmax:
                            ok = False
                            break
                if ok and tmin < melhor:
                    melhor = tmin
            scan[i] = melhor if melhor <= LIDAR_ALCANCE else np.inf
        if ruido > 0:
            finito = np.isfinite(scan)
            scan[finito] += rng.normal(0, ruido, finito.sum())
        if falhas > 0:
            scan[rng.random(360) < falhas] = 0.0
        return scan

    def desenhar(self, tela):
        for (x0, y0, x1, y1) in self.obstaculos:
            px0, py1 = para_tela(x0, y0)
            px1, py0 = para_tela(x1, y1)
            r = pygame.Rect(px0, py0, px1 - px0, py1 - py0)
            pygame.draw.rect(tela, COR_OBSTACULO, r)
            pygame.draw.rect(tela, (255, 100, 100), r, 2)


def desenhar_robo(tela, robo, scan=None, alvo=None, passo_raio=5):
    # Raios do LiDAR (esparsos, para não poluir)
    if scan is not None:
        p0 = para_tela(robo.x, robo.y)
        for i in range(0, 360, passo_raio):
            d = scan[i]
            if not np.isfinite(d) or d <= 0:
                d = LIDAR_ALCANCE if not np.isfinite(d) else 0.0
            ang = robo.theta + math.radians(i)
            p1 = para_tela(robo.x + d * math.cos(ang), robo.y + d * math.sin(ang))
            pygame.draw.line(tela, COR_RAIO, p0, p1, 1)
    # Rastro
    if len(robo.historico) > 1:
        pygame.draw.lines(tela, COR_TRAJETORIA, False, [para_tela(*p) for p in robo.historico], 2)
    # Alvo
    if alvo is not None:
        pa = para_tela(*alvo)
        pygame.draw.circle(tela, COR_ALVO, pa, 8)
        pygame.draw.circle(tela, COR_ALVO, pa, int(0.2 * ESCALA), 1)
    # Corpo + seta de direção
    pos = para_tela(robo.x, robo.y)
    pygame.draw.circle(tela, COR_ROBO, pos, int(robo.raio * ESCALA))
    frente = para_tela(robo.x + (robo.raio + 0.1) * math.cos(robo.theta),
                       robo.y + (robo.raio + 0.1) * math.sin(robo.theta))
    pygame.draw.line(tela, COR_DIRECAO, pos, frente, 3)


def desenhar_painel(tela, fonte, linhas):
    for i, txt in enumerate(linhas):
        tela.blit(fonte.render(txt, True, COR_TEXTO), (12, 10 + i * 18))


def executar(titulo, mundo, robo, decidir, alvo=None, segundos=40.0, headless=False,
             png=None, ruido=0.02, falhas=0.01, parar=None, clique_define_alvo=False, semente=1):
    """
    Loop genérico de simulação (percebe -> decide -> age), igual ao ciclo da Aula 01.

    decidir(robo, scan, alvo) -> (v, omega, texto_de_estado)
    parar(robo, alvo)         -> True para encerrar antes do tempo (opcional)
    headless=True             -> sem janela (SDL 'dummy'), salva o PNG final em `png`
    Janela aberta: ESC sai | S salva screenshot | clique esquerdo define o alvo (se habilitado)
    Retorna um dict com estatísticas para imprimir no terminal / relatório.
    """
    import os
    if headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.init()
    tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
    pygame.display.set_caption(titulo)
    clock = pygame.time.Clock()
    fonte = pygame.font.SysFont("monospace", 14)
    rng = np.random.default_rng(semente)

    dt = 1.0 / FPS
    passos_por_scan = 3          # LiDAR a 20 Hz
    t, passo = 0.0, 0
    scan = mundo.lidar(robo, ruido, falhas, rng)
    estado, v, omega = "-", 0.0, 0.0
    colisoes, em_colisao = 0, False
    contagem_estados = {}
    motivo = "tempo esgotado"
    rodando = True

    while rodando and t < segundos:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                rodando, motivo = False, "janela fechada"
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                rodando, motivo = False, "ESC"
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_s:
                nome = png or "screenshot.png"
                pygame.image.save(tela, nome)
                print(f"[screenshot salvo em {nome}]")
            elif clique_define_alvo and ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                alvo = (ev.pos[0] / ESCALA, (ALTURA_TELA - ev.pos[1]) / ESCALA)

        if passo % passos_por_scan == 0:
            scan = mundo.lidar(robo, ruido, falhas, rng)
        v, omega, estado = decidir(robo, scan, alvo)
        contagem_estados[estado] = contagem_estados.get(estado, 0) + 1
        robo.comando(v, omega)
        robo.atualizar(dt)

        bateu = mundo.colide(robo)
        if bateu and not em_colisao:
            colisoes += 1
        em_colisao = bateu

        tela.fill(COR_FUNDO)
        mundo.desenhar(tela)
        desenhar_robo(tela, robo, scan, alvo)
        desenhar_painel(tela, fonte, [
            titulo,
            f"t = {t:5.1f} s | Estado: {estado}",
            f"Pose: x={robo.x:.2f} m, y={robo.y:.2f} m, theta={math.degrees(robo.theta):.0f} graus",
            f"Comando: v={v:.2f} m/s | omega={omega:+.2f} rad/s",
            f"Colisoes: {colisoes}" + ("   [clique = novo alvo | S = screenshot | ESC = sair]" if not headless else ""),
        ])
        pygame.display.flip()

        t += dt
        passo += 1
        if parar and parar(robo, alvo):
            motivo = "objetivo alcançado"
            break
        if not headless:
            clock.tick(FPS)

    # Screenshot final (evidência para o resultados_aula05.md)
    if png:
        pygame.image.save(tela, png)
    pygame.quit()
    return {"tempo": t, "colisoes": colisoes, "motivo": motivo,
            "pose": (robo.x, robo.y, robo.theta), "estados": contagem_estados, "png": png}