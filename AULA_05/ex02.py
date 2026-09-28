# AULA 05 - AC-2 PARTE FINAL
# EXERCÍCIO 2: Nó Sensor - Processador e Filtro do Tópico /scan
#
# Como rodar (VSCode):
# 1. Criar e ativar o ambiente virtual
#    python3 -m venv venv_robotica
#    source venv_robotica/bin/activate     # Linux / Mac
#    venv_robotica\Scripts\activate        # Windows
#
# 2. Instalar as dependências leves
#    pip install numpy pygame
#
# 3. Executar
#    python ex02.py

import numpy as np

# Limites de leitura válida (enunciado)
DIST_MIN = 0.1   # m - abaixo disso é ruído/erro (inclui os 0.0 do sensor)
DIST_MAX = 5.0   # m - acima disso está fora do alcance (inclui inf)

# Setores em graus (0° = frente do robô, 90° = esquerda, 270° = direita)
# O setor da frente cruza o zero: 345..359 e 0..15
SETOR_FRENTE = list(range(345, 360)) + list(range(0, 16))
SETOR_ESQUERDA = list(range(45, 136))
SETOR_DIREITA = list(range(225, 316))


def _menor_valida(leituras, indices):
    """Menor leitura válida dentre os índices do setor. Se não houver, retorna DIST_MAX."""
    valores = leituras[indices]
    # np.isfinite descarta inf e nan; depois aplica o filtro de limiar
    validos = valores[np.isfinite(valores) & (valores >= DIST_MIN) & (valores <= DIST_MAX)]
    if validos.size == 0:
        return DIST_MAX  # setor sem leitura válida = considerado livre
    return float(validos.min())


def processar_scan(leituras_lidar):
    """
    Recebe 360 leituras (uma por grau) e devolve a menor distância válida
    de 3 setores: frente, esquerda e direita.
    Descarta: leituras < 0.1 m (inclui 0.0), > 5.0 m, inf e nan.
    """
    leituras = np.asarray(leituras_lidar, dtype=float)
    if leituras.shape != (360,):
        raise ValueError(f"Esperava 360 leituras, recebi {leituras.shape}")

    return {
        'frente': _menor_valida(leituras, SETOR_FRENTE),
        'esquerda': _menor_valida(leituras, SETOR_ESQUERDA),
        'direita': _menor_valida(leituras, SETOR_DIREITA),
    }


def gerar_scan_ruidoso(semente=42):
    """Gera um /scan sintético: sala aberta (4 m) com obstáculos e ruídos de sensor."""
    rng = np.random.default_rng(semente)
    scan = np.full(360, 4.0) + rng.normal(0, 0.02, 360)

    scan[350:360] = 1.20     # obstáculo à frente (lado -10°..-1°)
    scan[0:6] = 1.25         # obstáculo à frente (0°..5°)
    scan[60:80] = 0.80       # obstáculo à esquerda
    scan[250:270] = 2.10     # obstáculo à direita

    # Ruídos "de laser real"
    scan[[2, 100, 260, 355]] = 0.0        # leituras nulas
    scan[[10, 90, 300]] = np.inf          # sem retorno / fora de alcance
    scan[[5, 120, 230]] = 7.5             # acima do alcance máximo
    scan[[0, 45, 315]] = 0.05             # abaixo do mínimo (cegueira do sensor)
    return scan


def main():
    print("=" * 66)
    print("LAB 2 - Processador de /scan (LiDAR 360 leituras)")
    print(f"Filtro: descarta < {DIST_MIN} m ou > {DIST_MAX} m (e inf/nan)")
    print("=" * 66)

    # Teste 1: scan com ruído
    scan = gerar_scan_ruidoso()
    print("\n>>> Teste 1: scan ruidoso")
    print(f"Leituras nulas (0.0): {int(np.sum(scan == 0.0))} | inf: {int(np.sum(np.isinf(scan)))} "
          f"| > 5.0 (finitas): {int(np.sum((scan > DIST_MAX) & np.isfinite(scan)))} "
          f"| < 0.1 (não nulas): {int(np.sum((scan < DIST_MIN) & (scan > 0)))}")
    res = processar_scan(scan)
    for setor, dist in res.items():
        print(f"  {setor:<9}: {dist:.3f} m")

    # Comparação com o mínimo "ingênuo" (sem filtro) para mostrar por que o filtro importa
    ingenuo_frente = float(np.min(scan[SETOR_FRENTE]))
    print(f"\nSem filtro, o mínimo da frente seria {ingenuo_frente} m (ruído!) "
          f"- com filtro: {res['frente']:.3f} m")

    # Teste 2: ambiente totalmente livre
    print("\n>>> Teste 2: ambiente livre (tudo a 3.0 m)")
    print(" ", processar_scan(np.full(360, 3.0)))

    # Teste 3: setor sem nenhuma leitura válida
    print("\n>>> Teste 3: sensor 'cego' (só zeros) -> todos os setores caem em 5.0 m")
    print(" ", processar_scan(np.zeros(360)))

    # Teste 4: borda do setor da frente (345 e 15 entram, 344 e 16 não)
    print("\n>>> Teste 4: bordas do setor da frente")
    for ang in (344, 345, 15, 16):
        s = np.full(360, 4.0)
        s[ang] = 0.5
        f = processar_scan(s)['frente']
        print(f"  obstáculo a {ang:>3}° -> frente = {f:.1f} m ({'dentro' if f < 4.0 else 'fora'} do setor)")

    # Teste 5: entrada inválida
    print("\n>>> Teste 5: entrada com tamanho errado")
    try:
        processar_scan([1.0] * 10)
    except ValueError as e:
        print("  ValueError capturado:", e)


if __name__ == "__main__":
    main()