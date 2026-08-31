# %%
import os
import sys
import math

MODO_HEADLESS = sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
if MODO_HEADLESS:
	os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import numpy as np
import imageio.v2 as imageio

LARGURA, ALTURA = 700, 500
FPS = 60
DT = 1.0 / FPS

OMEGA_ALVO = 0.5
ANGULO_ALVO = math.pi / 2
LARGURA_EIXO = 40.0

COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_FRENTE = (255, 50, 50)
COR_REF = (90, 100, 115)
COR_TEXTO = (220, 220, 220)
COR_DESTAQUE = (255, 215, 0)

BASE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
PASTA = os.path.join(BASE, "frames", "lab02")
os.makedirs(PASTA, exist_ok=True)

tempo_teorico = ANGULO_ALVO / OMEGA_ALVO
print(f"Modo headless     : {MODO_HEADLESS}")
print(f"Delta theta alvo  : {ANGULO_ALVO:.4f} rad ({math.degrees(ANGULO_ALVO):.1f} graus)")
print(f"Velocidade angular: {OMEGA_ALVO:.2f} rad/s")
print(f"Tempo teorico     : {tempo_teorico:.4f} s")


# %%
class PublicadorCmdVel:
	def __init__(self, topico="/cmd_vel"):
		self.topico = topico
		self.inscritos = []
		self.historico = []

	def inscrever(self, callback):
		self.inscritos.append(callback)

	def publicar(self, linear_x, angular_z, carimbo):
		msg = {"linear": {"x": float(linear_x)}, "angular": {"z": float(angular_z)}}
		self.historico.append((carimbo, float(linear_x), float(angular_z)))
		for callback in self.inscritos:
			callback(msg)
		return msg

	def total_mensagens(self):
		return len(self.historico)


# %%
class RoboDiferencial:
	def __init__(self, x, y, theta=0.0, largura_eixo=LARGURA_EIXO):
		self.x = float(x)
		self.y = float(y)
		self.theta = float(theta)
		self.L = float(largura_eixo)
		self.v = 0.0
		self.w = 0.0

	def callback_cmd_vel(self, msg):
		self.v = msg["linear"]["x"]
		self.w = msg["angular"]["z"]

	def velocidades_rodas(self):
		v_esq = self.v - (self.w * self.L) / 2.0
		v_dir = self.v + (self.w * self.L) / 2.0
		return v_esq, v_dir

	def atualizar(self, dt):
		self.x += self.v * math.cos(self.theta) * dt
		self.y += self.v * math.sin(self.theta) * dt
		self.theta += self.w * dt


# %%
pygame.init()
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("LAB-2 Rotacao in-place 90 graus")
relogio = pygame.time.Clock()
fonte = pygame.font.Font(None, 22)
fonte_titulo = pygame.font.Font(None, 26)


def para_tela(x, y):
	return int(x), int(ALTURA - y)


def desenhar(robo, tempo, v_esq, v_dir):
	tela.fill(COR_FUNDO)
	centro = para_tela(robo.x, robo.y)

	pygame.draw.circle(tela, COR_REF, centro, 120, 1)
	for ang, rotulo in [(0.0, "0 graus"), (ANGULO_ALVO, "alvo 90 graus")]:
		px = robo.x + 120 * math.cos(ang)
		py = robo.y + 120 * math.sin(ang)
		pygame.draw.line(tela, COR_REF, centro, para_tela(px, py), 1)
		tela.blit(fonte.render(rotulo, True, COR_REF), para_tela(px + 8, py + 20))

	pygame.draw.circle(tela, COR_ROBO, centro, 26)
	fx = robo.x + 55 * math.cos(robo.theta)
	fy = robo.y + 55 * math.sin(robo.theta)
	pygame.draw.line(tela, COR_FRENTE, centro, para_tela(fx, fy), 4)

	linhas = [
		f"t       = {tempo:6.3f} s",
		f"theta   = {math.degrees(robo.theta):7.2f} graus",
		f"pose    = ({robo.x:.2f}, {robo.y:.2f})",
		f"cmd_vel = v {robo.v:.2f} m/s | w {robo.w:.2f} rad/s",
		f"rodas   = vL {v_esq:7.2f} | vR {v_dir:7.2f}",
	]
	tela.blit(fonte_titulo.render("LAB-2 Rotacao in-place 90 graus", True, COR_DESTAQUE), (20, 18))
	for i, linha in enumerate(linhas):
		tela.blit(fonte.render(linha, True, COR_TEXTO), (20, 52 + i * 22))

	pygame.display.flip()


# %%
robo = RoboDiferencial(LARGURA / 2, ALTURA / 2, theta=0.0)
publicador = PublicadorCmdVel("/cmd_vel")
publicador.inscrever(robo.callback_cmd_vel)

pose_inicial = (robo.x, robo.y, robo.theta)
tempo = 0.0
passo = 0
quadros = []
log = []
rodando = True

while rodando and robo.theta < ANGULO_ALVO:
	for evento in pygame.event.get():
		if evento.type == pygame.QUIT:
			rodando = False

	restante = ANGULO_ALVO - robo.theta
	omega = min(OMEGA_ALVO, restante / DT)
	publicador.publicar(0.0, omega, tempo)
	v_esq, v_dir = robo.velocidades_rodas()
	robo.atualizar(DT)
	tempo += DT
	passo += 1

	desenhar(robo, tempo, v_esq, v_dir)
	relogio.tick(FPS)

	if passo % 15 == 0 or robo.theta >= ANGULO_ALVO:
		caminho = os.path.join(PASTA, f"frame_{len(quadros):03d}.png")
		pygame.image.save(tela, caminho)
		quadros.append(caminho)
		log.append((tempo, math.degrees(robo.theta), v_esq, v_dir))

publicador.publicar(0.0, 0.0, tempo)
v_esq, v_dir = robo.velocidades_rodas()
desenhar(robo, tempo, v_esq, v_dir)
caminho_final = os.path.join(PASTA, "final.png")
pygame.image.save(tela, caminho_final)
quadros.append(caminho_final)
pygame.time.wait(2000)

imageio.mimsave(os.path.join(PASTA, "lab02.gif"), [imageio.imread(q) for q in quadros], duration=0.18)
print(f"{len(quadros)} quadros salvos em {PASTA}")


# %%
print("=== TABELA DE EVOLUCAO ===")
print(f"{'t (s)':>8} {'theta (deg)':>12} {'vL':>9} {'vR':>9}")
for t, ang, vl, vr in log:
	print(f"{t:8.3f} {ang:12.2f} {vl:9.2f} {vr:9.2f}")

erro_ang = math.degrees(robo.theta - ANGULO_ALVO)
dx = robo.x - pose_inicial[0]
dy = robo.y - pose_inicial[1]

print("\n=== VALIDACAO FINAL ===")
print(f"Tempo teorico            : {tempo_teorico:.4f} s")
print(f"Tempo simulado           : {tempo:.4f} s")
print(f"Theta final              : {math.degrees(robo.theta):.4f} graus")
print(f"Erro angular             : {erro_ang:.6f} graus")
print(f"Deslocamento (dx, dy)    : ({dx:.6f}, {dy:.6f}) px")
print(f"Mensagens em /cmd_vel    : {publicador.total_mensagens()}")
print(f"Ultima mensagem publicada: v={publicador.historico[-1][1]:.2f} w={publicador.historico[-1][2]:.2f}")

try:
	from IPython.display import Image, display
	display(Image(filename=caminho_final))
except Exception:
	print(f"Imagem final salva em: {caminho_final}")

pygame.quit()