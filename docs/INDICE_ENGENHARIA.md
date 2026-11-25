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

O quadro registra a linha de base da importação. Os caminhos-alvo e os 21 testes por ID estão planejados no mapa. Os testes apontados aqui são casos sintéticos da suíte inicial. As fontes técnicas são candidatas de consulta e avaliação nos termos do [manifesto](MANIFESTO_FONTES.json) e da [estratégia de licenças](ESPECIFICACAO.md#05--hierarquia-das-fontes-e-estratégia-de-integração).

| ID e fase | Especificação | Dependências por ID | Código e evidência iniciais | Bibliotecas e fontes para consulta |
|---|---|---|---|---|
| **INF01** · F0 | [§05](ESPECIFICACAO.md#05--hierarquia-das-fontes-e-estratégia-de-integração), [§12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação), [§13](ESPECIFICACAO.md#13--fontes-e-referências-técnicas), [§15](ESPECIFICACAO.md#15--acervo-de-fontes-para-auditoria-e-implementação) | — | Catálogo e listagem local ([acquire_sources.py](../tools/acquire_sources.py), [MANIFESTO_FONTES.json](../docs/MANIFESTO_FONTES.json)). Teste do ID a criar. | 24 entradas do manifesto, 6 tier 1 |
| **INF02** · F1 | [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados) | INF01 | `Calculation` verifica átomos e coordenadas ([core.py](../starter/lqcviw/core.py)). Teste do ID a criar. | NumPy no starter |
| **G01** · F1 | [§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | INF02 | `load`, `read_xyz`, `distance`, `angle`; janela experimental ([core.py](../starter/lqcviw/core.py), [gui.py](../starter/lqcviw/gui.py)). [test_xyz, test_measures, test_truncated, test_unknown_atom, test_undefined_angle](../starter/tests/test_core.py). | NumPy, PySide6, VTK ou AvogadroLibs |
| **G02** · F1 | [§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§03](ESPECIFICACAO.md#03--menus-e-interação), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G01 | Ball-and-stick e enquadramento da câmera experimentais ([gui.py](../starter/lqcviw/gui.py)). Teste do ID a criar. | PySide6, VTK ou AvogadroLibs; PyMOL como referência |
| **Q01** · F2 | [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i) | INF02 | `read_cclib`; corpus de outputs ausente ([core.py](../starter/lqcviw/core.py)). Teste do ID a criar. | cclib, cclib-data |
| **Q02** · F2 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i) | Q01, G01 | Planejado. | cclib, cclib-data, PyQtGraph |
| **G03** · F2 | [§03](ESPECIFICACAO.md#03--menus-e-interação), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G01, INF02 | Planejado. | AvogadroLibs, RDKit, OpenBabel |
| **Q03** · F3 | [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia) | Q01, G01 | Planejado. | cclib, VTK ou AvogadroLibs; IQmol3 como referência |
| **Q04** · F3 | [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q01, Q02 | Planejado. | cclib, PyQtGraph |
| **Q05** · F3 | [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação) | Q01 | `relative_eh` para energia relativa ([core.py](../starter/lqcviw/core.py)). [test_relative](../starter/tests/test_core.py). | cclib, NumPy, PyQtGraph |
| **Q06** · F3 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§07](ESPECIFICACAO.md#07--catálogo-funcional-e-implementação-científica-i), [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia) | G01, Q01 | `boltzmann` para população ([core.py](../starter/lqcviw/core.py)). [test_boltzmann, test_bad_temperature](../starter/tests/test_core.py). | Outputs CREST, ASE, NumPy |
| **Q07** · F4 | [§08](ESPECIFICACAO.md#08--matemática-e-convenções-de-estrutura-eletrônica), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q01, G02 | Planejado. | PySCF, VTK; IQmol3 e Molden como referências |
| **Q08** · F4 | [§09](ESPECIFICACAO.md#09--matemática-vibracional-termodinâmica-e-espectroscopia) | Q01, Q03 | `gaussian_spectrum` para alargamento gaussiano ([core.py](../starter/lqcviw/core.py)). [test_spectrum](../starter/tests/test_core.py). | cclib, PyQtGraph; Gabedit como referência |
| **A01** · F4 | [§08](ESPECIFICACAO.md#08--matemática-e-convenções-de-estrutura-eletrônica), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q07 | Planejado. | cclib, PySCF, Multiwfn |
| **A02** · F5 | [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | Q07, A01 | Planejado. | Multiwfn, Critic2 |
| **A03** · F5 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G01, INF02 | Planejado. | ASE, MDAnalysis; OVITO e VMD como referências |
| **A04** · F5 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§14](ESPECIFICACAO.md#14--anexo-de-algoritmos-gráficos-e-científicos-complementares) | G02, INF02 | Planejado. | ASE, pymatgen; Jmol e VESTA como referências |
| **A05** · F5 | [§02](ESPECIFICACAO.md#02--referência-visual-e-contrato-de-interface), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação) | G02, Q05, Q08 | Planejado. | Backend gráfico a selecionar; PyMOL como referência |
| **A06** · F5 | [§06](ESPECIFICACAO.md#06--compatibilidade-de-leitura-e-interoperabilidade), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição) | Q01 | Planejado. | Conversores locais e SSH/SFTP opcionais (§06, §10) |
| **A07** · F6 | [§04](ESPECIFICACAO.md#04--arquitetura-e-contratos-de-dados), [§10](ESPECIFICACAO.md#10--módulos-avançados-dinâmica-cristais-e-exportação), [§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição) | INF02, Q01 | Planejado. | Contratos de projeto e plugins (§04, §10–11) |
| **INF03** · F6 | [§11](ESPECIFICACAO.md#11--desempenho-robustez-e-distribuição), [§12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação) | G01, G02, G03, Q01, Q02, Q03, Q04, Q05, Q06, Q07, Q08, A01, A02, A03, A04, A05, A06, A07 | Protocolo de validação e metadados do starter ([VALIDACAO.md](../docs/VALIDACAO.md), [pyproject.toml](../starter/pyproject.toml)). Teste do ID a criar. | pytest no starter; ferramentas de build, CI e SBOM em avaliação (§11–12) |

Q08 tem um subconjunto de espectros básicos previsto em F3 e aceite completo em F4. A arquitetura mantém o código Python em [`starter/lqcviw/`](../starter/lqcviw/).

## Acervos disponíveis

| Submódulo | Revisão fixada | Licença na raiz | Uso previsto por ID |
|---|---|---|---|
| [vendor/cclib](../vendor/cclib) | `v1.8.1` · `07260dd0394cb1a2381d4d897746d727a12ad6ce` | BSD-3-Clause (`LICENSE`) | Q01–Q05, Q07–Q08 e A01. Consultar `cclib/parser/`, `cclib/io/` e `cclib/method/` conforme o módulo |
| [vendor/PyQtGraph](../vendor/PyQtGraph) | `pyqtgraph-0.14.0` · `a20028b98294b9cc8770f2015a92eb342224b788` | MIT (`LICENSE.txt`) | Q02, Q04, Q05 e Q08. Consultar `pyqtgraph/graphicsItems/` |

O [lock](../vendor/source-lock.json) registra as origens, os commits e os hashes das licenças principais. Os submódulos materializam o acervo de consulta. A escolha de dependências do produto e a auditoria transitiva seguem a F0.

## Insumos e portões de fase

O roteiro e os critérios de passagem estão na [§12](ESPECIFICACAO.md#12--plano-de-execução-e-aceitação). Os 21 IDs, cobrindo todas as fases, constam no índice estruturado.

| Fase | Base localizada | Pendências do portão |
|---|---|---|
| F0 | INF01, manifesto, script e duas fontes com revisão fixa | Demais revisões, auditoria de licenças, SBOM, avisos, ADR e comparação VTK × AvogadroLibs |
| F1 | INF02/G01/G02, XYZ sintético, núcleo e GUI experimentais | Contrato de dados, testes de interação e medidas, fixtures reais e backend decidido |
| F2 | Q01/Q02/G03, leitor inicial cclib, formatos e contratos | Corpus versionado Gaussian/ORCA/xTB, convergência, matriz por versão e editor validado |
| F3 | Q03–Q06 e subconjunto de Q08, equações e utilitários iniciais | Hessianas, frequências, rotas IRC/SCAN/NEB, conformações e comparações com dados reais |
| F4 | Q07/Q08/A01, convenções de estrutura eletrônica, populações e espectros | Dados de base e spin, cubes de referência, populações e espectros validados |
| F5 | A02–A06, protocolos de topologia, dinâmica, cristalografia e exportação | Fixtures de trajetória e células, ferramentas autorizadas, validação das integrações e benchmarks |
| F6 | A07/INF03, metas de desempenho, protocolo de aceite e build inicial do starter | Projeto e API de plugins, CI, instaladores, cobertura e aceite do LQC nas plataformas-alvo |
