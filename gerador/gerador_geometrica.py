"""Gerador da fonte sintética (Parte II.1).

Gera 5*10^6 bytes independentes com distribuição geométrica truncada
    p_i = r^i (1 - r) / (1 - r^k),  i = 0, ..., k-1
com m = (soma das matrículas) mod 100,
    k = 4 + (m mod 5),  r = 0,55 + 0,02 * ((m // 5) mod 10)
e calcula a entropia teórica H(X).
"""
