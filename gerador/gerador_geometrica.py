"""Gerador da fonte sintética (Parte II.1).

Gera 5·10^6 bytes independentes (fonte sem memória) com distribuição
geométrica truncada

    p_i = r^i (1 - r) / (1 - r^k),   i = 0, 1, ..., k-1

com m = (soma das matrículas) mod 100,
    k = 4 + (m mod 5),   r = 0,55 + 0,02 · ((m // 5) mod 10).

Mostra m, k, r, a entropia teórica H(X) e a entropia empírica Ĥ do arquivo.
Com --vies, estuda também como Ĥ se comporta para arquivos de 10^3 bytes
(questão III.2.2).

Uso:
    python3 gerador/gerador_geometrica.py MATRICULA [MATRICULA ...] [-o saida] [--vies]
"""

import argparse
import math
import os
import random
import statistics
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))
import frequencia  # noqa: E402


def parametros(matriculas: list[int]) -> tuple[int, int, float]:
    m = sum(matriculas) % 100
    k = 4 + (m % 5)
    r = 0.55 + 0.02 * ((m // 5) % 10)
    return m, k, r


def distribuicao(k: int, r: float) -> list[float]:
    return [r ** i * (1 - r) / (1 - r ** k) for i in range(k)]


def entropia_teorica(p: list[float]) -> float:
    return -sum(pi * math.log2(pi) for pi in p if pi > 0)


def desvio_previsto(p: list[float], n: int) -> float:
    """Desvio-padrão aproximado de Ĥ para N amostras: sqrt(Var[-log2 p(X)] / N)."""
    h = entropia_teorica(p)
    var = sum(pi * (-math.log2(pi) - h) ** 2 for pi in p if pi > 0)
    return math.sqrt(var / n)


def gerar(k: int, r: float, n: int, rng: random.Random) -> bytes:
    # sorteio i.i.d.: cada byte é independente dos anteriores, com P(i) = p_i
    return bytes(rng.choices(range(k), weights=distribuicao(k, r), k=n))


def estudo_vies(k: int, r: float, n: int = 1000, repeticoes: int = 2000, semente: int = 7) -> None:
    """Ĥ é um estimador com viés para baixo: em média, E[Ĥ] ≈ H - (k-1) / (2 N ln 2)
    (correção de Miller-Madow), e flutua de amostra para amostra com desvio-padrão
    ≈ sqrt(Var[-log2 p(X)] / N)."""
    h = entropia_teorica(distribuicao(k, r))
    rng = random.Random(semente)
    amostras = [frequencia.entropia(frequencia.bytes_count(gerar(k, r, n, rng)))
                for _ in range(repeticoes)]
    media, dp = statistics.fmean(amostras), statistics.stdev(amostras)
    print(f"\nEstudo de Ĥ com N = {n} bytes ({repeticoes} arquivos sorteados):")
    print(f"  H(X) teórica          = {h:.6f}")
    print(f"  média de Ĥ            = {media:.6f}   (viés observado {media - h:+.6f})")
    print(f"  viés previsto (M-M)   = {-(k - 1) / (2 * n * math.log(2)):+.6f}   = -(k-1)/(2 N ln 2)")
    print(f"  desvio-padrão de Ĥ    = {dp:.6f}   (previsto {desvio_previsto(distribuicao(k, r), n):.6f})")
    print(f"  menor / maior Ĥ       = {min(amostras):.6f} / {max(amostras):.6f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matriculas", type=int, nargs="+", help="matrícula(s) dos integrantes")
    ap.add_argument("-o", default=os.path.join(RAIZ, "corpus", "sintetica.bin"), help="arquivo de saída")
    ap.add_argument("--n", type=int, default=5_000_000, help="nº de bytes (padrão 5·10^6)")
    ap.add_argument("--semente", type=int, default=2026, help="semente (reprodutibilidade)")
    ap.add_argument("--vies", action="store_true", help="estuda Ĥ para arquivos de 10^3 bytes")
    args = ap.parse_args()

    m, k, r = parametros(args.matriculas)
    p = distribuicao(k, r)
    dados = gerar(k, r, args.n, random.Random(args.semente))
    with open(args.o, "wb") as f:
        f.write(dados)

    h = entropia_teorica(p)
    freq = frequencia.bytes_count(dados)
    h_emp = frequencia.entropia(freq)
    print(f"matrículas = {args.matriculas}  ->  m = {m}, k = {k}, r = {r:.2f}")
    print(f"arquivo    = {args.o} ({args.n} bytes, semente {args.semente})")
    print(f"{'i':>3s} {'p_i teórico':>12s} {'f_i/N empírico':>15s}")
    for i in range(k):
        print(f"{i:>3d} {p[i]:>12.6f} {freq[i] / args.n:>15.6f}")
    print(f"H(X) teórica = {h:.6f} bits/símbolo")
    print(f"Ĥ empírica   = {h_emp:.6f} bits/símbolo   (Ĥ - H = {h_emp - h:+.2e})")
    print(f"previsto para N = {args.n}: viés {-(k - 1) / (2 * args.n * math.log(2)):+.2e}, "
          f"desvio-padrão {desvio_previsto(p, args.n):.2e}")

    if args.vies:
        estudo_vies(k, r)


if __name__ == "__main__":
    main()
