"""Gera os quatro casos de borda da Parte I, item 4, em corpus/casos_borda/:
(a) arquivo vazio; (b) um único byte; (c) um único símbolo repetido 10^6 vezes;
(d) os 256 valores de byte com frequências muito próximas.

Uso: python3 scripts/gerar_casos_borda.py
"""

import os
import random

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "corpus", "casos_borda")


def casos() -> dict[str, bytes]:
    rng = random.Random(2026)   # semente fixa: os arquivos são sempre os mesmos
    # (d) cada valor de byte aparece 4096 + U{0..15} vezes, em ordem embaralhada:
    #     as frequências relativas diferem entre si em menos de 0,4 %
    d = bytearray()
    for b in range(256):
        d += bytes([b]) * (4096 + rng.randrange(16))
    rng.shuffle(d)
    return {
        "a_vazio.bin": b"",
        "b_um_byte.bin": b"A",
        "c_simbolo_unico_1e6.bin": b"a" * 10**6,
        "d_256_simbolos_quase_uniformes.bin": bytes(d),
    }


def main():
    os.makedirs(DIR, exist_ok=True)
    for nome, conteudo in casos().items():
        with open(os.path.join(DIR, nome), "wb") as f:
            f.write(conteudo)
        print(f"{nome:38s} {len(conteudo):>9d} bytes")


if __name__ == "__main__":
    main()
