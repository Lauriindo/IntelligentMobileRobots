# %%
import os
import sys
import math

MODO_HEADLESS = sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
if MODO_HEADLESS:
	os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import numpy as np
import imageio.v2 as imageio

LARGURA, ALTURA = 900, 650
FPS = 60
DT = 1.0 / FPS
TEMPO_TOTAL = 12.0

ANGULOS_SENSORES = [math.radians(a) for a in (-60.0, -30.0, 0.0, 30.0, 60.0)]
ROTULOS_SENSORES = ["-60", "-30", "  0", "+30", "+60"]
ALCANCE_MAX = 200.0
RUIDO_MEDIA = 0.0
RUIDO_SIGMA = 2.0
RUIDO_EM_LEITURA_LIVRE = False
SEMENTE = 42
AMPLITUDE_VARREDURA = 1.1
FREQUENCIA_VARREDURA = 2.2

COR_FUNDO = (20, 24, 30)
COR_ROBO = (0, 200, 255)
COR_FRENTE = (255, 50, 50)
COR_OBSTACULO = (180, 50, 50)
COR_BORDA_OBSTACULO = (255, 100, 100)
COR_RAIO_LIVRE = (0, 255, 100)
COR_RAIO_COLISAO = (255, 200, 0)
COR_TEXTO = (220, 220, 220)
COR_DESTAQUE = (255, 215, 0)
COR_PAINEL = (35, 42, 52)

BASE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
PASTA = os.path.join(BASE, "frames", "lab03")
os.makedirs(PASTA, exist_ok=True)

np.random.seed(SEMENTE)

print(f"Modo headless   : {MODO_HEADLESS}")
print(f"Feixes          : {len(ANGULOS_SENSORES)} em {[r.strip() for r in ROTULOS_SENSORES]} graus")
print(f"Alcance maximo  : {ALCANCE_MAX:.1f} px")
print(f"Ruido gaussiano : media {RUIDO_MEDIA:.1f} px, sigma {RUIDO_SIGMA:.1f} px")
print(f"Semente         : {SEMENTE}")


# %%
def intersecao_raio_retangulo(ox, oy, dx, dy, retangulo, alcance):
	t_entrada = 0.0
	t_saida = alcance
	eixos = (
		(ox, dx, float(retangulo.left), float(retangulo.right)),
		(oy, dy, float(retangulo.top), float(retangulo.bottom)),
	)
	for origem, direcao, limite_min, limite_max in eixos:
		if abs(direcao) < 1e-9:
			if origem < limite_min or origem > limite_max:
				return None
			continue
		t1 = (limite_min - origem) / direcao
		t2 = (limite_max - origem) / direcao
		if t1 > t2:
			t1, t2 = t2, t1
		t_entrada = max(t_entrada, t1)
		t_saida = min(t_saida, t2)
		if t_entrada > t_saida:
			return None
	return t_entrada


def intersecao_raio_paredes(ox, oy, dx, dy, alcance):
	candidatos = []
	if dx > 1e-9:
		candidatos.append((LARGURA - ox) / dx)
	elif dx < -1e-9:
		candidatos.append((0.0 - ox) / dx)
	if dy > 1e-9:
		candidatos.append((ALTURA - oy) / dy)
	elif dy < -1e-9:
		candidatos.append((0.0 - oy) / dy)
	validos = [t for t in candidatos if 0.0 <= t <= alcance]
	return min(validos) if validos else None


class ModuloSensorial:
	def __init__(self, angulos, alcance, sigma, media=0.0, ruido_em_livre=False):
		self.angulos = list(angulos)
		self.alcance = float(alcance)
		self.sigma = float(sigma)
		self.media = float(media)
		self.ruido_em_livre = bool(ruido_em_livre)
		self.leituras_reais = [self.alcance] * len(self.angulos)
		self.leituras_ruidosas = [self.alcance] * len(self.angulos)
		self.detectou = [False] * len(self.angulos)

	def medir(self, x, y, theta, obstaculos):
		self.leituras_reais = []
		self.leituras_ruidosas = []
		self.detectou = []
		for beta in self.angulos:
			angulo = theta + beta
			dx = math.cos(angulo)
			dy = math.sin(angulo)
			distancia = self.alcance
			atingiu = False

			t_parede = intersecao_raio_paredes(x, y, dx, dy, self.alcance)
			if t_parede is not None and t_parede < distancia:
				distancia = t_parede
				atingiu = True

			for retangulo in obstaculos:
				t_obs = intersecao_raio_retangulo(x, y, dx, dy, retangulo, self.alcance)
				if t_obs is not None and t_obs < distancia:
					distancia = t_obs
					atingiu = True

			if atingiu or self.ruido_em_livre:
				medida = distancia + np.random.normal(self.media, self.sigma)
				medida = float(np.clip(medida, 0.0, self.alcance))
			else:
				medida = distancia

			self.leituras_reais.append(distancia)
			self.leituras_ruidosas.append(medida)
			self.detectou.append(atingiu)
		return self.leituras_ruidosas


# %%
pygame.init()
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("LAB-3 Percepcao com 5 feixes e ruido gaussiano")
relogio = pygame.time.Clock()
fonte = pygame.font.Font(None, 20)
fonte_raio = pygame.font.Font(None, 19)
fonte_titulo = pygame.font.Font(None, 27)

obstaculos = [
	pygame.Rect(390, 240, 120, 170),
	pygame.Rect(250, 280, 90, 70),
	pygame.Rect(560, 260, 100, 80),
	pygame.Rect(60, 60, 120, 70),
	pygame.Rect(720, 70, 140, 80),
	pygame.Rect(60, 500, 130, 100),
	pygame.Rect(740, 520, 120, 90),
]


def desenhar_cena(x, y, theta, sensor, tempo):
	tela.fill(COR_FUNDO)

	for retangulo in obstaculos:
		pygame.draw.rect(tela, COR_OBSTACULO, retangulo)
		pygame.draw.rect(tela, COR_BORDA_OBSTACULO, retangulo, 2)

	for i, beta in enumerate(sensor.angulos):
		angulo = theta + beta
		distancia = sensor.leituras_ruidosas[i]
		fim_x = x + distancia * math.cos(angulo)
		fim_y = y + distancia * math.sin(angulo)
		cor = COR_RAIO_COLISAO if sensor.detectou[i] else COR_RAIO_LIVRE
		pygame.draw.line(tela, cor, (int(x), int(y)), (int(fim_x), int(fim_y)), 2)
		pygame.draw.circle(tela, cor, (int(fim_x), int(fim_y)), 4)

		texto = fonte_raio.render(f"{distancia:.1f}", True, cor)
		rotulo_x = int(fim_x + 10 * math.cos(angulo)) - texto.get_width() // 2
		rotulo_y = int(fim_y + 10 * math.sin(angulo)) - texto.get_height() // 2
		rotulo_x = max(4, min(LARGURA - texto.get_width() - 4, rotulo_x))
		rotulo_y = max(4, min(ALTURA - texto.get_height() - 4, rotulo_y))
		fundo = pygame.Rect(rotulo_x - 3, rotulo_y - 2, texto.get_width() + 6, texto.get_height() + 4)
		pygame.draw.rect(tela, COR_FUNDO, fundo)
		tela.blit(texto, (rotulo_x, rotulo_y))

	pygame.draw.circle(tela, COR_ROBO, (int(x), int(y)), 16)
	pygame.draw.line(tela, COR_FRENTE, (int(x), int(y)), (int(x + 26 * math.cos(theta)), int(y + 26 * math.sin(theta))), 3)

	painel = pygame.Rect(14, 14, 330, 176)
	pygame.draw.rect(tela, COR_PAINEL, painel)
	pygame.draw.rect(tela, COR_DESTAQUE, painel, 1)
	tela.blit(fonte_titulo.render("LAB-3 Modulo sensorial", True, COR_DESTAQUE), (24, 22))
	tela.blit(fonte.render(f"t = {tempo:5.2f} s   pose = ({x:.0f}, {y:.0f}, {math.degrees(theta):6.1f} deg)", True, COR_TEXTO), (24, 50))
	tela.blit(fonte.render(f"{'feixe':>6} {'real':>9} {'ruido':>9} {'erro':>8}", True, COR_DESTAQUE), (24, 74))
	for i, rotulo in enumerate(ROTULOS_SENSORES):
		real = sensor.leituras_reais[i]
		ruidosa = sensor.leituras_ruidosas[i]
		linha = f"{rotulo:>6} {real:9.2f} {ruidosa:9.2f} {ruidosa - real:8.2f}"
		cor = COR_RAIO_COLISAO if sensor.detectou[i] else COR_RAIO_LIVRE
		tela.blit(fonte.render(linha, True, cor), (24, 96 + i * 18))

	pygame.display.flip()


# %%
sensor = ModuloSensorial(ANGULOS_SENSORES, ALCANCE_MAX, RUIDO_SIGMA, RUIDO_MEDIA, RUIDO_EM_LEITURA_LIVRE)

centro_x, centro_y = LARGURA / 2, ALTURA / 2
raio_x, raio_y = 290.0, 195.0
velocidade_angular_trajetoria = 0.5


def pose_trajetoria(t):
	fase = velocidade_angular_trajetoria * t
	x = centro_x + raio_x * math.cos(fase)
	y = centro_y + raio_y * math.sin(fase)
	theta = math.atan2(raio_y * math.cos(fase), -raio_x * math.sin(fase))
	theta += AMPLITUDE_VARREDURA * math.sin(FREQUENCIA_VARREDURA * t)
	return x, y, theta


invasoes = 0
folga_minima = float("inf")
for k in range(2000):
	tx, ty, _ = pose_trajetoria(k * TEMPO_TOTAL / 2000.0)
	for retangulo in obstaculos:
		if retangulo.collidepoint(tx, ty):
			invasoes += 1
		dist_x = max(retangulo.left - tx, 0.0, tx - retangulo.right)
		dist_y = max(retangulo.top - ty, 0.0, ty - retangulo.bottom)
		folga_minima = min(folga_minima, math.hypot(dist_x, dist_y))

print(f"Verificacao da trajetoria: {invasoes} invasoes, folga minima {folga_minima:.2f} px")
if invasoes > 0:
	print("ATENCAO: a trajetoria atravessa obstaculos, as leituras cairao para zero")

tempo = 0.0
passo = 0
quadros = []
amostras_ruido = []
historico = []
rodando = True

while rodando and tempo < TEMPO_TOTAL:
	for evento in pygame.event.get():
		if evento.type == pygame.QUIT:
			rodando = False

	x, y, theta = pose_trajetoria(tempo)

	sensor.medir(x, y, theta, obstaculos)

	for i in range(len(sensor.angulos)):
		saturou = sensor.leituras_ruidosas[i] <= 0.0 or sensor.leituras_ruidosas[i] >= ALCANCE_MAX
		if sensor.detectou[i] and not saturou:
			amostras_ruido.append(sensor.leituras_ruidosas[i] - sensor.leituras_reais[i])

	desenhar_cena(x, y, theta, sensor, tempo)
	relogio.tick(FPS)

	if passo % 12 == 0:
		caminho = os.path.join(PASTA, f"frame_{len(quadros):03d}.png")
		pygame.image.save(tela, caminho)
		quadros.append(caminho)
		historico.append((tempo, list(sensor.leituras_reais), list(sensor.leituras_ruidosas)))

	tempo += DT
	passo += 1

caminho_final = os.path.join(PASTA, "final.png")
pygame.image.save(tela, caminho_final)
quadros.append(caminho_final)

imageio.mimsave(os.path.join(PASTA, "lab03.gif"), [imageio.imread(q) for q in quadros], duration=0.12)
print(f"{len(quadros)} quadros salvos em {PASTA}")


# %%
print("=== LEITURA INSTANTANEA (ultimo passo) ===")
print(f"{'feixe (deg)':>12} {'real (px)':>11} {'ruidosa (px)':>13} {'erro (px)':>11} {'estado':>10}")
for i, rotulo in enumerate(ROTULOS_SENSORES):
	real = sensor.leituras_reais[i]
	ruidosa = sensor.leituras_ruidosas[i]
	estado = "obstaculo" if sensor.detectou[i] else "livre"
	print(f"{rotulo.strip():>12} {real:11.2f} {ruidosa:13.2f} {ruidosa - real:11.2f} {estado:>10}")

amostras = np.array(amostras_ruido)
print("\n=== VALIDACAO DO RUIDO GAUSSIANO ===")
print(f"Amostras validas     : {amostras.size} (saturadas em 0 ou {ALCANCE_MAX:.0f} px descartadas)")
print(f"Media esperada       : {RUIDO_MEDIA:.4f} px")
print(f"Media medida         : {amostras.mean():.4f} px")
print(f"Sigma esperado       : {RUIDO_SIGMA:.4f} px")
print(f"Sigma medido         : {amostras.std(ddof=1):.4f} px")
print(f"Erro absoluto maximo : {np.abs(amostras).max():.4f} px")

print("\n=== AMOSTRAGEM TEMPORAL (leituras ruidosas) ===")
print(f"{'t (s)':>7} " + " ".join(f"{r.strip():>8}" for r in ROTULOS_SENSORES))
for t, _reais, ruidosas in historico[::5]:
	print(f"{t:7.2f} " + " ".join(f"{d:8.2f}" for d in ruidosas))

try:
	from IPython.display import Image, display
	display(Image(filename=caminho_final))
except Exception:
	print(f"\nImagem final salva em: {caminho_final}")

pygame.quit()