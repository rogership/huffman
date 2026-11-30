"""Cabeçalho gravado no início de cada arquivo compactado: as informações
necessárias para que a descompactação reconstrua a árvore do código e saiba
onde os dados úteis terminam (ignorando o zero-padding).

Layout (inteiros em big-endian):

    offset  tam.  campo
    0       4     assinatura b"HUF1"
    4       8     N = tamanho do arquivo original em bytes (uint64)
    12      2     n = nº de símbolos distintos, 0..256 (uint16)
    14      1     e = tamanho da extensão do arquivo original, em bytes (0..255)
    15      e     extensão do original em UTF-8, com o ponto (ex.: ".txt"; vazia se não houver)
    15+e    5n    n pares (símbolo: 1 byte, frequência: 4 bytes uint32)

Tamanho total: 15 + e + 5n bytes (com ".txt" e os 256 símbolos: 1299).

Por que as frequências? O descompactador roda o MESMO construir_arvore sobre
as MESMAS frequências e obtém a mesma árvore, porque a construção é
determinística (desempate fixo no heap). Logo, as mesmas palavras-código.

Por que N? Para saber quantos símbolos decodificar: os zeros de padding no
último byte poderiam ser lidos como palavras-código válidas.

Por que a extensão? O compactado se chama <nome>.huff (os_maias.txt ->
os_maias.huff); sem guardar ".txt" o descompactador não saberia recriar
o nome original.
"""

import struct

ASSINATURA = b"HUF1"
_FIXO = struct.Struct(">4sQHB")  # assinatura, N, n, e
_PAR = struct.Struct(">BI")      # símbolo, frequência


def montar(freq: list[int], extensao: str = "") -> bytes:
    """Monta o cabeçalho a partir da lista de 256 frequências e da extensão do original."""
    presentes = [(s, f) for s, f in enumerate(freq) if f > 0]
    n_original = sum(freq)
    ext = extensao.encode("utf-8")
    if len(ext) > 255:
        raise ValueError("extensão do arquivo longa demais (máximo 255 bytes)")
    cab = bytearray(_FIXO.pack(ASSINATURA, n_original, len(presentes), len(ext)))
    cab += ext
    for s, f in presentes:
        if f > 0xFFFFFFFF:
            raise ValueError("arquivo grande demais: frequência não cabe em 4 bytes")
        cab += _PAR.pack(s, f)
    return bytes(cab)


def ler(dados: bytes) -> tuple[int, list[int], str, int]:
    """Interpreta o cabeçalho.
    Retorna (N, freq de 256 posições, extensão do original, tamanho do cabeçalho)."""
    if len(dados) < _FIXO.size:
        raise ValueError("arquivo pequeno demais para ser um .huff")
    assinatura, n_original, n, e = _FIXO.unpack_from(dados, 0)
    if assinatura != ASSINATURA:
        raise ValueError("assinatura inválida: não é um arquivo .huff deste programa")
    inicio_pares = _FIXO.size + e
    tamanho = inicio_pares + _PAR.size * n
    if n > 256 or len(dados) < tamanho:
        raise ValueError("cabeçalho inválido ou truncado")
    try:
        extensao = bytes(dados[_FIXO.size:inicio_pares]).decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("cabeçalho inválido: extensão não é UTF-8") from None
    freq = [0] * 256
    for i in range(n):
        s, f = _PAR.unpack_from(dados, inicio_pares + _PAR.size * i)
        if f == 0 or freq[s] != 0:
            raise ValueError("cabeçalho inválido: símbolo repetido ou frequência zero")
        freq[s] = f
    if sum(freq) != n_original:
        raise ValueError("cabeçalho inválido: soma das frequências difere de N")
    return n_original, freq, extensao, tamanho
