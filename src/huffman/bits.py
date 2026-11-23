"""Escrita e leitura bit a bit. As palavras-código têm tamanho variável,
então os bits são acumulados em um buffer e gravados de 8 em 8; ao final,
o último byte é completado com zeros (zero-padding)."""
