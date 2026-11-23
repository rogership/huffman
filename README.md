# Compactador de arquivos por codificação de Huffman

Projeto da disciplina **ENE0211 – Teoria da Informação** (UnB, 2º/2026), Prof. Daniel Guerreiro e Silva.

## Integrantes

| Nome | Matrícula |
|---|---|
| Roger | _a preencher_ |
| _a preencher_ | _a preencher_ |

## Requisitos e configuração

- Python 3.12
- Somente a biblioteca padrão do Python (nenhuma biblioteca que implemente Huffman)

Ambiente com conda:

```bash
conda env create -f environment.yml
conda activate huffman_project
```

## Uso

```bash
# compactar: gera livro.txt.huff
python3 src/meucompactador.py -c livro.txt

# descompactar: gera o arquivo original a partir do .huff
python3 src/meucompactador.py -d livro.txt.huff
```

Na compactação, o programa mostra na saída padrão:
- Ĥ: entropia estimada da fonte (bits/símbolo, símbolo = 1 byte)
- L: comprimento médio do código (bits/símbolo)
- taxa de compressão: tamanho original / tamanho compactado

## Estrutura do projeto

```
src/
  meucompactador.py      interface de linha de comando (-c / -d)
  huffman/
    frequencias.py       contagem de bytes, probabilidades e entropia
    arvore.py            construção da árvore de Huffman e tabela de códigos
    bits.py              escrita e leitura bit a bit, com zero-padding
    cabecalho.py         formato do cabeçalho do arquivo .huff
    codec.py             compactar() e descompactar()
gerador/
  gerador_geometrica.py  fonte sintética (geométrica truncada), Parte II.1
scripts/
  gerar_casos_borda.py   gera os 4 casos de borda da Parte I, item 4
  rodar_corpus.py        roda o corpus, verifica SHA-256 e monta a tabela III.1
tests/                   testes automáticos (ida e volta byte a byte)
corpus/                  arquivos de teste (não versionados, exceto casos de borda)
resultados/              tabelas e saídas dos ensaios
relatorio/               relatório analítico (PDF final)
docs/uso_ia.md           anexo de documentação do uso de IA (Parte IV)
```

## Corpus

Os arquivos do corpus não estão no repositório. Como obtê-los ou reproduzi-los está descrito no relatório.
