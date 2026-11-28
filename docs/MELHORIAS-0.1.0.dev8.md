# LQCViw 0.1.0.dev8 para Ubuntu 24.04

Ao abrir uma estrutura, a cena principal adota o melhor tipo de evidência que o leitor reconhece para o quadro. MOL/SDF e FCHK podem fornecer conectividade explícita. ORCA e xTB podem fornecer pares eletrônicos. Uma molécula com apenas coordenadas passa pelo ABP geométrico. O método legado da dev7 continua disponível para comparação. Em uma célula 3D pequena, a cena desenha a vizinhança periódica a partir dos sítios e de suas imagens. [Matriz de rastreabilidade](MATRIZ_ABP.md)

## Como verificar no desktop

1. Abra um output xTB com tabela WBO final. Em **Analisar cálculo → Ligações e ordens**, selecione um par e exporte o CSV. A distância, o quadro e o índice podem ser conferidos no arquivo. [Captura da janela](img/interface-0.1.0.dev8.png)
2. Abra um POSCAR de NaCl. A coordenação aparece imediatamente. Selecione o Na e abra a ferramenta de coordenação periódica para ver os seis vizinhos e os deslocamentos de célula. [Captura da janela](img/coordenacao-0.1.0.dev8.png)
3. Para um XYZ de vários quadros, ative **Visualizador → Mostrar conectividade geométrica contínua**. Selecione um par calibrado e abra as medidas do mecanismo. O gráfico segue os quadros. A histerese opcional conserva o estado do par entre limiares ajustáveis.
4. Em um MOL V2000 com anéis aromáticos explícitos ou cargas formais, ative **Contatos geométricos**. Os candidatos direcionais, pares de cargas opostas e contatos de anéis podem ser inspecionados e exportados.
5. Para a geometria correspondente a um Molden restrito, use **Análise → Campos eletrônicos → Calcular índices de Mayer e Wiberg de Molden**. A fonte, o método e as unidades acompanham a tabela. A população de sobreposição de Mulliken tem sua própria grandeza em elétrons.

## ABP geométrico contra o legado

Avaliação de 78 estruturas, excluindo do ajuste as 47 identidades de CDK2 utilizadas para avaliação. A calibração ABP-G1 usa 132 estruturas deduplicadas das duas coleções RDKit. Os SDF/CCD incluem as coordenadas ideais e a tabela de referência. As métricas comparam os pares inferidos **somente das coordenadas** com os pares de referência. Elas não avaliam toda a química de uma molécula nem a ordem de ligação. [Benchmark](../benchmarks/abp_conectividade.py) · [Proveniência e SHA dos SDF](../benchmarks/data/ccd/ORIGEM.md)

| Conjunto | N | ABP verdadeiros / extras / ausentes | Legado verdadeiros / extras / ausentes | Precisão / revocação ABP |
|---|---:|---:|---:|---:|
| CDK2 | 47 | 2.089 / 0 / 0 | 2.089 / 0 / 0 | 100% / 100% |
| Pt não tetraédrico, exemplos esquemáticos de software | 3 | 15 / 17 / 0 | 15 / 20 / 0 | 46,88% / 100% |
| ASE G2, radicais e diatômicas | 5 | 8 / 0 / 0 | 8 / 0 / 0 | 100% / 100% |
| ASE G2, inorgânicos e hipervalentes | 5 | 14 / 0 / 0 | 14 / 0 / 0 | 100% / 100% |
| ASE S22, covalência intramolecular em dímeros | 3 | 18 / 0 / 0 | 18 / 0 / 0 | 100% / 100% |
| wwPDB CCD, centros metálicos | 6 | 561 / 8 / 5 | 561 / 8 / 5 | 98,59% / 99,12% |
| wwPDB CCD, cofatores e peptídeo | 6 | 328 / 0 / 0 | 328 / 0 / 0 | 100% / 100% |
| FCHK, água, DVB e MoOCl₄ | 3 | 27 / 0 / 0 | 27 / 0 / 0 | 100% / 100% |

A principal diferença operacional está no aproveitamento automático de evidência explícita e eletrônica. A extrapolação de raios em complexos mantém erros significativos. Os três diagramas de Pt contêm distâncias esquemáticas; o resultado mais relevante para cofatores metálicos é a linha independente do wwPDB. O estágio exploratório de calibração Fe–N está em `benchmarks/abp_metais.py` e não altera o algoritmo distribuído.

## Validação e pendências

Suíte do código-fonte em Ubuntu 24.04.5, Python 3.12, Qt/VTK, XCB e Xvfb com OpenGL por software: **92 testes aprovados**, incluindo os 82 da dev7. A wheel é comparada byte a byte com os módulos Python antes do empacotamento. O ZIP contém as instruções de instalação, a revisão de origem e o relatório. Os resultados da instalação limpa e a soma do ZIP acompanham a publicação.

A aceitação de todos os requisitos continua aberta. Entre os principais limites estão a cobertura de NBO e de matrizes irrestritas, a atribuição de ligações multicêntricas, a calibração de metais e de novos ambientes, o modelo de valência de ligação em sólidos, a validação universal em polímeros/proteínas e as análises topológicas completas. O teste físico desta distribuição e a comparação operacional controlada com Chemcraft/GaussView requerem o ambiente do laboratório. [Matriz por requisito](MATRIZ_ABP.md) · [Operações de GUI e CLI](OPERACOES_DEV8.md)
