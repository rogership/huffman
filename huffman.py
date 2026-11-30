"""Compactador/descompactador por codificação de Huffman (interface de linha de comando).

Ponto de entrada do programa: lê as opções e chama o codec.

Uso:
    python3 huffman.py -c os_maias.txt     -> gera os_maias.huff e mostra Ĥ, L e a taxa de compressão
    python3 huffman.py -d os_maias.huff    -> reconstrói os_maias.txt

A extensão do original (".txt") é gravada no cabeçalho do .huff.
Opcional: -o <caminho> escolhe o arquivo de saída. Sem -o, a descompactação
grava em <nome> + extensão original; se esse arquivo já existir, grava em
os_maias.txt.dec, para não sobrescrever o original (e permitir comparar os dois).
Atenção: nina.bmp e nina.jpg gerariam o mesmo nina.huff; use -o num deles.
"""

import argparse
import os
import sys
import time

# os módulos do compactador ficam em src/
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import codec  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="huffman",
        description="Compactador/descompactador de arquivos por codificação de Huffman.")
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("-c", dest="compactar", metavar="ARQUIVO", help="compacta ARQUIVO")
    modo.add_argument("-d", dest="descompactar", metavar="ARQUIVO.huff", help="descompacta ARQUIVO.huff")
    parser.add_argument("-o", dest="saida", metavar="SAIDA", help="caminho do arquivo de saída")
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    try:
        if args.compactar:
            saida, est = codec.compactar(args.compactar, args.saida)
            dt = time.perf_counter() - t0
            taxa = f"{est.taxa_compressao:.4f}" if est.tamanho_original else "0 (arquivo vazio)"
            print(f"arquivo compactado: {saida}")
            print(f"entropia estimada  Ĥ = {est.entropia:.6f} bits/símbolo")
            print(f"comprimento médio  L = {est.comprimento_medio:.6f} bits/símbolo")
            print(f"taxa de compressão   = {taxa}")
            print(f"  (original {est.tamanho_original} B, compactado {est.tamanho_compactado} B: "
                  f"cabeçalho {est.tamanho_cabecalho} B, dados {est.bits_dados} bits, "
                  f"padding {est.bits_padding} bits; {est.simbolos_distintos} símbolos distintos; "
                  f"{dt:.2f} s)")
        else:
            saida = codec.descompactar(args.descompactar, args.saida)
            print(f"arquivo descompactado: {saida} ({time.perf_counter() - t0:.2f} s)")
    except (OSError, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
