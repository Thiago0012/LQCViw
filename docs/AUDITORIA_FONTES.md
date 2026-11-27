# Fontes consultadas e usos verificados

Cada uma das dez origens foi materializada no ambiente de nuvem. O script de aquisição comparou URL e commit com o lock, verificou o estado limpo e recalculou os hashes dos arquivos de licença de raiz. A coluna de uso identifica a relação efetiva com o produto. O [lock](../vendor/source-lock.json) guarda os SHAs completos, as URLs e os resultados de revisão. O [SBOM](../packaging/sbom.cdx.json) identifica as distribuições de runtime separadamente.

| Origem e revisão | Superfície consultada | Uso e evidência | Questão aberta |
|---|---|---|---|
| cclib 1.8.1 · 07260dd039 | parser, I/O, dados e fixtures Molden/CUBE | Q01–Q04, Q07, Q08, A01. Adaptador e regressões Gaussian/ORCA | Ampliar corpus e convenções por motor |
| PyQtGraph 0.14.0 · a20028b982 | `pyqtgraph/`, API PlotWidget | Q02/Q04/Q08. Curva Raman conferida dentro da janela | Mais dispositivos gráficos |
| VTK 9.4.2 · 13acb1a5dd | módulos de química, OpenGL e filtros de superfície | G01/G02/Q07/A05. Picking, exportação e malha verificados | Medição em GPU física e licenças internas |
| AvogadroLibs 2.1.0 · 73fbe8ef44 | biblioteca gráfica, distribuição oficial da aplicação | INF01/G02. Referência externa no [ADR](decisions/0001-renderizador.md) | A medição de PNG inclui a RPC |
| PySCF 2.8.0 · acfb757507 | `pyscf/tools/molden.py` e `cubegen.py` | Q07. Avaliação de orbitais e densidade a partir de ocupações | Bases e emissores adicionais, componentes do binário |
| cclib-data · 0103b6867c | Gaussian/Gaussian16, ORCA/ORCA4.2, XTB/basicXTB6.7.1 | Q01/Q03. Comparação com os números impressos no output | Direitos do corpus por arquivo, sem licença geral confirmada |
| CREST 3.0.2 · af7eb9927e | `examples/expl-3`, entradas e execução CREGEN | Q06. Ensaio com 50 confôrmeros e tabela independente | Protocolos de busca e docking adicionais |
| RDKit 2025.03.5 · 2351e36e8c | GraphMol e rdDetermineBonds | G01/G03. Ordens e cargas formais, CO₂ e NH₄⁺ | Radicais, coordenação metálica e corpus de referência |
| ASE 3.26.0 · 6c965f46a9 | leitores CIF/extxyz e `testdata/minerals` | A03/A04. Células por quadro, simetria, d(111) e RDF C–Si | Desordem, ocupações parciais e RDF triclínica |
| Critic2 1.7 · 1f8a6056a2 | busca de pontos críticos em autocp e integração em qtree | A02. Código e licença inspecionados, hashes no lock | Integrar por processo externo e comparar pontos críticos em campos reais |

O catálogo contém 25 fontes. As candidatas restantes conservam seu modo de uso, prioridade e restrições no manifesto. A escolha de licença do produto e a revisão dos componentes internos das wheels são decisões pendentes de distribuição. [Manifesto](MANIFESTO_FONTES.json) · [Avisos de terceiros](../THIRD_PARTY_NOTICES)

## Checkpoint 0.1.0.dev5

cclib continua integrado para decodificar frequências e vetores. A validação acrescenta uma conferência das tabelas de origem e conserva as convenções documentadas do parser ORCA. VTK integra a atualização in situ das posições. PyQtGraph integra a conexão entre o marcador do espectro e o modo. Chemcraft e IQmol forneceram referências documentadas de navegação, vetores e seleção espectral. [Manual Chemcraft](https://www.chemcraftprog.com/help/ccbasicinfo.html) · [Manual IQmol](https://www.iqmol.org/downloads/IQmolUserGuide.pdf) · [Relatório](MELHORIAS-0.1.0.dev5.md)

## Checkpoint 0.1.0.dev6

A [matriz de fontes e uso](MATRIZ_FONTES.md) detalha a integração científica por ciclo. A validação de formato seguiu o [manual IRC do ORCA](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/irc.html). A apresentação por trajetória, energia, etapa e parâmetro geométrico tomou como referência as [ferramentas documentadas do Chemcraft](https://www.chemcraftprog.com/help/jobtoolsmenu.html).
