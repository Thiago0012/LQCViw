# Rastreabilidade do motor ABP e do ambiente científico · dev8

A coluna de aceite se refere ao domínio indicado em cada linha. A referência para “arquivo” é a geometria selecionada, na ordem atômica do leitor. “Candidato” indica que o dado sustenta uma hipótese de visualização. Diagnóstico de uma ligação química requer avaliação adicional pelo pesquisador. As regressões preservam os 82 casos da dev7.

## Evidência reproduzível

- **E1 · Cena padrão.** No teste `test_default_connectivity_api_and_electronic_scene`, um derivado do output público de água do ORCA contém apenas um dos pares impressos. Abrir o arquivo gera uma ligação em `vtkMolecule`. Mudar o método para geometria gera duas na mesma estrutura. Os índices de Mayer do output original são conferidos separadamente em A01. [A01](../starter/tests/test_a01.py) · [Regressões ABP](../starter/tests/test_abp.py)
- **E2 · Janela e exportação.** Abrir xTB → selecionar par → medir → exportar CSV. C11–C12 no arquivo público exibe 1,32828 Å e WBO de 1,893. A comparação dos 20 pares com o arquivo nativo `wbo` aceita até 0,00051 de diferença pelo arredondamento de impressão. [Captura real](img/interface-0.1.0.dev8.png) · [Inspetor](../starter/lqcviw/ui/docks/bonds.py)
- **E3 · Dinâmica e materiais.** Uma trajetória controlada passa pelo carregador, navegação, gráfico, seleção e canal alfa do ator VTK. O ciclo de ida e volta testa histerese. A célula primitiva de NaCl gera 12 meios-segmentos na cena padrão e seis imagens para o sítio selecionado. O CSV conserva identificadores, vetor de translação, distância e peso. NaCl, SiC e Cu têm 6, 4 e 12 primeiros vizinhos nas células de ensaio. [Regressões](../starter/tests/test_abp.py) · [Coordenação](../starter/lqcviw/analysis/crystals.py)
- **E4 · Interações.** Dímero de benzeno paralelo deslocado no S22/ASE, com anéis declarados no MOL de ensaio. A janela mostra os traços aromáticos e o contato, seleciona a linha entre centroides e exporta a tabela. Pares iônicos, direção de halogênio e calcogênio, cátion–π e ânion–π têm controles geométricos separados. [Detecção](../starter/lqcviw/analysis/interactions.py) · [Testes](../starter/tests/test_abp.py)
- **E5 · Matrizes eletrônicas.** H₂/STO-3G de teste fecha a contagem de dois elétrons, Mayer e Wiberg unitários e a população analítica de sobreposição. A água pública em Molden passa pela janela e exportação dos três pares. Teste rejeita o arquivo deslocado 0,01 Å. [Cálculo](../starter/lqcviw/analysis/populations.py) · [Testes](../starter/tests/test_abp.py)
- **E6 · Medidas independentes.** Os cortes de ABP-G1 foram ajustados antes da inclusão do wwPDB CCD. O benchmark oculta os pares da referência em todos os métodos geométricos. O relatório discrimina os erros por família. Os 12 SDF de avaliação têm SHA-256 e origem registrados. [Comparação](MELHORIAS-0.1.0.dev8.md) · [Corpus](../benchmarks/data/ccd/ORIGEM.md) · [Script](../benchmarks/abp_conectividade.py)

## Requisitos científicos, código e aceite

Os caminhos nesta tabela são relativos a `starter/lqcviw/`. As referências E1–E6 acima dão acesso aos testes e às evidências visuais correspondentes.

| Requisito | Implementação e evidência | Limite e aceite |
|---|---|---|
| Auditoria dev7 1–2 · eliminar 1,20 como padrão e adaptar por par | `model/connectivity.py:infer_bonds` usa `model/abp.py:adaptive_pairs`. A GUI, CLI e valência RDKit usam o novo caminho. E1, E6 | Validado para o padrão. O modo Legado é explícito. |
| Auditoria 3 · Mayer na cena convencional | `io/orca_bonds.py`, `model/abp.py:perceive`, `ui/main_window.py`, `render/scene.py`. E1 | Validado para tabelas ORCA reconhecidas. Ausência por corte continua indisponível. |
| Auditoria 4, 5 e 7 · oito camadas e consolidação | ABP-01 a ABP-08 abaixo, `ui/docks/bonds.py`. E1–E6 | Parcial por domínio. |
| Auditoria 6 · função contínua | `model/abp.py:geometric_score`, `render/annotations.py:transition_lines`, `ui/main_window.py`. E3 | Validado para pares calibrados. |
| Auditoria 8 · acabamento operacional | `ui/preferences.py`, `ui/appearance.py`, `ui/docks/workbench.py`. E2–E4 e G02 | Parcial. Não há estudo comparativo de usabilidade em bancada. |
| ABP-01 · tabelas explícitas, ordens simples, duplas, triplas, aromáticas e fracionárias | `io/mol.py`, `io/fchk_bonds.py`, `render/scene.py`. A01, E4, E6 | V2000 preserva tipos 1–4 e FCHK conserva RBond recíproco. Dados conflitantes no FCHK disparam diagnóstico. Ainda não há leitor de ligação explícita para todos os formatos. |
| ABP-02 · Mayer e Wiberg, xTB e etapa correta | `io/orca_bonds.py`, `io/xtb_bonds.py`, `io/trajectories.py`. E1, E2 | ORCA por geometria unívoca, xTB por single point final reconhecido. Sem arredondamento do índice a ordem inteira. |
| ABP-02 · índices independentes de matrizes | `analysis/populations.py`, `ui/docks/bonds.py`. E5 | Molden com orbitais restritos, ocupações 0/2, até 600 AOs e coordenadas compatíveis a 10⁻⁵ Å. Não generalizado a ECP, irrestrito ou multirreferência. |
| ABP-02 · NBO, Mulliken e Löwdin | E5. Mayer usa PS; Wiberg usa a densidade na base Löwdin simétrica. População de sobreposição Mulliken é uma quantidade assinada, em elétrons. Cargas lidas têm esquema próprio em A01. | Parcial. A leitura geral de tabelas NBO/NAO impressas e de outras convenções permanece pendente. |
| ABP-03 · raios, distribuição, ambiente, escala e cKDTree | `model/abp.py`, `benchmarks/abp_calibracao.py` na raiz. E6 | 14 pares calibrados. Extrapolação usa Cordero e Pyykkö–Atsumi. Não há tabela experimental condicionada por ordem, raios iônicos por estado/coordenação ou inferência universal de protonação. |
| ABP-04 · valência, carga, multiplicidade, aromaticidade e ressonância | `model/connectivity.py:perceive_bond_orders`, `io/mol.py`, `render/annotations.py`. G01, A01, E4 | RDKit opcional no domínio declarado. Aromático explícito é representado visualmente. Ressonância geral e atribuição automática de estado de oxidação pendentes. |
| ABP-04 · metal–ligante, metal–metal e organometálicos | `model/abp.py:geometric_environment`, E1, E3, E6 | O par geométrico de metal de transição é identificado como candidato no inspetor/CLI. SDF explícito é preservado. A extrapolação comete erros nos complexos. |
| ABP-04 · sistemas multicêntricos, deficientes em elétrons e hipervalentes | E6 cobre a conectividade de ClF₃; E5 pode informar índices entre pares | Parcial para hipervalentes; não há atribuição comprovada de ligações três-centros. |
| ABP-05 · hidrogênio, halogênio e calcogênio | `analysis/interactions.py`, `render/annotations.py`, `ui/docks/properties.py`. E4, G01 | Triagem de H explícito ligado a N/O/F; Cl/Br/I monocoordenado ou S/Se/Te dicoordenado diante de N/O/S, ângulo ≥150° e soma vdW ASE. Ângulo é filtro operacional. Doadores e ambientes adicionais ficam em aberto. |
| ABP-05 · cátion–π, ânion–π e empilhamento | Mesmos arquivos, ciclo explícito por RDKit, normal por SVD. E4 | Anéis aromáticos V2000 de 5–6 membros, empilhamento paralelo, íon com carga formal. O sinal da carga não determina o potencial eletrostático da face. Empilhamento em T, anéis implícitos e validação energética pendentes. |
| ABP-05 · contatos, pontes salinas e coordenação | `io/mol.py`, `analysis/interactions.py`, `analysis/crystals.py`. E3, E4 | Contato próximo por vdW; par salino candidato até 4 Å com cargas formais opostas. Coordenação periódica é geométrica. |
| ABP-05 · QTAIM, NCI, IGMH e ELF | Módulo A02 e `test_a02.py`. NCI por campo de densidade declarado; CSV via GUI/CLI | QTAIM, ELF, LOL e IGMH completos continuam pendentes. O programa não atribui energia a um contato geométrico. |
| ABP-06 · função contínua, formação, ruptura e reprodução | `model/abp.py`, `ui/docks/reaction.py`, `render/annotations.py`. E3, Q04 | Intervalos por par fixam 0,9 e 0,1 como âncoras de desenho. Cores e alfa não codificam ordem quântica. Em IRC/NEB/SCAN reconhecido a função é ativada na abertura quando o quadro admite percepção geométrica. |
| ABP-06 · histerese, transferência de prótons e mudanças de coordenação | `ui/main_window.py`; E3 | Histerese opcional em torno de 0,5. Salto não adjacente reinicia a memória. Não há classificação automática geral de mecanismo ou transferência de próton. |
| ABP-06 · topologia vibracional | `render/scene.py:move_positions`, G02/Q03 | Animação de modo atualiza coordenadas com a topologia fixa. Ensaio de fluidez no Ubuntu em nuvem. |
| ABP-07 · PBC, imagem, célula, sólidos iônicos, covalentes e metálicos | `model/abp.py`, `analysis/crystals.py`, `ui/docks/materials.py`. E3; A04 | Coordenação automática por sítio, células 3D até 128 sítios, corte de 6 Å e peso >0,2 no desenho. Imagens referenciadas à célula do quadro. O raio do inspetor é ajustável. |
| ABP-07 · supercélulas, amorfos e valência de ligação | A03/A04, E3 | Há busca em imagens periódicas. Faltam construção/exportação de supercélula geral, comparação sistemática de sólidos amorfos e valência de ligação para pares iônicos parametrizados. |
| ABP-08 · prioridade, alternativas e correções | `model/abp.py:perceive`, `ui/docks/bonds.py`. E1–E3 | Tabela explícita precede inferência; PBC usa imagens; moléculas isoladas com tabela eletrônica elegível usam pares impressos. Método alternativo e correções de distância ficam acessíveis. Fusão/confiança de toda fonte eletrônica e persistência por par seguem parciais. |

## Classes químicas e alcance da validação

| Classe solicitada | Evidência independente disponível | Estado |
|---|---|---|
| Moléculas orgânicas, hidrocarbonetos, heteroátomos e anéis aromáticos | RDKit/CDK2, FCHK DVB, dímero benzeno ASE, E2/E4/E6 | Ligações testadas no conjunto de avaliação; estereoquímica e ressonância gerais abertas. |
| Inorgânicos e hipervalentes | ASE G2 e FCHK MoOCl₄, E6 | Subconjunto validado. |
| Organometálicos, complexos e coordenação | B12/CNC, HEM/HEC, FES/SF4 e três casos esquemáticos Pt, E6 | Erros de distância publicados. |
| Radicais e camada aberta | G2 CH₃, CH₂ tripleto, O₂, BeH; cargas e canais onde impressos | Conectividade testada. Índices irrestritos gerais pendentes. |
| Multicêntricas e deficientes em elétrons | Modelo atual registra pares | Pendente de modelo e referência independente. |
| Sólidos iônicos e metálicos e sistemas periódicos | NaCl, Cu, SiC; E3 | Vizinhança 3D testada, domínios e limites em ABP-07. |
| Supramoleculares e agregados | S22 (água, amônia, metano, benzeno); E4/E6 | Triagem restrita às geometrias e representações descritas. |
| Biomoléculas, macromoléculas e polímeros | ATP, NAD, FAD, SAM, PLP e GSH. Núcleo G01 testa escala espacial | Há cofatores e peptídeo. Faltam benchmarks de proteínas, macromoléculas inteiras e polímeros. |
| Cristalinos e amorfos | COD SiC e células de referência | Aceite de amorfos aberto. |
| Estados de transição, mecanismos e trajetórias | Q03/Q04/G02, E3 | Navegação e geometria testadas. Faltam referências por quadro em mecanismos mais diversos para qualificar a conectividade. |

## Representação, interface e fluxos

| Requisito | Onde verificar | Estado e limite |
|---|---|---|
| Ligações simples, duplas, triplas, aromáticas e fracionárias | `render/scene.py`, `render/annotations.py`, `ui/docks/bonds.py`; E1, E2, E4 | Cilindros de ordem formal e traço deslocado para V2000 aromático. Índice eletrônico aparece com precisão no inspetor. FCHK fracionário não recebe ordem inteira fictícia. |
| Covalência, coordenação, H, contatos, pares indeterminados e ligações em transformação | E1–E4 | Linhas por classe, coordenação por imagem e opacidade contínua. Uma topologia inferida continua identificada por método. Distinção visual de todo tipo de par não está universalizada. |
| Espessura, cor, transparência, estilo, visibilidade e ficha do par | `ui/appearance.py`, `ui/docks/bonds.py`; E2/E4, G02 | Escala, cor por elemento, estilo e visibilidade das camadas. Selecionar linha indica origem/distância/índice. Manipulação de todos os atributos individualmente por ligação e clique direto em todo cilindro ficam pendentes. |
| Iluminação, material, proporções, FXAA, perspectiva e fundo branco | `render/scene.py`, `ui/appearance.py`, `render/camera.py`. G02 e E2 | Operacional. Predefinições para estrutura, complexos, cristais, biomoléculas e superfície. Aceite físico e equivalência de acabamento em aberto. |
| Seleção individual/múltipla, rótulos, medidas, superfície e PNG de publicação | G01, G02, Q07, A05, E2 | Ensaios com Qt/VTK e exportações reais. Há limites de rótulos e de grade. |
| Barra horizontal, menus científicos/contextuais, árvore, abas, inspetores, propriedades e atalhos | `ui/main_window.py`, `ui/docks/workbench.py`, `ui/preferences.py`; G02, E2–E4 | Abertura da ferramenta pelo resultado e navegação na janela. Opções avançadas do inspetor agrupadas. Revisão tipográfica em todas as resoluções e aceitação de usabilidade abertas. |
| Gerenciamento de projetos, comparação simultânea e preferências | A07, G02, `project/store.py` | Reabre projeto e sobrepõe estruturas; persistência de sessões multiarquivo completa e comparação de múltiplos painéis pendentes. |
| Visualização molecular, construção/edição e análise de cálculos | G01/G02/G03/Q01/Q02 e relatório dev7 | Janela operacional. Editor de coordenadas com desfazer/refazer; construtor completo pendente. |
| Ligações/interações e mecanismos reacionais | E1–E4 e Q04 | Fluxos parciais segundo os formatos e evidências acima. |
| Estrutura eletrônica e espectroscopia | Q07/Q08 e E5 | Orbitais, superfícies e espectros cobertos pelos respectivos testes. RMN/ECD e casos avançados abertos. |
| Cristalografia/materiais, dinâmica e análises avançadas | A02/A03/A04 e E3 | Célula/planos/coordenação/RDF, MSD por CLI, amostras NCI. Outros módulos permanecem parciais. |
| Modelo de dados sincronizado entre ambientes | `model/records.py`, `ui/main_window.py`, G02, E1–E5 | A geometria, o quadro e o documento são compartilhados nos fluxos verificados. |
| Auditoria individual das operações de GUI e CLI | [Inventário de comandos](OPERACOES_DEV8.md), [auditoria anterior](MELHORIAS-0.1.0.dev7.md) | Distingue operação exercitada de comando com evidência apenas no núcleo. |
| Validação universal, falsos positivos/negativos, precisão, revocação, classe e ordem | E2, E5, E6 | Métricas por família para conectividade; controles independentes para WBO e matrizes. Faltam matriz de confusão universal para classes e ordens, comparações cegas com operadores e arquivos instrumentais adicionais. |
| Estabilidade das animações, tempo, uso de memória e usabilidade | INF03, G02, Q03, E3 e [validação](VALIDACAO.md) | Ensaios gráficos na nuvem; ausência de avaliação humana controlada, de memória por classe e de repetição física desta versão. |
| Referências e licenças de Chemcraft, GaussView, Open Babel, RDKit e demais bibliotecas | [Matriz de fontes](MATRIZ_FONTES.md), [manifesto](MANIFESTO_FONTES.json) e E6 | Manual público do Chemcraft e benchmarks reprodutíveis. Falta comparação experimental com operadores e binários licenciados. |
| Checkpoints A–F, F0–F6, C1–C8, Git, ZIP, SHA e privacidade | [Estado](ESTADO_PROJETO.json), [mapa de execução](MAPA_EXECUCAO.md) e [relatório](MELHORIAS-0.1.0.dev8.md) | A implementado; B–F entregues parcialmente conforme linhas acima. Distribuição para teste preserva versões anteriores. O corpus publicado é público ou de regressão controlada. |

[Cena padrão cristalina em NaCl](img/coordenacao-0.1.0.dev8.png)

## Dev9

Na dev9, candidatos de ABP-G1 omitidos pela tabela eletrônica verificada são discriminados no desenho, inspetor, CLI e CSV. Regressão em test_abp.py com output ORCA derivado. Permanecem abertas a associação universal de tabelas e a cobertura metálica. [Relatório](MELHORIAS-0.1.0.dev9.md)

## Contexto de coordenação após dev9

Para coordenadas moleculares sem conectividade explícita ou índice eletrônico, a presença de N, O, F, P, S, Cl, Se, Br ou I compartilhado por dois centros de transição ou alcalino-terrosos torna indeterminada a atribuição de uma ligação direta pelos comprimentos. O ABP mostra o par em tracejado e identifica os possíveis átomos em ponte no inspetor/CSV e em `pair_report`. Uma ligação direta pode coexistir com a ponte. A leitura eletrônica e a topologia explícita conservam precedência. A regra não determina multicentricidade quântica.

Comparação retrospectiva, entrando somente com coordenadas e conferindo a tabela de conexões wwPDB CCD. FP e FN contam apenas as ligações diretas. O comando `PYTHONPATH=starter python benchmarks/abp_pontes.py` informa também quantas atribuições ficaram indeterminadas.

| Conjunto | Dev9 TP / FP / FN | Nova decisão TP / FP / FN | Indeterminados (positivos na referência) |
|---|---|---|---|
| 12 estruturas CCD | 889 / 8 / 5 | 889 / 1 / 5 | 7 (0) |
| 17 estruturas CCD externas | 876 / 14 / 33 | 876 / 0 / 33 | 14 (0) |
| 63 estruturas do conjunto de calibração | 3650 / 45 / 53 | 3648 / 9 / 55 | 38 (2) |

No conjunto externo, a precisão passou de 98,43% para 100% e a revocação permaneceu em 96,37%. As 17 estruturas já haviam sido examinadas na dev8/dev9. Teste prospectivo em uma nova família metálica continua pendente.

## Dev11 · caminhos polares

A triagem encontra pares de centros ligados a um mesmo sítio no grafo local. Na heurística molecular, os centros têm eletronegatividade de Allen abaixo da do H, e o sítio compartilhado tem valor igual ou superior à referência H. Átomos sem valor documentado ficam sem classificação. A referência no H é uma convenção de triagem do LQCViw. Uma diferença de eletronegatividade entre átomos neutros não prova doação, valência ou multicentricidade. [Allen, JACS 111, 9003 (1989)](https://doi.org/10.1021/ja00207a003)

A inspeção separa o caminho de duas arestas da decisão sobre uma ligação direta. Tabelas explícitas e índices eletrônicos mantêm precedência, incluindo índices fracionários e seus limites de impressão. A cena sinaliza um terceiro lado geométrico indeterminado quando sua classe não foi calibrada e o usuário não definiu intervalo. Os caminhos periódicos por imagens continuam separados.

O ensaio CCD de 12, 17 e 63 componentes manteve as contagens de ligações diretas da dev10 nas três partições. Na partição externa (17), TP 876, FP 0 e FN 33. A cobertura topológica ampliou-se, sem ganho de precisão demonstrado nesse conjunto.

Foram incorporados nove intervalos complementares obtidos do arquivo MMFF94_hypervalent.sdf na revisão RDKit 2351e36e8c3afd1edeead05601a3bef88a7ad637, SHA-256 92fd892a09020a7e6b363f470e9b35a465e4a2e73257ccefc6014f88f6a33e8d. Execute benchmarks/abp_complementar.py com o caminho do SDF. O ajuste exclui identidades presentes no CCD e reserva pelo digest do SMILES aproximadamente 25% das identidades restantes. Os extremos, a contagem de positivos e o número de moléculas constam em PAIR_EVIDENCE, em Å. As nove classes são H–Si, H–P, C–Si, C–P, C–I, N–P, P–S, P–Cl e S–S. O controle das nove classes preservou as contagens de erro do prior (um falso positivo de H–P). A validação de C–I e P–Cl tem um único positivo reservado por classe. Distâncias calculadas do MMFF não substituem distribuições experimentais. Al–O, Si–O e Na–O continuam sem intervalo específico calibrado.

## Imagens periódicas após a dev11

Para cada aresta geométrica A(0)–X(s) aceita na vizinhança de Hoppe de A (corte de 6 Å, peso superior a 0,2), o inspetor reúne A(−s) em torno de X(0). Combinações de dois centros distintos nesse referencial produzem caminhos A–X–B. Dois centros podem ter o mesmo ID cristalográfico em imagens diferentes. O modelo armazena os vizinhos e indexa as combinações sob demanda. A seleção mostra as imagens na cena e o CSV registra as translações e as medidas. A triagem de eletronegatividade neutra e a atribuição geométrica de vizinhança continuam sujeitas aos limites da dev11.

Com os intervalos e o algoritmo da dev11 fixados, o controle de quartzo experimental apresentou seis caminhos Si–O–Si. Cada um dos dois refinamentos de rutilo apresentou doze caminhos Ti–O–Ti. Todos os pares de sítios e translações coincidiram com a primeira esfera de referência reconstruída por lista de vizinhos ASE e coordenação tetraédrica ou octaédrica conhecida. Na célula primitiva de NaCl, as seis imagens de Na em torno do Cl produziram doze ângulos retos e três rasos. O caso inclui uma translação de duas células do representante do Na. [Fontes](../benchmarks/data/cod/ORIGEM.md) · [Captura](img/quartzo-pontes-periodicas.png)

No modo automático molecular, uma janela manual de distâncias seleciona somente candidatos sem índice impresso. A conectividade eletrônica verificada continua presente, inclusive quando um par impresso cai fora da janela. Teste realizado com tabela Mayer truncada de uma geometria ORCA. As métricas metal–metal do conjunto CCD e os 23 intervalos calibrados da dev11 permanecem as referências para os casos moleculares.

**Controle prospectivo molecular.** Sete componentes wwPDB CCD adicionais (Be, Al, Au, Rh, Ru e W) ficaram fora dos conjuntos anteriores. A referência só foi revelada ao comparar o grafo final. Automático e legado obtiveram 122 TP, 0 FP e 0 FN nesse recorte de estruturas ideais. Os 33 FN do conjunto externo anterior continuam abertos. [Corpus, seleção e reprodução](../benchmarks/data/ccd/ORIGEM.md)
