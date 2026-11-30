"""Roda todos os experimentos do corpus (Partes II e III).

Para cada arquivo: compacta, descompacta, confere byte a byte pelo SHA-256 e
registra as estatísticas. Gera em resultados/:

    tabela_III1.md     tabela III.1 do relatório (com a verificação SHA-256)
    tabela.csv         todas as colunas numéricas
    integridade.csv    SHA-256 completos do original e do descompactado
    perdas.md          decomposição das perdas em bytes (questão III.2.3)
    estrutura.md       Ĥ de ordem 0 e 1, DEFLATE e PNG (questões III.2.6 e III.2.7)
    saidas/            os .huff e os descompactados (não versionados)

Uso (da raiz do projeto):
    python3 scripts/rodar_corpus.py                 # corpus padrão
    python3 scripts/rodar_corpus.py ARQ [ARQ ...]   # arquivos escolhidos
"""

import csv
import glob
import hashlib
import math
import os
import platform
import shutil
import subprocess
import sys
import time
import zlib

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import codec  # noqa: E402
import frequencia  # noqa: E402

CORPUS = os.path.join(RAIZ, "corpus")
RESULTADOS = os.path.join(RAIZ, "resultados")
SAIDAS = os.path.join(RESULTADOS, "saidas")

# corpus padrão, na ordem do enunciado (II.1, II.2.1 a II.2.4, casos de borda)
PADRAO = ["sintetica.bin", "os_maias.txt", "nina.bmp", "audio.wav", "nina.jpg",
          "casos_borda/a_vazio.bin", "casos_borda/b_um_byte.bin",
          "casos_borda/c_simbolo_unico_1e6.bin", "casos_borda/d_256_simbolos_quase_uniformes.bin"]


def sha256(caminho: str) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def entropia_ordem1(dados: bytes) -> float:
    """Ĥ(X_n | X_{n-1}): entropia condicional dado o byte anterior, estimada pelos
    pares consecutivos. Mede quanto a fonte tem de memória: se Ĥ1 << Ĥ0, o byte
    anterior ajuda a prever o próximo, e um modelo sem memória (Huffman por byte)
    desperdiça essa estrutura."""
    if len(dados) < 2:
        return 0.0
    pares = [0] * 65536
    for a, b in zip(dados, dados[1:]):
        pares[(a << 8) | b] += 1
    n = len(dados) - 1
    h = 0.0
    for a in range(256):
        linha = pares[a << 8:(a + 1) << 8]
        na = sum(linha)
        for f in linha:
            if f:
                h -= f / n * math.log2(f / na)
    return h


def tamanho_png(bmp: str) -> int | None:
    """Converte o BMP em PNG (compressão máxima) com o ImageMagick e retorna o tamanho."""
    magick = shutil.which("magick")
    if magick is None:
        return None
    png = os.path.join(SAIDAS, os.path.basename(bmp) + ".png")
    subprocess.run([magick, bmp, "-define", "png:compression-level=9", png], check=True)
    return os.path.getsize(png)


def main(argv: list[str]) -> int:
    os.makedirs(SAIDAS, exist_ok=True)
    if argv:
        arquivos = argv
    else:
        arquivos = [os.path.join(CORPUS, a) for a in PADRAO if os.path.exists(os.path.join(CORPUS, a))]
        faltando = [a for a in PADRAO if not os.path.exists(os.path.join(CORPUS, a))]
        if faltando:
            print(f"aviso: fora do corpus por não existirem: {', '.join(faltando)}")

    linhas = []
    for caminho in arquivos:
        nome = os.path.basename(caminho)
        huff = os.path.join(SAIDAS, nome + ".huff")
        dec = os.path.join(SAIDAS, nome)                 # o descompactado tem o nome do original
        t0 = time.perf_counter()
        _, est = codec.compactar(caminho, huff)
        t1 = time.perf_counter()
        codec.descompactar(huff, dec)
        t2 = time.perf_counter()
        h_orig, h_dec = sha256(caminho), sha256(dec)

        with open(caminho, "rb") as f:
            dados = f.read()
        n, H, L = est.tamanho_original, est.entropia, est.comprimento_medio
        deflate = len(zlib.compress(dados, 9))
        linhas.append({
            "arquivo": nome,
            "N_B": n,
            "simbolos": est.simbolos_distintos,
            "H": H,
            "L": L,
            "cabecalho_B": est.tamanho_cabecalho,
            "padding_bits": est.bits_padding,
            "compactado_B": est.tamanho_compactado,
            "taxa": n / est.tamanho_compactado if n else None,
            "L_sobre_H": L / H if H > 0 else None,
            "8_sobre_L": 8 / L if L else None,
            "8_sobre_H": 8 / H if H > 0 else None,
            # III.2.3: tamanho compactado = ideal N·Ĥ/8 + redundância + padding + cabeçalho
            "ideal_B": n * H / 8,
            "perda_redundancia_B": n * (L - H) / 8,
            "perda_padding_B": est.bits_padding / 8,
            "perda_cabecalho_B": est.tamanho_cabecalho,
            "H1": entropia_ordem1(dados),
            "deflate9_B": deflate,
            "taxa_deflate9": n / deflate if n else None,
            "png_B": tamanho_png(caminho) if nome.lower().endswith(".bmp") else None,
            "sha256_original": h_orig,
            "sha256_descompactado": h_dec,
            "integro": h_orig == h_dec,
            "t_compactar_s": t1 - t0,
            "t_descompactar_s": t2 - t1,
        })
        r = linhas[-1]
        taxa = f"{r['taxa']:.4f}" if r["taxa"] else "-"
        print(f"{'OK    ' if r['integro'] else 'FALHOU'} {nome:38s} N={n:>9d}  Ĥ={H:.4f}  L={L:.4f}  "
              f"taxa={taxa:>7s}  ({t1 - t0:.1f} s / {t2 - t1:.1f} s)")

    escrever_resultados(linhas)
    falhas = [r["arquivo"] for r in linhas if not r["integro"]]
    print(f"\n{len(linhas)} arquivo(s), {len(falhas)} falha(s) de integridade. Resultados em {RESULTADOS}/")
    return 1 if falhas else 0


def fmt(x, casas=4) -> str:
    return "–" if x is None else f"{x:.{casas}f}"


def escrever_resultados(linhas: list[dict]) -> None:
    with open(os.path.join(RESULTADOS, "tabela.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    with open(os.path.join(RESULTADOS, "integridade.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arquivo", "tamanho_B", "sha256_original", "sha256_descompactado", "resultado"])
        for r in linhas:
            w.writerow([r["arquivo"], r["N_B"], r["sha256_original"], r["sha256_descompactado"],
                        "idêntico" if r["integro"] else "DIFERENTE"])

    ambiente = f"Python {platform.python_version()}, {platform.system()} {platform.release()}"
    with open(os.path.join(RESULTADOS, "tabela_III1.md"), "w", encoding="utf-8") as f:
        f.write(f"<!-- gerado por scripts/rodar_corpus.py em {time.strftime('%Y-%m-%d %H:%M')} ({ambiente}) -->\n")
        f.write("| Arquivo | Tamanho original (B) | Ĥ (bits/símb.) | L (bits/símb.) | Cabeçalho (B) "
                "| Total compactado (B) | Taxa | L/Ĥ | SHA-256 |\n")
        f.write("|---|---:|---:|---:|---:|---:|---:|---:|:-:|\n")
        for r in linhas:
            f.write(f"| {r['arquivo']} | {r['N_B']} | {fmt(r['H'])} | {fmt(r['L'])} | {r['cabecalho_B']} "
                    f"| {r['compactado_B']} | {fmt(r['taxa'])} | {fmt(r['L_sobre_H'])} "
                    f"| {'idêntico' if r['integro'] else 'DIFERENTE'} |\n")

    with open(os.path.join(RESULTADOS, "perdas.md"), "w", encoding="utf-8") as f:
        f.write("Tamanho compactado = N·Ĥ/8 (ideal) + N·(L−Ĥ)/8 (redundância) + padding/8 + cabeçalho\n\n")
        f.write("| Arquivo | Ideal N·Ĥ/8 (B) | (iii) Redundância (B) | (ii) Padding (B) | (i) Cabeçalho (B) "
                "| Compactado (B) | 8/Ĥ | 8/L | Taxa |\n")
        f.write("|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for r in linhas:
            f.write(f"| {r['arquivo']} | {r['ideal_B']:.1f} | {r['perda_redundancia_B']:.1f} "
                    f"| {r['perda_padding_B']:.3f} | {r['perda_cabecalho_B']} | {r['compactado_B']} "
                    f"| {fmt(r['8_sobre_H'])} | {fmt(r['8_sobre_L'])} | {fmt(r['taxa'])} |\n")

    with open(os.path.join(RESULTADOS, "estrutura.md"), "w", encoding="utf-8") as f:
        f.write("Ordenado pela taxa do Huffman. Ĥ0 = entropia por byte (o que o Huffman usa); "
                "Ĥ1 = Ĥ(Xn | Xn−1), entropia dado o byte anterior (memória de 1 byte); "
                "DEFLATE = zlib nível 9 (o algoritmo do ZIP/gzip/PNG).\n\n")
        f.write("| Arquivo | Ĥ0 | Ĥ1 | Ĥ0 − Ĥ1 | Taxa Huffman | Taxa DEFLATE | Taxa PNG |\n")
        f.write("|---|---:|---:|---:|---:|---:|---:|\n")
        ordenadas = sorted([r for r in linhas if r["taxa"]], key=lambda r: -r["taxa"])
        for r in ordenadas:
            png = fmt(r["N_B"] / r["png_B"]) if r["png_B"] else ""
            f.write(f"| {r['arquivo']} | {fmt(r['H'])} | {fmt(r['H1'])} | {fmt(r['H'] - r['H1'])} "
                    f"| {fmt(r['taxa'])} | {fmt(r['taxa_deflate9'])} | {png} |\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
