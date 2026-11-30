"""Árvore binária de Huffman: construída a partir das frequências dos
símbolos, gera a tabela símbolo -> palavra-código e é usada na decodificação."""

import heapq
from dataclasses import dataclass


@dataclass
class No:
    """Nó da árvore de Huffman.

    Folha:      tem `simbolo` (0..255) e não tem filhos.
    Nó interno: não tem símbolo (None) e tem os dois filhos.
    `freq` é a frequência da folha, ou a soma das frequências abaixo do nó.
    """
    freq: int
    simbolo: int | None = None
    esq: "No | None" = None   # ramo do bit 0
    dir: "No | None" = None   # ramo do bit 1


def construir_arvore(freq: list[int]) -> No | None:
    """Algoritmo de Huffman: junta repetidamente os dois nós de menor frequência.

    Cada item do heap é a tupla (freq, desempate, nó). O heapq compara tuplas
    posição a posição: primeiro a frequência; se empatar, o desempate. Assim:
      - heappop sempre devolve o nó de menor frequência;
      - o heap nunca precisa comparar dois objetos No (o desempate é único);
      - a árvore sai sempre igual para as mesmas frequências (determinística).
    Folhas usam o próprio símbolo (0..255) como desempate; nós internos usam
    um contador a partir de 256, então em empate a folha sai antes.

    Retorna a raiz, ou None se nenhum símbolo ocorre (arquivo vazio).
    """
    # uma folha para cada símbolo que aparece pelo menos uma vez
    heap = [(f, s, No(f, simbolo=s)) for s, f in enumerate(freq) if f > 0]
    if not heap:
        return None
    heapq.heapify(heap)          # organiza a lista como fila de prioridade

    contador = 256
    while len(heap) > 1:
        f1, _, menor = heapq.heappop(heap)          # menor frequência
        f2, _, segundo = heapq.heappop(heap)        # segunda menor
        pai = No(f1 + f2, esq=menor, dir=segundo)   # junta os dois
        heapq.heappush(heap, (f1 + f2, contador, pai))
        contador += 1

    return heap[0][2]            # o único nó que sobrou é a raiz


def gerar_codigos(raiz: No | None) -> dict[int, str]:
    """Percorre a árvore da raiz até cada folha, anotando 0 (esq.) e 1 (dir.).

    Retorna {símbolo: palavra-código como string de '0'/'1'}.
    Usa uma pilha em vez de recursão: cada item é (nó, caminho até ele).

    Caso degenerado (um único símbolo distinto): a raiz já é a folha, e o
    caminho até ela é vazio (palavra-código "", l = 0). Solução adotada:
    atribuir a palavra "0" (l = 1), como se a folha estivesse pendurada no
    ramo 0 de uma raiz cujo outro filho é um símbolo fictício de frequência 0.
    Assim o descompactador continua genérico (lê bits e percorre a árvore).
    Custo: L = 1 > Ĥ = 0, e a taxa fica limitada a 8 (1 bit por byte original).
    """
    if raiz is None:                             # arquivo vazio: nenhum símbolo
        return {}
    if raiz.simbolo is not None:                 # caso degenerado: raiz é folha
        return {raiz.simbolo: "0"}
    codigos = {}
    pilha = [(raiz, "")]
    while pilha:
        no, caminho = pilha.pop()
        if no.simbolo is not None:               # folha: o caminho é a palavra-código
            codigos[no.simbolo] = caminho
        else:                                    # nó interno: desce pelos dois lados
            pilha.append((no.esq, caminho + "0"))
            pilha.append((no.dir, caminho + "1"))
    return codigos


def raiz_para_decodificacao(raiz: No | None) -> No | None:
    """Árvore que o descompactador percorre, coerente com as palavras de gerar_codigos.

    Caso degenerado: a raiz é a própria folha, mas a palavra adotada é "0".
    Então a folha é pendurada no ramo 0 de uma raiz fictícia, cujo ramo 1 não
    existe (o "irmão" de frequência 0). Nos demais casos, a árvore não muda.
    """
    if raiz is not None and raiz.simbolo is not None:
        return No(raiz.freq, esq=raiz, dir=None)
    return raiz


def comprimentos(codigos: dict[int, str]) -> dict[int, int]:
    """{símbolo: l_i}, o comprimento de cada palavra-código (entrada de comprimento_medio)."""
    return {s: len(c) for s, c in codigos.items()}
