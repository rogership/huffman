"""Escrita e leitura bit a bit das palavras-código. Como elas têm tamanho
variável, os bits são acumulados e gravados de 8 em 8; ao final, o último
byte é completado com zeros (zero-padding).

Escrita: os bits ficam numa string de '0'/'1'. Sempre que há 8 ou mais, os
múltiplos de 8 são convertidos em bytes (int(bits, 2).to_bytes) e o resto
(< 8 bits) espera o próximo lote.

Leitura: em vez de andar na árvore 1 bit por vez (lento em Python para
arquivos de dezenas de MB), pré-calcula-se uma tabela de transição: para cada
(nó interno onde a leitura está, próximo byte lido), quais símbolos esses 8
bits completam e em que nó a leitura termina. É o mesmo percurso bit a bit da
árvore, feito uma vez só para os 256 valores possíveis de byte.
"""

from arvore import No


class BitWritter:
    def __init__(self):
        self.saida = bytearray()
        self.pendente = ""      # bits que ainda não completam um byte
        self.total_bits = 0     # bits úteis escritos (sem contar o padding)

    def write(self, bits: str) -> None:
        """Acrescenta uma sequência de bits ('0'/'1') ao fluxo."""
        self.total_bits += len(bits)
        bits = self.pendente + bits
        n = len(bits) - len(bits) % 8                 # maior múltiplo de 8
        if n:
            self.saida += int(bits[:n], 2).to_bytes(n // 8, "big")
        self.pendente = bits[n:]

    def fin(self) -> tuple[bytes, int]:
        """Completa o último byte com zeros. Retorna (bytes, nº de bits de padding)."""
        padding = (8 - len(self.pendente)) % 8
        if self.pendente:
            self.saida += int(self.pendente + "0" * padding, 2).to_bytes(1, "big")
            self.pendente = ""
        return bytes(self.saida), padding


def transition_table(raiz: No) -> list:
    """Pré-calcula a decodificação byte a byte.

    Estados = nós internos (a leitura sempre "está" num nó interno; ao chegar
    numa folha, emite o símbolo e volta para a raiz). Estado 0 = raiz.
    Retorna uma lista plana: tabela[estado * 256 + byte] = (símbolos, próximo estado),
    ou None se o byte leva a um ramo inexistente (dados corrompidos).
    """
    internos = []
    pilha = [raiz]
    while pilha:
        no = pilha.pop()
        if no is None or no.simbolo is not None:
            continue
        internos.append(no)
        pilha += [no.esq, no.dir]
    estado = {id(no): i for i, no in enumerate(internos)}   # raiz é o 1º -> estado 0

    tabela = []
    for inicio in internos:
        for byte in range(256):
            no = inicio
            emitidos = bytearray()
            for k in range(7, -1, -1):                       # do bit mais significativo ao menos
                no = no.dir if (byte >> k) & 1 else no.esq
                if no is None:
                    break
                if no.simbolo is not None:                   # folha: emite e volta à raiz
                    emitidos.append(no.simbolo)
                    no = raiz
            tabela.append(None if no is None else (bytes(emitidos), estado[id(no)]))
    return tabela


def decode(dados, tabela: list, n_simbolos: int) -> bytes:
    """Decodifica os bytes de dados até obter n_simbolos símbolos.

    Os zeros do padding podem formar palavras-código válidas e gerar símbolos
    extras no fim; eles são descartados pelo corte em n_simbolos (N do cabeçalho).
    """
    saida = bytearray()
    estado = 0
    for byte in dados:
        transicao = tabela[estado * 256 + byte]
        if transicao is None:
            raise ValueError("dados corrompidos: sequência de bits sem palavra-código")
        emitidos, estado = transicao
        saida += emitidos
    if len(saida) < n_simbolos:
        raise ValueError("dados corrompidos: arquivo terminou antes do esperado")
    return bytes(saida[:n_simbolos])
