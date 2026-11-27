# LQCViw 0.1.0.dev5 — Análise vibracional

Abra um cálculo, expanda **Frequências** e clique no modo. A janela abre a geometria vibracional confirmada e começa a animação. Em **Modos normais**, **Pausar** congela a pose, **Retomar** continua da mesma fase e **Encerrar** restaura o equilíbrio. O quadro associado aparece no painel. A câmera e os átomos selecionados permanecem durante a reprodução.

![Modo Raman selecionado na árvore, painel de frequências e vetores no visualizador](img/interface-0.1.0.dev5.png)

## Modos confiáveis e controles

- **Gaussian e ORCA OUT.** O leitor confere os elementos, a orientação, as frequências e os vetores com os quadros e modos extraídos pelo cclib. No Gaussian, trata vetores de precisão normal e de alta precisão e verifica a geometria da etapa Link1 que imprimiu o bloco. Se a correspondência for ausente ou ambígua, a tabela continua disponível e explica por que a animação está desabilitada.
- **Hessianas.** Os modos de FCHK e ORCA HESS usam as coordenadas da própria Hessiana e a diagonalização ponderada por massas já validada. Quando um ORCA OUT tem frequências e carece de vetores verificáveis, o painel oferece abertura da Hessiana em um documento separado.
- **Amplitude, velocidade e vetores.** A amplitude em Å é a excursão visual máxima de um átomo em relação ao equilíbrio. A velocidade em ciclos/s controla a reprodução. As setas preservam direções e comprimentos relativos e são deslocadas para fora das esferas para permanecer visíveis. As medidas quantitativas continuam referidas à geometria de equilíbrio.
- **IR e Raman.** O cursor segue o modo selecionado. Clicar numa transição do espectro abre o modo correspondente. A tabela identifica frequências imaginárias e permite selecionar modos individuais, inclusive quando duas linhas coincidem no espectro.

O manual do Chemcraft foi a referência para organizar as operações a partir do resultado selecionado. O manual do IQmol descreve a conexão entre a seleção espectral e o visualizador. O ORCA orienta a leitura das convenções de deslocamento. O código integra cclib, VTK e PyQtGraph. [Chemcraft](https://www.chemcraftprog.com/help/ccbasicinfo.html) · [IQmol](https://www.iqmol.org/downloads/IQmolUserGuide.pdf) · [ORCA](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html)

## Verificação com cálculos reais

| Caso | Verificação na interface |
|---|---|
| Gaussian 16 Opt+Freq, água cclib-data | Modo animado no quadro 5 de 5. |
| Gaussian 09 Link1, BSL Opt+Freq | Modo animado no quadro 17 de 17. |
| Gaussian, ARC `dual_freq_output.out` | Referência no quadro 5 de 5, com 45 modos e uma frequência imaginária na série associada. |
| Gaussian 09, divinilbenzeno Raman cclib | Navegação pela árvore, modo selecionado no espectro e captura com vetores. |
| ORCA OUT, ARC `orca_neg_freq_ts.out` | Um modo imaginário. A geometria e o vetor do primeiro modo foram conferidos no próprio output. |
| ORCA HESS, água vibAnalysis e ARC | Reprodução a partir da geometria armazenada. A regressão numérica da Hessiana de água preserva as tolerâncias anteriores. |

[Água cclib-data](https://github.com/cclib/cclib-data/blob/0103b6867ce7d6a3f719fe2e757ee3eb95cd5268/Gaussian/Gaussian16/water_neutral_nbo_opt_freq.out) · [Corpus ARC](https://github.com/ReactionMechanismGenerator/ARC/tree/04d5aac97b78abe1c8fa2ff975e6613236533a68/arc/testing/freq)

## Desempenho e aceite

O benchmark contou quadros efetivamente concluídos pelo VTK. Cada sistema teve três amostras de cerca de quatro segundos no Ubuntu 24.04.5, em display Xvfb com Mesa llvmpipe e janela de 1280 × 780. A dev4 usava 50 ms fixos. A dev5 usa temporizador preciso, atualização em lugar da geometria e intervalo adaptativo a partir de 17 ms.

| Sistema | Mediana FPS dev4 | Mediana FPS dev5 | Maior p95 de intervalo dev5 |
|---|---:|---:|---:|
| Água, 3 átomos | 20,01 | 58,85 | 18,95 ms |
| Divinilbenzeno, 20 átomos | 19,93 | 58,86 | 18,89 ms |

Reprodução com `xvfb-run -a -s "-screen 0 1360x900x24" python benchmarks/vibracoes.py ARQUIVO --modo 1 --segundos 4`, em ambiente com a versão instalada. Os fluxos de câmera, seleção, pausa, retomada e sincronização espectral estão na suíte automatizada. Passaram **27 testes focados** e **71 testes na suíte completa**.

As medições são do ambiente de nuvem. O teste físico da dev5, a ampliação de variantes Link1 e a associação das intensidades nativas de arquivos HESS continuam abertos. [Validação](VALIDACAO.md) · [Matriz F0–F6](COVERAGE.md)
