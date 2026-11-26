# LQCViw 0.1.0.dev2 para Ubuntu 24.04

## Compatibilidade gráfica

No Ubuntu 24.04.5 da nuvem, a dev1 encerrou com `BadWindow`, opcode 12 (`X_ConfigureWindow`), sob Weston 13 e XWayland. A integração Qt passa o identificador nativo da janela ao VTK, e a janela OpenGL X11 necessita de um XID. Na mesma sessão, a dev2 selecionou XCB antes de iniciar o Qt e desenhou o primeiro quadro. O diagnóstico registrou Qt 6.8.3, VTK 9.4.2, vtkXOpenGLRenderWindow e Mesa llvmpipe/OpenGL 4.5. Em caso de falha antes do primeiro quadro, o inicializador tenta o driver por software. O menu Ajuda permite consultar o backend. XWayland é necessário nas sessões Wayland.

## Operação e aparência

O navegador organiza arquivos por programa ou formato. As seis categorias científicas mostram propriedade, valor, unidade quando conhecida e origem. O comentário ORCA de um XYZ identifica o programa. O método depende de metadados, e um campo E sem unidade continua com unidade indeterminada.

A barra de ferramentas reúne as operações de arquivo, medidas, enquadramento, superfícies, espectros, trajetória e aparência. Os painéis podem ser redimensionados, destacados e recolhidos. F11 amplia a cena. A trajetória tem navegação, reprodução, pausa e velocidade. O menu de aparência controla cores, raios, brilho, eixos, numeração e antialiasing. A seleção tem anéis e medidas sobre a geometria.

![Janela Qt com cálculo Gaussian e espectro Raman do corpus público](img/interface-0.1.0.dev2.png)

O VTK desenha as esferas e cilindros analiticamente. As ordens duplas e triplas explícitas usam múltiplos cilindros. A identificação opcional de candidatos D–H···A usa D/A em N, O ou F, H···A até 2,5 Å, D···A até 3,5 Å e ângulo a partir de 120°. Os contatos entre átomos pesados usam a soma dos raios de van der Waals disponíveis. Ambos são critérios geométricos para sistemas sem periodicidade. A cena exibe até 500 pares de cada classe. A exportação PNG aceita ampliação até 4×, fundo transparente e DPI escolhido, com limite de 64 milhões de pixels.

## Verificações

Os 55 testes passaram a partir da wheel instalada em Ubuntu 24.04.5 com Python 3.12 e Xvfb. As preferências do desktop de teste são isoladas por janela para garantir que o estilo de uma execução anterior não interfira na próxima.

- O relato do laboratório documenta a dev1 em um Ryzen 7 5825U com 8 GB. A dev2 tem regressão independente com 24 átomos, três Al e 52 quadros. O teste verifica abertura no último quadro, seleção O20 → Al18, navegação, reprodução e retorno ao arquivo. A geometria original do laboratório não integrou o corpus.
- O corpus inclui outputs Gaussian e ORCA, xTB e CREST. O ensaio de interface também mede uma distância na água por clique, exporta PNG RGBA ampliado, abre CUBE real e traça Raman a partir de um cálculo Gaussian.
- A leitura da Hessiana cartesiana FCHK permite obter modos projetados com massas isotópicas. Foram confrontados 54 modos Gaussian com tolerância de 0,00001 cm⁻¹ e três frequências Q-Chem com tolerância de 0,025 cm⁻¹, compatível com as massas e os valores impressos. A CLI calcula ZPE, U, A, S e Cv da componente vibracional harmônica a uma temperatura explícita.
- Rotação em janela de 640 × 480, dez amostras com Mesa por software. O p95 foi 7,80 ms para 1.000 átomos e 13,99 ms para 10.000. O traçado simplifica temporariamente a cena durante o arraste. O p95 para exportação PNG foi 48,98 e 93,15 ms. Os resultados de GPU e disco no notebook dependem de ensaio físico.

A matriz por módulo, as pendências científicas e os limites por formato estão em [COVERAGE.md](COVERAGE.md). Esta edição é uma distribuição de desenvolvimento.
