"""Testes: descompactar(compactar(x)) == x, byte a byte, incluindo os casos de borda.
Cobre bit.py, cabecalho.py, codec.py e a linha de comando (huffman.py).

Rodar (a partir da raiz do projeto):
    python -m unittest tests.test_ida_e_volta -v
"""

import hashlib
import os
import random
import subprocess
import sys
import tempfile
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import bit  # noqa: E402
import cabecalho  # noqa: E402
import codec  # noqa: E402
import frequencia  # noqa: E402
from gerar_casos_borda import casos as casos_de_borda  # noqa: E402

PROG = [sys.executable, os.path.join(RAIZ, "huffman.py")]


# ------------------------------------------------------------------------ bit.py
class TestBitWritter(unittest.TestCase):
    def test_um_byte_exato(self):
        e = bit.BitWritter()
        e.write("01000001")
        self.assertEqual(e.fin(), (b"A", 0))

    def test_padding_com_zeros(self):
        e = bit.BitWritter()
        e.write("101")                       # 3 bits -> 101 00000
        self.assertEqual(e.fin(), (bytes([0b10100000]), 5))

    def test_bits_atravessam_fronteira_de_byte(self):
        e = bit.BitWritter()
        for palavra in ["110", "0", "1111", "10", "1"]:   # 11 bits no total
            e.write(palavra)
        dados, padding = e.fin()
        self.assertEqual((dados, padding, e.total_bits), (bytes([0b11001111, 0b10100000]), 5, 11))

    def test_nada_escrito(self):
        self.assertEqual(bit.BitWritter().fin(), (b"", 0))


# ------------------------------------------------------------------ cabecalho.py
class TestCabecalho(unittest.TestCase):
    def test_ida_e_volta_e_tamanho(self):
        freq = frequencia.bytes_count(b"A" * 40 + b"B" * 30 + b"C" * 15)
        cab = cabecalho.montar(freq, ".txt")
        self.assertEqual(len(cab), 15 + 4 + 5 * 3)
        self.assertEqual(cabecalho.ler(cab + b"resto"), (85, freq, ".txt", 34))

    def test_extensao_vazia_e_nao_ascii(self):
        for ext in ["", ".bin", ".ação"]:
            cab = cabecalho.montar([1] + [0] * 255, ext)
            self.assertEqual(cabecalho.ler(cab)[2], ext)

    def test_tamanhos_nos_casos_de_borda(self):
        self.assertEqual(len(cabecalho.montar([0] * 256)), 15)          # (a) vazio, sem extensão
        self.assertEqual(len(cabecalho.montar([1] + [0] * 255)), 20)    # (b)/(c) 1 símbolo
        self.assertEqual(len(cabecalho.montar([1] * 256)), 15 + 5 * 256)  # (d) 256 símbolos
        self.assertEqual(len(cabecalho.montar([1] * 256, ".bin")), 19 + 5 * 256)

    def test_rejeita_assinatura_errada(self):
        with self.assertRaises(ValueError):
            cabecalho.ler(b"XXXX" + bytes(20))

    def test_rejeita_truncado(self):
        cab = cabecalho.montar(frequencia.bytes_count(b"ABC"))
        with self.assertRaises(ValueError):
            cabecalho.ler(cab[:-1])

    def test_rejeita_soma_diferente_de_N(self):
        cab = bytearray(cabecalho.montar(frequencia.bytes_count(b"ABC")))
        cab[11] += 1                                                    # altera N
        with self.assertRaises(ValueError):
            cabecalho.ler(bytes(cab))


# ---------------------------------------------------------------------- codec.py
class TestIdaEVolta(unittest.TestCase):
    def ida_e_volta(self, dados: bytes) -> codec.Estatisticas:
        comp, est = codec.compactar_bytes(dados, ".bin")
        self.assertEqual(codec.descompactar_bytes(comp), (dados, ".bin"))
        self.assertEqual(len(comp), est.tamanho_compactado)
        self.assertEqual(est.tamanho_compactado,
                         est.tamanho_cabecalho + (est.bits_dados + est.bits_padding) // 8)
        return est

    # --- casos de borda obrigatórios (Parte I, item 4) ---
    def test_a_vazio(self):
        est = self.ida_e_volta(b"")
        self.assertEqual((est.entropia, est.comprimento_medio, est.tamanho_compactado), (0, 0, 19))

    def test_b_um_byte(self):
        est = self.ida_e_volta(b"A")
        self.assertEqual((est.comprimento_medio, est.bits_dados, est.bits_padding), (1, 1, 7))

    def test_c_simbolo_unico_1e6(self):
        est = self.ida_e_volta(b"a" * 10**6)
        self.assertEqual((est.entropia, est.comprimento_medio), (0, 1))
        self.assertEqual(est.tamanho_compactado, 24 + 125_000)
        self.assertAlmostEqual(est.taxa_compressao, 10**6 / 125_024)

    def test_d_256_quase_uniformes(self):
        est = self.ida_e_volta(casos_de_borda()["d_256_simbolos_quase_uniformes.bin"])
        self.assertEqual(est.comprimento_medio, 8)
        self.assertLess(est.taxa_compressao, 1)      # não comprime: só ganha cabeçalho

    # --- outros ---
    def test_exemplo_ABCDE(self):
        est = self.ida_e_volta(b"A" * 40 + b"B" * 30 + b"C" * 15 + b"D" * 10 + b"E" * 5)
        self.assertEqual(est.bits_dados, 205)        # 100 símbolos x L = 2,05

    def test_padding_nao_gera_simbolos_extras(self):
        # 'a' tem palavra "0"; os zeros do padding decodificariam mais 'a's
        for n in range(1, 20):
            self.ida_e_volta(b"a" * n + b"bc")

    def test_todos_os_bytes_0_a_255(self):
        self.ida_e_volta(bytes(range(256)) * 3)

    def test_aleatorios_e_teorema(self):
        rng = random.Random(42)
        for _ in range(200):
            k = rng.randint(1, 256)
            pesos = [rng.random() ** 3 for _ in range(k)]
            dados = bytes(rng.choices(range(k), weights=pesos, k=rng.randint(1, 5000)))
            est = self.ida_e_volta(dados)
            if est.simbolos_distintos > 1:
                self.assertLessEqual(est.entropia, est.comprimento_medio + 1e-12)
                self.assertLess(est.comprimento_medio, est.entropia + 1)

    def test_arvore_mais_profunda(self):
        # frequências de Fibonacci (30 símbolos): palavras de até 29 bits
        fib = [1, 1]
        while len(fib) < 30:
            fib.append(fib[-1] + fib[-2])
        dados = bytearray(b"".join(bytes([i]) * f for i, f in enumerate(fib)))
        random.Random(3).shuffle(dados)
        self.ida_e_volta(bytes(dados))

    def test_arquivo_grande_aleatorio(self):
        self.ida_e_volta(os.urandom(2_000_000))

    def test_dados_corrompidos(self):
        comp, _ = codec.compactar_bytes(b"ABCDEFG" * 100)
        with self.assertRaises(ValueError):
            codec.descompactar_bytes(comp[:-10])     # dados truncados


# -------------------------------------------------- linha de comando + SHA-256
def sha256(caminho: str) -> str:
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class TestLinhaDeComando(unittest.TestCase):
    def test_casos_de_borda_pela_cli_com_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            for nome, conteudo in casos_de_borda().items():
                with self.subTest(caso=nome):
                    orig = os.path.join(tmp, nome)
                    with open(orig, "wb") as f:
                        f.write(conteudo)
                    r = subprocess.run(PROG + ["-c", orig], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertIn("Ĥ =", r.stdout)
                    self.assertIn("L =", r.stdout)
                    self.assertIn("taxa de compressão", r.stdout)
                    huff = os.path.splitext(orig)[0] + ".huff"      # a_vazio.bin -> a_vazio.huff
                    self.assertTrue(os.path.exists(huff))
                    r = subprocess.run(PROG + ["-d", huff], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    # o original existe, então a saída vai para .dec
                    self.assertEqual(sha256(orig), sha256(orig + ".dec"))

    def test_d_sem_original_recria_o_nome(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig = os.path.join(tmp, "livro.txt")
            texto = "Teoria da Informação — Huffman ".encode() * 300
            with open(orig, "wb") as f:
                f.write(texto)
            subprocess.run(PROG + ["-c", orig], check=True, capture_output=True)
            os.remove(orig)
            # livro.huff -> livro.txt: a extensão vem do cabeçalho
            subprocess.run(PROG + ["-d", os.path.join(tmp, "livro.huff")], check=True, capture_output=True)
            with open(orig, "rb") as f:
                self.assertEqual(f.read(), texto)

    def test_arquivo_sem_extensao(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig = os.path.join(tmp, "LEIAME")
            with open(orig, "wb") as f:
                f.write(b"sem extensao " * 50)
            subprocess.run(PROG + ["-c", orig], check=True, capture_output=True)
            os.remove(orig)
            subprocess.run(PROG + ["-d", orig + ".huff"], check=True, capture_output=True)
            with open(orig, "rb") as f:
                self.assertEqual(f.read(), b"sem extensao " * 50)

    def test_erro_amigavel_para_arquivo_invalido(self):
        with tempfile.TemporaryDirectory() as tmp:
            falso = os.path.join(tmp, "falso.huff")
            with open(falso, "wb") as f:
                f.write(b"isto nao e um huff")
            r = subprocess.run(PROG + ["-d", falso], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("erro:", r.stderr)

    def test_sem_opcao_mostra_uso(self):
        r = subprocess.run(PROG, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("usage", r.stderr.lower())


if __name__ == "__main__":
    unittest.main()
