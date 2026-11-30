Ordenado pela taxa do Huffman. Ĥ0 = entropia por byte (o que o Huffman usa); Ĥ1 = Ĥ(Xn | Xn−1), entropia dado o byte anterior (memória de 1 byte); DEFLATE = zlib nível 9 (o algoritmo do ZIP/gzip/PNG).

| Arquivo | Ĥ0 | Ĥ1 | Ĥ0 − Ĥ1 | Taxa Huffman | Taxa DEFLATE | Taxa PNG |
|---|---:|---:|---:|---:|---:|---:|
| c_simbolo_unico_1e6.bin | 0.0000 | 0.0000 | 0.0000 | 7.9985 | 1008.0645 |  |
| sintetica.bin | 2.2505 | 2.2505 | 0.0000 | 3.4447 | 2.9996 |  |
| os_maias.txt | 4.5270 | 3.4348 | 1.0922 | 1.7535 | 2.5218 |  |
| nina.bmp | 7.7091 | 5.4865 | 2.2227 | 1.0342 | 1.7675 | 2.8116 |
| audio.wav | 7.7196 | 7.6198 | 0.0998 | 1.0320 | 1.3250 |  |
| nina.jpg | 7.9745 | 7.7607 | 0.2138 | 1.0003 | 1.0007 |  |
| d_256_simbolos_quase_uniformes.bin | 8.0000 | 7.9547 | 0.0453 | 0.9988 | 0.9997 |  |
| b_um_byte.bin | 0.0000 | 0.0000 | 0.0000 | 0.0400 | 0.1111 |  |
