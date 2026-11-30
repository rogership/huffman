"""Bateria de testes de src/frequencia.py e src/arvore.py.

Rodar (a partir da raiz do projeto):
    python -m unittest tests.test_frequencia_arvore -v
"""

import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from frequencia import bytes_count, entropia, comprimento_medio  # noqa: E402
from arvore import construir_arvore, gerar_codigos, comprimentos  # noqa: E402


def codificar(dados: bytes):
    """Atalho: dados -> (freq, códigos, Ĥ, L)."""
    freq = bytes_count(dados)
    cods = gerar_codigos(construir_arvore(freq))
    return freq, cods, entropia(freq), comprimento_medio(freq, comprimentos(cods))


def eh_codigo_de_prefixo(cods: dict[int, str]) -> bool:
    palavras = sorted(cods.values())
    # depois de ordenar, se alguma palavra é prefixo de outra, ela aparece logo antes
    return all(not palavras[i + 1].startswith(palavras[i]) for i in range(len(palavras) - 1))


# ---------------------------------------------------------------- frequencia.py
class TestBytesCount(unittest.TestCase):
    def test_exemplo_ABAC(self):
        f = bytes_count(b"ABAC")
        self.assertEqual((f[65], f[66], f[67]), (2, 1, 1))

    def test_sempre_256_posicoes_e_soma_N(self):
        for dados in [b"", b"A", b"ABAC", bytes(range(256)), os.urandom(10_000)]:
            f = bytes_count(dados)
            self.assertEqual(len(f), 256)
            self.assertEqual(sum(f), len(dados))

    def test_caso_borda_a_vazio(self):
        self.assertEqual(bytes_count(b""), [0] * 256)

    def test_caso_borda_b_um_byte(self):
        f = bytes_count(b"\xff")
        self.assertEqual(f[255], 1)
        self.assertEqual(sum(f), 1)

    def test_caso_borda_c_simbolo_unico_1e6(self):
        f = bytes_count(b"a" * 10**6)
        self.assertEqual(f[97], 10**6)
        self.assertEqual(sum(1 for x in f if x > 0), 1)

    def test_bytes_extremos_0_e_255(self):
        f = bytes_count(b"\x00\x00\xff")
        self.assertEqual((f[0], f[255]), (2, 1))


class TestEntropia(unittest.TestCase):
    def test_valores_conhecidos(self):
        casos = [(b"AAAA", 0.0), (b"AB", 1.0), (b"ABCD", 2.0),
                 (bytes(range(256)), 8.0), (b"", 0.0),
                 (b"AAAB", -(0.75 * math.log2(0.75) + 0.25 * math.log2(0.25)))]
        for dados, esperado in casos:
            with self.subTest(dados=dados[:8]):
                self.assertAlmostEqual(entropia(bytes_count(dados)), esperado, places=12)

    def test_caso_borda_c_entropia_zero(self):
        self.assertEqual(entropia(bytes_count(b"a" * 10**6)), 0.0)

    def test_caso_borda_d_quase_uniforme_perto_de_8(self):
        rng = random.Random(1)
        dados = bytearray()
        for b in range(256):
            dados += bytes([b]) * (4096 + rng.randrange(16))
        h = entropia(bytes_count(bytes(dados)))
        self.assertLessEqual(h, 8.0)
        self.assertGreater(h, 7.9999)

    def test_limites_0_e_log2_K(self):
        rng = random.Random(2)
        for _ in range(200):
            k = rng.randint(1, 256)
            dados = bytes(rng.choices(range(k), k=rng.randint(1, 3000)))
            f = bytes_count(dados)
            presentes = sum(1 for x in f if x > 0)
            h = entropia(f)
            self.assertGreaterEqual(h, 0.0)
            self.assertLessEqual(h, math.log2(presentes) + 1e-12)

    def test_nao_depende_de_quais_bytes_so_das_contagens(self):
        # trocar os rótulos dos símbolos (permutar os bytes) não muda Ĥ
        dados = b"A" * 40 + b"B" * 30 + b"C" * 15 + b"D" * 10 + b"E" * 5
        trocado = dados.translate(bytes.maketrans(b"ABCDE", b"\x00\xff\x10\x80\x07"))
        self.assertAlmostEqual(entropia(bytes_count(dados)), entropia(bytes_count(trocado)), places=12)

    def test_nao_depende_do_tamanho_so_das_proporcoes(self):
        self.assertAlmostEqual(entropia(bytes_count(b"AAAB")),
                               entropia(bytes_count(b"AAAB" * 1000)), places=12)

    def test_fonte_sintetica_geometrica_k4_r055(self):
        # Parte II.1: p_i = r^i (1-r)/(1-r^k); Ĥ empírico deve se aproximar de H teórico
        k, r = 4, 0.55
        p = [r**i * (1 - r) / (1 - r**k) for i in range(k)]
        h_teo = -sum(pi * math.log2(pi) for pi in p)
        dados = bytes(random.Random(2026).choices(range(k), weights=p, k=10**6))
        h_emp = entropia(bytes_count(dados))
        self.assertAlmostEqual(h_teo, 1.720221, places=6)
        self.assertLess(abs(h_emp - h_teo), 0.005)


class TestComprimentoMedio(unittest.TestCase):
    def test_valores_a_mao(self):
        self.assertEqual(comprimento_medio(bytes_count(b"AAAB"), {65: 1, 66: 1}), 1.0)
        self.assertEqual(comprimento_medio(bytes_count(b"AABC"), {65: 1, 66: 2, 67: 2}), 1.5)

    def test_vazio(self):
        self.assertEqual(comprimento_medio([0] * 256, {}), 0.0)

    def test_igual_total_de_bits_sobre_N(self):
        dados = b"A" * 40 + b"B" * 30 + b"C" * 15 + b"D" * 10 + b"E" * 5
        freq, cods, _, L = codificar(dados)
        total_bits = sum(len(cods[b]) for b in dados)
        self.assertAlmostEqual(L, total_bits / len(dados), places=12)


# -------------------------------------------------------------------- arvore.py
class TestConstruirArvore(unittest.TestCase):
    def test_vazio_devolve_None(self):
        self.assertIsNone(construir_arvore([0] * 256))

    def test_raiz_tem_frequencia_N(self):
        dados = b"A" * 40 + b"B" * 30 + b"C" * 15 + b"D" * 10 + b"E" * 5
        self.assertEqual(construir_arvore(bytes_count(dados)).freq, 100)

    def test_um_simbolo_raiz_e_folha(self):
        raiz = construir_arvore(bytes_count(b"a" * 10**6))
        self.assertEqual((raiz.simbolo, raiz.esq, raiz.dir), (97, None, None))

    def test_toda_folha_tem_simbolo_e_todo_interno_tem_dois_filhos(self):
        raiz = construir_arvore(bytes_count(os.urandom(5000)))
        pilha = [raiz]
        while pilha:
            no = pilha.pop()
            if no.simbolo is not None:
                self.assertIsNone(no.esq)
                self.assertIsNone(no.dir)
            else:
                self.assertIsNotNone(no.esq)
                self.assertIsNotNone(no.dir)
                self.assertEqual(no.freq, no.esq.freq + no.dir.freq)
                pilha += [no.esq, no.dir]

    def test_deterministica(self):
        freq = bytes_count(os.urandom(3000))
        self.assertEqual(gerar_codigos(construir_arvore(freq)), gerar_codigos(construir_arvore(freq)))


class TestGerarCodigos(unittest.TestCase):
    def test_exemplo_ABCDE_da_aula(self):
        dados = b"A" * 40 + b"B" * 30 + b"C" * 15 + b"D" * 10 + b"E" * 5
        freq, cods, h, L = codificar(dados)
        self.assertEqual(cods, {65: "0", 66: "10", 67: "110", 68: "1111", 69: "1110"})
        self.assertAlmostEqual(L, 2.05, places=12)
        self.assertAlmostEqual(h, 2.0087, places=4)

    def test_exemplo_ABCDEF_com_empate(self):
        dados = b"A" * 40 + b"B" * 30 + b"C" * 15 + b"D" * 10 + b"E" * 5 + b"F" * 5
        _, cods, _, _ = codificar(dados)
        self.assertEqual(cods, {65: "0", 66: "10", 67: "110", 68: "1110", 69: "11110", 70: "11111"})

    def test_exemplo_bytes_1_a_5(self):
        dados = bytes([1]) * 40 + bytes([2]) * 30 + bytes([3]) * 15 + bytes([4]) * 10 + bytes([5]) * 5
        _, cods, _, _ = codificar(dados)
        self.assertEqual(cods, {1: "0", 2: "10", 3: "110", 4: "1111", 5: "1110"})

    def test_diadica_L_igual_H(self):
        # p = 1/2, 1/4, 1/8, 1/8 (potências de 1/2): L = Ĥ = 1,75
        _, _, h, L = codificar(b"A" * 4 + b"B" * 2 + b"C" + b"D")
        self.assertAlmostEqual(L, 1.75, places=12)
        self.assertAlmostEqual(h, 1.75, places=12)

    def test_caso_borda_a_vazio(self):
        self.assertEqual(gerar_codigos(construir_arvore([0] * 256)), {})

    def test_caso_borda_b_um_byte(self):
        _, cods, h, L = codificar(b"A")
        self.assertEqual((cods, h, L), ({65: "0"}, 0.0, 1.0))

    def test_caso_borda_c_degenerado(self):
        _, cods, h, L = codificar(b"a" * 10**6)
        self.assertEqual((cods, h, L), ({97: "0"}, 0.0, 1.0))

    def test_caso_borda_d_256_quase_uniformes_todos_8_bits(self):
        rng = random.Random(1)
        dados = bytearray()
        for b in range(256):
            dados += bytes([b]) * (4096 + rng.randrange(16))
        _, cods, _, L = codificar(bytes(dados))
        self.assertEqual(len(cods), 256)
        self.assertEqual(set(map(len, cods.values())), {8})
        self.assertEqual(L, 8.0)

    def test_dois_simbolos_um_bit_cada(self):
        _, cods, _, _ = codificar(b"AAAAAAAB")
        self.assertEqual(sorted(cods.values()), ["0", "1"])

    def test_arvore_mais_profunda_possivel_256_simbolos(self):
        # frequências de Fibonacci geram a árvore mais desbalanceada: profundidade 255.
        # Confere que a pilha (sem recursão) aguenta e que l <= 255 (cabe em 1 byte).
        fib = [1, 1]
        while len(fib) < 256:
            fib.append(fib[-1] + fib[-2])
        cods = gerar_codigos(construir_arvore(fib))
        self.assertEqual(max(map(len, cods.values())), 255)
        self.assertTrue(eh_codigo_de_prefixo(cods))


class TestPropriedadesDoCodigo(unittest.TestCase):
    """Propriedades que todo código de Huffman deve ter, em 300 fontes aleatórias."""

    def fontes(self):
        rng = random.Random(42)
        for _ in range(300):
            k = rng.randint(2, 256)
            pesos = [rng.random() ** 3 for _ in range(k)]   # distribuições bem desiguais
            dados = bytes(rng.choices(range(k), weights=pesos, k=rng.randint(2, 4000)))
            if len(set(dados)) >= 2:
                yield dados

    def test_prefixo(self):
        for dados in self.fontes():
            self.assertTrue(eh_codigo_de_prefixo(codificar(dados)[1]))

    def test_kraft_igual_a_1(self):
        # árvore cheia: soma de 2^-l_i é exatamente 1
        for dados in self.fontes():
            self.assertEqual(sum(2.0 ** -len(c) for c in codificar(dados)[1].values()), 1.0)

    def test_teorema_H_menor_igual_L_menor_H_mais_1(self):
        for dados in self.fontes():
            _, _, h, L = codificar(dados)
            self.assertLessEqual(h, L + 1e-12)
            self.assertLess(L, h + 1)

    def test_nao_perde_para_o_codigo_de_shannon(self):
        # Shannon: l_i = ceil(-log2 p_i). Huffman é ótimo, então L_huffman <= L_shannon.
        for dados in self.fontes():
            freq, _, _, L = codificar(dados)
            n = len(dados)
            l_shannon = {s: math.ceil(-math.log2(f / n)) for s, f in enumerate(freq) if f}
            self.assertLessEqual(L, comprimento_medio(freq, l_shannon) + 1e-12)

    def test_mais_frequente_nunca_tem_palavra_mais_longa(self):
        for dados in self.fontes():
            freq, cods, _, _ = codificar(dados)
            for a in cods:
                for b in cods:
                    if freq[a] > freq[b]:
                        self.assertLessEqual(len(cods[a]), len(cods[b]))


if __name__ == "__main__":
    unittest.main()
