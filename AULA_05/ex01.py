# AULA 05 - AC-2 PARTE FINAL
# EXERCÍCIO 1: Nó Atuador - Conversor de /cmd_vel com Saturação dos Motores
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
#    python ex01.py

import math


def converter_cmd_vel(v, omega, L=0.3, max_wheel_speed=1.5):
    """
    Converte o comando /cmd_vel (v, omega) em velocidades das rodas (v_e, v_d).

    Cinemática inversa do robô diferencial:
        v_d = v + omega * L / 2
        v_e = v - omega * L / 2

    Se alguma roda passar de max_wheel_speed (em módulo), as DUAS rodas são
    multiplicadas pelo mesmo fator. Assim a razão v_e/v_d é preservada e o robô
    faz a mesma curva (mesmo raio), só que mais devagar.
    """
    # 1. Velocidades brutas das rodas
    v_e = v - omega * L / 2.0
    v_d = v + omega * L / 2.0

    # 2. Verifica se alguma roda ultrapassa o limite (positivo ou negativo)
    maior = max(abs(v_e), abs(v_d))

    # 3. Saturação proporcional
    if maior > max_wheel_speed:
        fator = max_wheel_speed / maior
        v_e *= fator
        v_d *= fator

    return v_e, v_d


def cinematica_direta(v_e, v_d, L=0.3):
    """Volta de (v_e, v_d) para (v, omega) - usada só para conferir o resultado."""
    v = (v_d + v_e) / 2.0
    omega = (v_d - v_e) / L
    return v, omega


def main():
    L = 0.3
    LIM = 1.5

    print("=" * 66)
    print("LAB 1 - Conversor /cmd_vel -> rodas com saturação proporcional")
    print(f"L = {L} m | limite por roda = ±{LIM} m/s")
    print("=" * 66)

    # Teste pedido no enunciado
    print("\n>>> Teste do enunciado: converter_cmd_vel(1.2, 3.0)")
    v_e, v_d = converter_cmd_vel(1.2, 3.0)
    print(f"Resultado: v_e = {v_e:.4f} m/s | v_d = {v_d:.4f} m/s")
    bruto_e = 1.2 - 3.0 * L / 2
    bruto_d = 1.2 + 3.0 * L / 2
    print(f"(bruto: v_e = {bruto_e:.3f} | v_d = {bruto_d:.3f} -> v_d passou de {LIM})")
    print(f"Fator aplicado = {LIM}/{bruto_d:.2f} = {LIM / bruto_d:.4f}")

    # Bateria de testes extras
    casos = [
        ("Reto, sem saturar",          0.5,  0.0),
        ("Giro no eixo",               0.0,  2.0),
        ("Giro no eixo (saturando)",   0.0, 12.0),
        ("Curva suave",                0.8,  1.0),
        ("Enunciado (satura v_d)",     1.2,  3.0),
        ("Ré + giro (satura v_e)",    -1.2,  3.0),
        ("Só linear acima do limite",  2.0,  0.0),
    ]

    print("\n>>> Bateria de testes")
    print(f"{'Caso':<28}{'v':>6}{'omega':>7} |{'v_e':>9}{'v_d':>9} |{'v_rec':>8}{'w_rec':>8} | ok?")
    print("-" * 92)
    todos_ok = True
    for nome, v, w in casos:
        v_e, v_d = converter_cmd_vel(v, w)
        v_rec, w_rec = cinematica_direta(v_e, v_d)
        # nenhuma roda pode passar do limite
        ok = abs(v_e) <= LIM + 1e-9 and abs(v_d) <= LIM + 1e-9
        # se não saturou, o comando recuperado tem que ser igual ao pedido
        saturou = max(abs(v - w * L / 2), abs(v + w * L / 2)) > LIM
        if not saturou:
            ok = ok and math.isclose(v_rec, v, abs_tol=1e-9) and math.isclose(w_rec, w, abs_tol=1e-9)
        todos_ok &= ok
        print(f"{nome:<28}{v:>6.2f}{w:>7.2f} |{v_e:>9.4f}{v_d:>9.4f} |{v_rec:>8.3f}{w_rec:>8.3f} | {'OK' if ok else 'ERRO'}")

    print("\nObservação: quando satura, v_rec e w_rec ficam menores que o pedido, mas a")
    print("razão entre as rodas é a mesma (mesmo raio de curva). Isso é a saturação proporcional.")
    print("\nRESULTADO FINAL:", "todos os testes passaram." if todos_ok else "há testes falhando.")


if __name__ == "__main__":
    main()