# LQCViw 0.1.0.dev3 para Ubuntu 24.04

Na árvore de um cálculo, expanda **Caminho SCAN** e selecione um ponto. A molécula muda para a geometria aceita, o gráfico marca a energia e o painel informa o quadro. Na captura, o ponto 3 corresponde ao quadro 11 de um cálculo com 61 geometrias e 13 pontos SCAN. A distância C1–C2 exibida é uma medida calculada a partir dessa geometria.

![Árvore de SCAN, geometria com medida e gráfico de energia sincronizados](img/interface-0.1.0.dev3.png)

## Operações disponíveis

| Operação | Como utilizar e interpretar |
|---|---|
| Geometrias, otimização e caminhos | Selecione uma geometria, energia ou ponto da árvore. A ligação a um quadro exige evidência no arquivo. A janela expõe critérios e limiares de otimização disponíveis. O IRC Gaussian identifica pontos aceitos e o sentido presente. A banda NEB salva pelo ASE requer o número de imagens e energias armazenadas. A barreira discreta usa a imagem de maior energia. |
| Sobreposição molecular | Compare geometrias de composição e ordem atômica correspondentes. O alinhamento de Kabsch separa rotação e translação do deslocamento interno. A interface mostra RMSD, vetores e pares de ligações que mudaram. Ligações inferidas dependem do critério geométrico usado. |
| Vibrações | Selecione uma frequência na árvore. A tabela, a animação, amplitude, velocidade, vetores e espectro usam os dados disponíveis daquele modo. Em Gaussian Opt+Freq, o programa confere a geometria da análise antes de animar. Uma Hessiana ORCA com coordenadas e massas permite calcular modos por ponderação de massas e projeção de translação/rotação. Frequências negativas orientam a caracterização do ponto estacionário. O pesquisador deve inspecionar o deslocamento e a conectividade. |
| Termoquímica | Selecione um valor na árvore para abrir o painel. Compare energias eletrônicas SCF, entalpias ou energias livres de Gibbs entre arquivos compatíveis. O programa verifica composição, carga, multiplicidade, método e base, além de temperatura e pressão para H/G. O pesquisador deve revisar solvente, ECP e estado padrão. As tabelas e os perfis exportam CSV, SVG e PNG. A contribuição vibracional harmônica calculada vem identificada separadamente das propriedades lidas. |
| Estrutura eletrônica | Selecione um nível orbital por spin para abrir o diagrama. Em arquivos Molden com base e coeficientes compatíveis, o PySCF avalia o orbital, a densidade total ou a densidade de spin em um processo separado com cancelamento. Reabra o CUBE gerado na cena VTK. Uma lista de energias orbitais isolada permite inspecionar os níveis. A geração de campo exige a função de onda. |
| Representação e exportação | A aparência mantém a preferência de iluminação, os estilos, o fundo e as dimensões da representação. Há PNG ampliado, exportação de estrutura e curvas e amostragem NCI de uma densidade compatível. |

## Ensaios de validação

A suíte completa passou com **65 testes** no checkout e com a wheel instalada no Ubuntu 24.04.5 x86_64 com Python 3.12 e display virtual. A wheel passou na verificação de correspondência com os arquivos Python e no controle das dependências. Entre os fluxos Qt/VTK exercitados estão troca de documento, seleção de geometria, SCAN ponto 3 → quadro 11, modo individual, orbital e Gibbs. O diagnóstico preserva a seleção de XCB sob Wayland/XWayland.

| Arquivo ou cálculo | Resultado conferido |
|---|---|
| Gaussian 16, água Opt+Freq | A geometria harmônica correspondeu ao quadro 5 de 5. Três modos, todos positivos. |
| Gaussian 09, BSL Opt+Freq | Quadro 17 de 17, 33 modos e nenhuma frequência negativa. |
| Dois arquivos de pontos estacionários do ARC | No primeiro, dois modos negativos e frequência mais baixa −1102,138 cm⁻¹. No segundo, um modo negativo a −774,6586 cm⁻¹. Os vetores e a animação foram exercitados na janela. |
| ORCA HESS de água, vibAnalysis | Maior diferença de aproximadamente 0,071 cm⁻¹ entre frequências impressas e recalculadas. A Hessiana cartesiana usa a parte simétrica após verificar a tolerância de assimetria. Uma segunda Hessiana de água do ARC integra a regressão. |
| ORCA 5, divinilbenzeno | 54 modos lidos no OUT. Primeiro modo a 45,66 cm⁻¹. |
| Gaussian 09, IRC Forward | 103 estruturas aceitas, do ponto 0 ao 102. Energia final −1923,3361575 Eh. |
| NEB, três imagens Cu₂ com calculadora EMT do ASE | Barreira discreta comparada ao NEBTools com ajuste desligado. Este ensaio cobre o leitor de banda salva em .traj. |
| Molden irrestrito, divinilbenzeno | Para Nα−Nβ = 1, o traço no espaço AO foi 1,0000067. A integral da densidade de spin na caixa finita de 80³ pontos foi 0,9995467. |
| xTB 6.7.1 e CREST | Energia total de −39,629079572158 Eh no arquivo xTB. A janela abriu o ensemble CREGEN com 50 confôrmeros. |

## Limites da distribuição

O ensaio na nuvem usa renderização por software. A fluidez, a memória e o comportamento no Ryzen 7 5825U com 8 GB ainda dependem do ensaio físico desta versão. A trajetória de 24 átomos e 52 quadros tem cobertura de regressão com os mesmos tamanhos. O arquivo privado do primeiro teste permaneceu no laboratório.

Continuam abertos o conjunto completo de formatos IRC/NEB, RRHO e quase-RRHO integrais, mais convenções de orbitais, RMN, QTAIM/ELF/LOL/IGMH, edição por fragmentos, dinâmica periódica avançada e aceite final F0–F6. O Critic2 1.7 tem fonte e licença registradas para futura integração. A auditoria por módulo e os critérios de aceite permanecem consultáveis. [Cobertura](COVERAGE.md) · [Validação](VALIDACAO.md)
