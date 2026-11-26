# LQCViw 0.1.0.dev4 para Ubuntu 24.04

Esta versão continua o checkpoint 0.1.0.dev3. O foco está nos caminhos reacionais com dados verificáveis e na geração de campos eletrônicos. [Relatório da dev3](MELHORIAS-0.1.0.dev3.md)

![Perfil ORCA NEB-TS com 17 imagens de energia e a geometria da imagem de escalada selecionada](img/interface-0.1.0.dev4.png)

## Caminhos reacionais

- **IRC Gaussian.** A árvore lista os pontos aceitos na ordem do percurso e identifica Forward e Reverse. Quando a orientação usada no SCF difere do resultado do corretor, a cena usa as coordenadas de `CURRENT STRUCTURE`, e a energia associada vem de `Corrected End Point Energy` quando disponível. Um ponto sem energia associável continua acessível pela geometria. O gráfico exporta as energias e os quadros em CSV, SVG e PNG.
- **ORCA 6.0.0 NEB-TS.** Em *Perfil NEB · ORCA*, a janela exibe as 17 energias impressas no caso ensaiado. O reagente, a imagem de escalada e o produto têm geometrias explícitas no output. Um clique nos demais pontos exibe a energia e informa a indisponibilidade da estrutura. *TS refinado · energia* abre a tabela com os valores do TS. Os resultados distinguem a barreira discreta da banda, 64,86 kcal/mol no sentido direto e 59,66 kcal/mol no reverso, da energia relativa do TS refinado, 63,72 kcal/mol.

Nos dois arquivos Gaussian 09 do ARC, cada ramo apresentou 51 pontos, incluindo o ponto estacionário compartilhado. As coordenadas de reação coincidiram com os módulos das impressões do resumo. As energias relativas concordaram em até 5,3 × 10⁻⁶ Eh, dentro do arredondamento do arquivo. Os pontos finais foram selecionados na janela, com exportações CSV e SVG. [Corpus e hashes](../starter/tests/data/arc/ORIGEM.md)

## Campos eletrônicos

Em **Análise → Campos eletrônicos → Potencial eletrostático Molden → CUBE**, informe a carga do cálculo, escolha o tamanho da grade e salve o campo. O PySCF calcula a contribuição dos núcleos menos a da densidade eletrônica obtida das ocupações. O leitor confere a contagem de elétrons pela carga informada, exige uma base de todos os elétrons e rejeita grades que coincidam com um núcleo. O painel identifica a unidade Eh/e. A janela reabre o CUBE e permite traçar as duas isosuperfícies de sinal oposto. O cálculo acontece em processo separado com cancelamento.

Para a água do corpus cclib/Molden foi conferido o potencial em três pontos contra as integrais de atração nuclear e contribuição eletrônica avaliadas separadamente, com tolerância de 7 × 10⁻⁵ Eh/e para a precisão de escrita do CUBE. O teste gráfico passou da escolha do Molden à criação de duas malhas VTK.

O argumento `--molden-spin-density` já funciona na dev3 publicada. Na dev4, um teste cobre o fluxo da janela até a CLI e a reabertura do CUBE. O divinilbenzeno irrestrito informou Nα−Nβ = 1 e tr(PS) = 1,00000671. A janela apresenta o campo de spin em e/bohr³. A análise NCI requer densidade total e recusa campos identificados como spin ou potencial.

## Validação e limites

No Ubuntu 24.04.5 x86_64, **21 testes focados** passaram antes da verificação integral. Os **70 testes** passaram com a wheel instalada sob Xvfb e Mesa, incluindo os 65 da dev3. Os ensaios gráficos usaram Qt e VTK reais em display virtual. A validação física no notebook do laboratório continua aberta.

A união de ramos IRC de arquivos separados num perfil contínuo, a leitura das geometrias intermediárias a partir dos arquivos auxiliares do ORCA e o potencial com ECPs permanecem abertos. Os portões F0–F6 seguem registrados por módulo. [Cobertura](COVERAGE.md) · [Estado](ESTADO_PROJETO.json)
