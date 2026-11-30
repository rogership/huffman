# Compactador de arquivos por codificação de Huffman

Projeto da disciplina **ENE0211 – Teoria da Informação** (UnB, 2º/2026), Prof. Daniel Guerreiro e Silva.

Compactador e descompactador de arquivos, por linha de comando, que trata o arquivo
como uma fonte sem memória de bytes e o codifica com o algoritmo de Huffman.
Implementado do zero, sem bibliotecas que já implementem Huffman.

**Autor:** Roger Ribeiro de Oliveira (trabalho individual)

## Requisitos

Python ≥ 3.10, apenas a biblioteca padrão. Com conda:

```bash
conda env create -f environment.yml
conda activate huffman_project
```

## Uso

```bash
python3 huffman.py -c livro.txt     # compacta: gera livro.huff
python3 huffman.py -d livro.huff    # descompacta: recria livro.txt
```

Na compactação, o programa mostra a entropia estimada Ĥ, o comprimento médio L e a
taxa de compressão. A opção `-o` escolhe o arquivo de saída; se o original já existir,
a descompactação grava `livro.txt.dec`.

## Testes e experimentos

```bash
python -m unittest discover -s tests                     # testes automáticos
python gerador/gerador_geometrica.py MATRICULA --vies    # fonte sintética (Parte II.1)
python scripts/rodar_corpus.py                           # corpus completo + SHA-256 + tabelas
```

Os resultados vão para `resultados/`.

## Estrutura

```
huffman.py      interface de linha de comando
src/            frequencia, arvore, cabecalho, bit e codec (etapas do algoritmo)
gerador/        gerador da fonte sintética
scripts/        casos de borda, verificação de integridade e execução do corpus
tests/          testes automáticos
```

## Corpus e documentação

Os arquivos do corpus não estão no repositório, exceto os casos de borda
(`python scripts/gerar_casos_borda.py`); a procedência de cada um está no relatório.
O formato do arquivo `.huff`, os resultados e a documentação do uso de IA
(apêndice A) estão no relatório em PDF.
