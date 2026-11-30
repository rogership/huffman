"""Codificação e decodificação completas: junta frequencia, arvore, cabecalho
e bit para compactar um arquivo e descompactá-lo de volta ao original.

Arquivo .huff = cabeçalho (cabecalho.py) + bits codificados + zero-padding.

Nomes: os_maias.txt -> os_maias.huff (a extensão ".txt" vai no cabeçalho);
os_maias.huff -> os_maias.txt (ou os_maias.txt.dec, se o original já existir).
"""

import os
from dataclasses import dataclass

import arvore
import bit
import cabecalho
import frequencia

TAM_LOTE = 1 << 20   # codifica 1 MiB de entrada por vez (limita o uso de memória)


@dataclass
class Estatisticas:
    tamanho_original: int      # N, bytes
    simbolos_distintos: int
    entropia: float            # Ĥ, bits/símbolo
    comprimento_medio: float   # L, bits/símbolo
    tamanho_cabecalho: int     # bytes
    bits_dados: int            # bits úteis codificados (= N·L)
    bits_padding: int          # 0..7
    tamanho_compactado: int    # bytes: cabeçalho + dados + padding

    @property
    def taxa_compressao(self) -> float:
        """tamanho original / tamanho compactado."""
        return self.tamanho_original / self.tamanho_compactado


def compactar_bytes(dados: bytes, extensao: str = "") -> tuple[bytes, Estatisticas]:
    # 1) estimar a fonte: quantas vezes cada byte aparece
    freq = frequencia.bytes_count(dados)
    # 2) árvore de Huffman -> palavra-código de cada byte
    codigos = arvore.gerar_codigos(arvore.construir_arvore(freq))
    # 3) cabeçalho (permite reconstruir a mesma árvore na descompactação)
    cab = cabecalho.montar(freq, extensao)
    # 4) troca cada byte pela sua palavra-código e grava os bits
    tabela = [codigos.get(b, "") for b in range(256)]    # índice = valor do byte
    escritor = bit.BitWritter()
    for inicio in range(0, len(dados), TAM_LOTE):
        lote = dados[inicio:inicio + TAM_LOTE]
        escritor.write("".join(map(tabela.__getitem__, lote)))
    corpo, padding = escritor.fin()

    est = Estatisticas(
        tamanho_original=len(dados),
        simbolos_distintos=len(codigos),
        entropia=frequencia.entropia(freq),
        comprimento_medio=frequencia.comprimento_medio(freq, arvore.comprimentos(codigos)),
        tamanho_cabecalho=len(cab),
        bits_dados=escritor.total_bits,
        bits_padding=padding,
        tamanho_compactado=len(cab) + len(corpo),
    )
    return cab + corpo, est


def descompactar_bytes(dados: bytes) -> tuple[bytes, str]:
    """Retorna (bytes originais, extensão do arquivo original)."""
    # 1) lê N, a extensão e as frequências do cabeçalho
    n_original, freq, extensao, pos = cabecalho.ler(dados)
    if n_original == 0:
        return b"", extensao
    # 2) reconstrói a mesma árvore do compactador
    raiz = arvore.raiz_para_decodificacao(arvore.construir_arvore(freq))
    # 3) percorre os bits pela árvore até obter N símbolos
    tabela = bit.transition_table(raiz)
    return bit.decode(memoryview(dados)[pos:], tabela, n_original), extensao


def compactar(entrada: str, saida: str | None = None) -> tuple[str, Estatisticas]:
    nome, extensao = os.path.splitext(entrada)        # "os_maias", ".txt"
    saida = saida or nome + ".huff"
    with open(entrada, "rb") as f:
        dados = f.read()
    compactado, est = compactar_bytes(dados, extensao)
    with open(saida, "wb") as f:
        f.write(compactado)
    return saida, est


def descompactar(entrada: str, saida: str | None = None) -> str:
    with open(entrada, "rb") as f:
        dados = f.read()
    original, extensao = descompactar_bytes(dados)
    if saida is None:
        nome = entrada[:-5] if entrada.endswith(".huff") else entrada
        saida = nome + extensao                       # recria "os_maias.txt"
        if os.path.exists(saida):                     # não sobrescreve o original
            saida += ".dec"
    with open(saida, "wb") as f:
        f.write(original)
    return saida
