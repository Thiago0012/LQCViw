# Índice de engenharia

A [especificação Markdown](ESPECIFICACAO.md) é a referência de trabalho. A [versão Word](LQCViw_Especificacao_Tecnica.docx) preserva a edição de leitura. O [mapa de execução](MAPA_EXECUCAO.md) orienta a manutenção. Consulte [o mapa de módulos](MAPA_MODULOS.json) pelo ID para localizar `target_paths`, `test_path` e critérios de aceitação. O [estado do projeto](ESTADO_PROJETO.json) registra o checkpoint vigente.

## Onde encontrar cada assunto

- Interface, menus e visualizadores de referência ([§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§03](ESPECIFICACAO.md#03--menus-e-interação), [§05](ESPECIFICACAO.md#05--hierarquia-das-fontes-e-estratégia-de-integração), [§13](ESPECIFICACAO.md#13--fontes-e-referências-técnicas), [§15](ESPECIFICACAO.md#15--acervo-de-fontes-para-auditoria-e-implementação)).
- Contratos de dados, formatos e interoperabilidade ([§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade)).
- Geometria, renderização e algoritmos gráficos ([§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares)).
- Estrutura eletrônica, superfícies e populações ([§08](ESPECIFICACAO.md#08--matemática-e-convenções-de-estrutura-eletrônica), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares)).
- Vibrações, mecanismos, energia e espectros ([§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares)).
- Topologia, dinâmica, cristais e exportação ([§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares)).
- Desempenho, distribuição, tolerâncias e aceite ([§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição), [§12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação)).
- [Imagem de interface](../assets/interface_referencia.png), [acervo de fontes candidatas](MANIFESTO_FONTES.json), [dependências declaradas do starter](../starter/pyproject.toml) e [evidências de testes](VALIDACAO.md).

## Cruzamento por módulo

Para cada módulo, consulte a especificação e a matriz de aceite antes de alterar o código. Os caminhos abaixo abrem a implementação e o teste principal. O mapa JSON lista os demais caminhos existentes e os alvos futuros. [Cobertura e pendências](COVERAGE.md) · [Mapa estruturado](MAPA_MODULOS.json)

| ID e fase | Especificação | Dependências por ID | Implementação e teste | Bibliotecas e fontes de consulta |
|---|---|---|---|---|
| **INF01** · F0 | [§05](ESPECIFICACAO.md#05--hierarquia-das-fontes-e-estratégia-de-integração), [§12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação), [§13](ESPECIFICACAO.md#13--fontes-e-referências-técnicas), [§15](ESPECIFICACAO.md#15--acervo-de-fontes-para-auditoria-e-implementação) | — | [decisions](../docs/decisions) · [teste INF01](../starter/tests/test_inf01.py) | 25 fontes catalogadas, 6 prioritárias e 3 especializadas com revisão fixada |
| **INF02** · F1 | [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados) | INF01 | [records.py](../starter/lqcviw/model/records.py) · [teste INF02](../starter/tests/test_inf02.py) | NumPy no starter |
| **G01** · F1 | [§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | INF02 | [xyz.py](../starter/lqcviw/io/xyz.py) · [teste G01](../starter/tests/test_g01.py) | NumPy, PySide6, VTK ou AvogadroLibs |
| **G02** · F1 | [§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§03](ESPECIFICACAO.md#03--menus-e-interação), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G01 | [styles.py](../starter/lqcviw/render/styles.py) · [teste G02](../starter/tests/test_g02.py) | PySide6, VTK ou AvogadroLibs; PyMOL como referência |
| **Q01** · F2 | [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i) | INF02 | [registry.py](../starter/lqcviw/io/registry.py) · [teste Q01](../starter/tests/test_q01.py) | cclib, cclib-data |
| **Q02** · F2 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i) | Q01, G01 | [optimization.py](../starter/lqcviw/analysis/optimization.py) · [teste Q02](../starter/tests/test_q02.py) | cclib, cclib-data, PyQtGraph |
| **G03** · F2 | [§03](ESPECIFICACAO.md#03--menus-e-interação), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G01, INF02 | [commands.py](../starter/lqcviw/editor/commands.py) · [teste G03](../starter/tests/test_g03.py) | AvogadroLibs, RDKit, OpenBabel |
| **Q03** · F3 | [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia) | Q01, G01 | [vibrations.py](../starter/lqcviw/analysis/vibrations.py) · [teste Q03](../starter/tests/test_q03.py) | cclib, VTK ou AvogadroLibs; IQmol3 como referência |
| **Q04** · F3 | [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q01, Q02 | [reaction.py](../starter/lqcviw/analysis/reaction.py) · [teste Q04](../starter/tests/test_q04.py) | cclib, PyQtGraph |
| **Q05** · F3 | [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação) | Q01 | [thermo.py](../starter/lqcviw/analysis/thermo.py) · [teste Q05](../starter/tests/test_q05.py) | cclib, NumPy, PyQtGraph |
| **Q06** · F3 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia) | G01, Q01 | [crest.py](../starter/lqcviw/io/crest.py) · [teste Q06](../starter/tests/test_q06.py) | Outputs CREST, ASE, NumPy |
| **Q07** · F4 | [§08](ESPECIFICACAO.md#08--matemática-e-convenções-de-estrutura-eletrônica), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q01, G02 | [wavefunction.py](../starter/lqcviw/io/wavefunction.py) · [teste Q07](../starter/tests/test_q07.py) | PySCF, VTK; IQmol3 e Molden como referências |
| **Q08** · F4 | [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia) | Q01, Q03 | [spectra.py](../starter/lqcviw/analysis/spectra.py) · [teste Q08](../starter/tests/test_q08.py) | cclib, PyQtGraph; Gabedit como referência |
| **A01** · F4 | [§08](ESPECIFICACAO.md#08--matemática-e-convenções-de-estrutura-eletrônica), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q07 | [populations.py](../starter/lqcviw/analysis/populations.py) · [teste A01](../starter/tests/test_a01.py) | cclib, PySCF, Multiwfn |
| **A02** · F5 | [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q07, A01 | [topology.py](../starter/lqcviw/analysis/topology.py) · [teste A02](../starter/tests/test_a02.py) | Multiwfn, Critic2 |
| **A03** · F5 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G01, INF02 | [dynamics.py](../starter/lqcviw/analysis/dynamics.py) · [teste A03](../starter/tests/test_a03.py) | ASE, MDAnalysis; OVITO e VMD como referências |
| **A04** · F5 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G02, INF02 | [crystals.py](../starter/lqcviw/io/crystals.py) · [teste A04](../starter/tests/test_a04.py) | ASE, pymatgen; Jmol e VESTA como referências |
| **A05** · F5 | [§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação) | G02, Q05, Q08 | [images.py](../starter/lqcviw/export/images.py) · [teste A05](../starter/tests/test_a05.py) | Backend gráfico a selecionar; PyMOL como referência |
| **A06** · F5 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição) | Q01 | [process.py](../starter/lqcviw/integrations/process.py) · [teste A06](../starter/tests/test_a06.py) | Conversores locais e SSH/SFTP opcionais (§06, §10) |
| **A07** · F6 | [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição) | INF02, Q01 | [store.py](../starter/lqcviw/project/store.py) · [teste A07](../starter/tests/test_a07.py) | Contratos de projeto e plugins (§04, §10–11) |
| **INF03** · F6 | [§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição), [§12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação) | G01, G02, G03, Q01, Q02, Q03, Q04, Q05, Q06, Q07, Q08, A01, A02, A03, A04, A05, A06, A07 | [benchmarks](../benchmarks) · [teste INF03](../starter/tests/test_inf03.py) | pytest, Xvfb, Ubuntu 24.04, GitHub Actions e CycloneDX |

## Acervos disponíveis

O lock contém os seis componentes prioritários, mais CREST, RDKit e ASE. cclib e PyQtGraph estão registrados como submódulos. As sete demais revisões podem ser materializadas em vendor pelo script de aquisição. Os arquivos de licença consultados e seus hashes constam por componente. [Lock das fontes](../vendor/source-lock.json) · [Auditoria por componente](AUDITORIA_FONTES.md) · [Avisos e usos](../THIRD_PARTY_NOTICES) · [Manifesto](MANIFESTO_FONTES.json)

## Insumos e portões de fase

Consulte o checkpoint por fase para retomar a execução. A matriz por ID discrimina os testes com outputs reais, os casos analíticos e os critérios científicos ou de plataforma em aberto. [Estado atual](ESTADO_PROJETO.json) · [Cobertura](COVERAGE.md) · [Validação](VALIDACAO.md) · [Especificação §12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação)

## Checkpoint 0.1.0.dev2

O diagnóstico gráfico (INF03), a seleção e a trajetória (G01/G02), as Hessianas FCHK e a termoquímica harmônica (Q03/Q05) têm evidências no [relatório da distribuição](MELHORIAS-0.1.0.dev2.md). O [estado](ESTADO_PROJETO.json) registra o canal de acesso e o que depende de validação adicional.

## Checkpoint 0.1.0.dev3

Para investigar um clique na árvore, consulte [workbench](../starter/lqcviw/ui/docks/workbench.py). A correspondência ponto → quadro está em [reaction_paths](../starter/lqcviw/io/reaction_paths.py). Os controles de [vibrações](../starter/lqcviw/ui/docks/vibrations.py), [termoquímica](../starter/lqcviw/ui/docks/thermo.py) e [orbitais](../starter/lqcviw/ui/docks/orbitals.py) usam os módulos Q03, Q05 e Q07. [Evidências e limitações](MELHORIAS-0.1.0.dev3.md)

## Checkpoint 0.1.0.dev4

Consulte o [leitor ORCA NEB](../starter/lqcviw/io/orca_neb.py) e o [parser de pontos IRC Gaussian](../starter/lqcviw/io/reaction_paths.py) para Q04. O cálculo de potencial e densidade de spin está em [estrutura eletrônica](../starter/lqcviw/analysis/electronic.py). [Resultados e limites](MELHORIAS-0.1.0.dev4.md)

## Checkpoint 0.1.0.dev5

Para Q01/Q03, a [verificação de origem dos modos](../starter/lqcviw/io/vibration_reference.py) confere as tabelas do arquivo. Para G01/G02, a [cena VTK](../starter/lqcviw/render/scene.py) atualiza posições sem recriar a molécula. Q08 integra a seleção no [espectro](../starter/lqcviw/ui/docks/spectra.py). [Resultados e ensaios](MELHORIAS-0.1.0.dev5.md)

## Checkpoint 0.1.0.dev6

Para C2/Q04, consulte o [leitor de IRC ORCA](../starter/lqcviw/io/orca_irc.py), a [análise de caminhos](../starter/lqcviw/analysis/reaction.py) e o [painel de mecanismos](../starter/lqcviw/ui/docks/reaction.py). A [matriz de fontes](MATRIZ_FONTES.md) registra bibliotecas integradas e referências por ciclo.

## Checkpoint 0.1.0.dev7

Para G01/A01 consulte [leitura de Mayer](../starter/lqcviw/io/orca_bonds.py), [inspetor de ligações](../starter/lqcviw/ui/docks/bonds.py) e [inferência](../starter/lqcviw/model/connectivity.py). Para A03/A04 consulte [painel periódico](../starter/lqcviw/ui/docks/materials.py) e [seção de Miller](../starter/lqcviw/analysis/crystals.py). [Resultados por operação](MELHORIAS-0.1.0.dev7.md)

## Checkpoint 0.1.0.dev8

Para identificar o caminho de desenho do par e a validação, consulte a matriz ABP. Para dados de calibração e corpus independente, consulte os benchmarks por domínio. [Evidências e limites](MATRIZ_ABP.md) · [Resultados quantitativos](MELHORIAS-0.1.0.dev8.md)

## Dev9

G03 usa editor/builder.py e ui/docks/builder.py; G02 usa ui/docks/reference.py; Q07/Q08 usam orbitals.py e spectra.py; A03/A04 usam dynamics.py e materials.py; A07 usa project/store.py. [Relatório](MELHORIAS-0.1.0.dev9.md)

Na dev10, G03 usa [gestos e seleção na cena](../starter/lqcviw/ui/docks/editor_canvas.py), Q07 usa [campos e orbitais Molden](../starter/lqcviw/io/wavefunction.py), Q08 usa [RMN por núcleo](../starter/lqcviw/ui/docks/nmr.py) e A02 usa o [adaptador Critic2](../starter/lqcviw/integrations/critic2.py). A [matriz ABP](MATRIZ_ABP.md) detalha a avaliação dos centros com ligantes compartilhados.

Dev11 · G02 acessa resultados com `ui/docks/catalog.py`, populações com `ui/docks/charges.py` e pontes com `ui/docks/bonds.py`. G03 opera reflexões em `editor/builder.py`. A01 usa `model/abp.py` e `model/allen.py`. A03 inclui `io/lammps.py` e `analysis/dynamics.py`. [Evidências](MELHORIAS-0.1.0.dev11.md)

Pós-dev11 · A01/A04 usa `model/periodic_bridges.py` e o inspetor em `ui/docks/bonds.py`. [Corpus e atribuição](../benchmarks/data/cod/ORIGEM.md) · [Captura de quartzo](img/quartzo-pontes-periodicas.png).
