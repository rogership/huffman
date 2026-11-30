"""Compacta e descompacta cada arquivo dado, confere o SHA-256 do original
contra o do descompactado e imprime as estatísticas (Parte I, item 5).

Uso: python3 scripts/verificar_integridade.py ARQUIVO [ARQUIVO ...]
     (os .huff e .dec vão para resultados/saidas/)
"""

import hashlib
import os
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))
import codec  # noqa: E402


def sha256(caminho: str) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main(arquivos: list[str]) -> int:
    dir_saidas = os.path.join(RAIZ, "resultados", "saidas")
    os.makedirs(dir_saidas, exist_ok=True)
    falhas = 0
    print(f"{'arquivo':38s} {'N (B)':>9s} {'Ĥ':>7s} {'L':>7s} {'cab.':>5s} {'pad':>3s} "
          f"{'compact. (B)':>12s} {'taxa':>8s}  SHA-256")
    for caminho in arquivos:
        base = os.path.join(dir_saidas, os.path.basename(caminho))
        huff, est = codec.compactar(caminho, base + ".huff")
        dec = codec.descompactar(huff, base + ".dec")
        h_orig, h_dec = sha256(caminho), sha256(dec)
        ok = h_orig == h_dec
        falhas += not ok
        taxa = f"{est.taxa_compressao:.4f}" if est.tamanho_original else "-"
        print(f"{os.path.basename(caminho):38s} {est.tamanho_original:>9d} {est.entropia:>7.4f} "
              f"{est.comprimento_medio:>7.4f} {est.tamanho_cabecalho:>5d} {est.bits_padding:>3d} "
              f"{est.tamanho_compactado:>12d} {taxa:>8s}  {'igual' if ok else 'DIFERENTE'} {h_orig[:16]}…")
    print(f"\n{len(arquivos)} arquivo(s), {falhas} falha(s) de integridade.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
