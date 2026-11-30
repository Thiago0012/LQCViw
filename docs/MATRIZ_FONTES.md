# Fontes, referências e uso no LQCViw

O [manifesto](MANIFESTO_FONTES.json) registra a origem e o modo de consulta de cada fonte. O [lock](../vendor/source-lock.json) vincula as fontes materializadas ao commit e aos arquivos de licença verificados. O [SBOM](../packaging/sbom.cdx.json) relaciona as distribuições efetivamente instaladas. A seção de testes do [índice](INDICE_ENGENHARIA.md) liga os IDs aos caminhos do repositório.

## Implementações em uso e fontes materializadas

| Fonte | Funcionalidade e implementação | Código e licença | Módulos | Estado | Evidência e interface | Pendente |
|---|---|---|---|---|---|---|
| cclib | Adaptadores de outputs, unidades, frequências, cargas e SCAN | [cclib 1.8.1](https://github.com/cclib/cclib/tree/07260dd0394cb1a2381d4d897746d727a12ad6ce), BSD-3-Clause | Q01–Q04, Q07–Q08, A01 | Integrado. Leitores locais conferem pontos IRC e ligação a geometrias | Q01–Q04 e G02 exercitam a abertura automática e a árvore | Outros motores e Link1 ambíguos |
| VTK | Cena OpenGL, mapper molecular, picking, coordenadas atualizadas em lugar e isosuperfícies | [VTK](https://github.com/Kitware/VTK/tree/13acb1a5dd0ad7f7635f2511f44e599733643d06), BSD-3-Clause | G01–G02, Q07, A05 | Integrado | G02 testa seleção, navegação e renderização. Q07 confere malhas a partir de grids | Sustentar fluidez com sistemas maiores e GPU física |
| PyQtGraph | Perfis e linhas discretas selecionáveis com mapeamento de quadros, exportadores SVG/PNG | [PyQtGraph 0.14.0](https://github.com/pyqtgraph/pyqtgraph/tree/a20028b98294b9cc8770f2015a92eb342224b788), MIT. Revisão exata no lock | Q02–Q08 | Integrado | Q04/G02 cobrem clique e reprodução sincronizada. Q08 cobre espectros | Gráficos 2D de superfícies de energia e ajuste de picos |
| PySCF | `molden`, integrais e `cubegen` para MO, densidades e potencial | [PySCF](https://github.com/pyscf/pyscf/tree/acfb757507f6697074cba1999da5376965d3f2d2), Apache-2.0 | Q07 | Integrado sob demanda | Q07 valida normalização, densidade de spin e MEP. GUI reabre CUBE e renderiza as superfícies | Bases e emissores adicionais, ECP e densidades periódicas |
| ASE | Leitores CIF, extended XYZ e `.traj`, referências EMT/NEBTools | [ASE](https://gitlab.com/ase/ase/-/tree/6c965f46a9449cbea275a6cc11fefb82da7df4bf), LGPL-2.1-or-later | Q04, A03, A04 | Integrado | Q04 valida energias NEB registradas, A03/A04 validam células e RDF. GUI abre banda NEB | Redes triclínicas, desordem e corpus periódico maior |
| RDKit | `rdDetermineBonds` para ordens e cargas formais em casos cobertos | [RDKit](https://github.com/rdkit/rdkit/tree/2351e36e8c3afd1eead05601a3bef88a7ad637), BSD-3-Clause | G01, G03 | Integrado na CLI | Testes de conectividade e valência. GUI usa ligações geométricas e tabelas explícitas | Edição por fragmentos na GUI, radicais e coordenação além da cobertura atual |
| AvogadroLibs | Representação molecular, consulta de ferramentas de edição e comparação de renderizadores | [AvogadroLibs](https://github.com/OpenChemistry/avogadrolibs/tree/73fbe8ef440e47cb873a339827f2b2fcf11e6de6), BSD-3-Clause | INF01, G02–G03 | Referência auxiliar materializada | Ensaio de renderer registrado no ADR. Editor LQCViw tem implementação própria | Estudar bibliotecas de fragmentos e APIs de edição |
| cclib-data | Outputs públicos para comparação de valores lidos | [Corpus revisado](https://github.com/cclib/cclib-data/tree/0103b6867ce7d6a3f719fe2e757ee3eb95cd5268). Direitos a confirmar por arquivo | Q01–Q08 | Corpus consultado e executado | Validação Gaussian, ORCA e xTB. Abertura Qt/VTK | Ampliar formatos e variantes |
| CREST | `CREGEN`, ensembles e pesos de conformações | [CREST](https://github.com/crest-lab/crest/tree/af7eb9927e2b36e24b14055f9eba3bea5be0014e), LGPL-3.0-or-later | Q06 | Formato integrado por leitor local | 50 confôrmeros validados com CREGEN e perfil aberto na GUI | Clustering por permutação e docking |
| Critic2 | Pontos críticos, campos escalares e trajetórias de ligação | [Critic2 1.7](https://github.com/aoterodelaroza/critic2/tree/1f8a6056a2cb22232aae1a1e4555ccdb64213596), GPL-3.0-or-later para `autocp` | A02 | Fonte auditada | A02 executa Critic2 1.7 local sobre CUBE molecular; CPREPORT, localização VTK e CSV validados. Bacias e caminhos pendentes | Processo externo, análise de licença e campos QTAIM de referência |

## Referências funcionais e candidatas

| Fonte | Funcionalidade | Código ou documentação consultável | Destino | Estado e evidência | Pendência e GUI |
|---|---|---|---|---|---|
| Chemcraft | Árvore científica, gráfico por etapa, parâmetros internos, vibrações e ergonomia | [Job tools](https://www.chemcraftprog.com/help/jobtoolsmenu.html) e [manual](https://www.chemcraftprog.com/help/ccbasicinfo.html) | G02, Q02–Q08 | **Principal referência funcional**, código próprio no LQCViw. Q04/G02 exercitam a seleção de geometrias e o cursor de reprodução | Comparar conclusão de tarefas no laboratório |
| IQmol3 | Seleção de bandas, vetores de modo e superfície | [Manual](https://www.iqmol.org/downloads/IQmolUserGuide.pdf) e fonte no manifesto | Q03, Q07–Q08 | Referência de fluxo. GUI implementa vetores e seleção espectral próprios | Avaliar licenças dos módulos para estudo adicional |
| Gabedit | Superfícies, orbitais e importação | Fonte catalogada no manifesto | Q07–Q08 | Candidato a estudo | Revisar origem, formato e licença por componente |
| Jmol | Simetria e animação | Origem catalogada no manifesto | A04, G02 | Candidato a estudo | Auditar leitura cristalina e convenções |
| PyMOL | Representações, seleção e exportação de figuras | Fonte aberta catalogada no manifesto | G02, A05 | Referência candidata | Avaliar componentes úteis e termos de redistribuição |
| MDAnalysis | Seleções de trajetória, RDF, MSD e transformações | Fonte catalogada no manifesto | A03 | Candidato a integração. A03 tem regressões locais | Validar unwrap, VACF e formatos com corpora |
| pymatgen | Cristalografia, materiais e operações periódicas | Fonte catalogada no manifesto | A04 | Candidato. A04 tem leitores e testes locais | Revisar desordem, expansão e simetria |
| Open Babel | Conversão e formatos químicos | Fonte catalogada no manifesto | Q01, G03, A06 | Candidato a conversor externo | Contratos por versão, testes e compatibilidade de licença |
| Multiwfn | ELF, LOL, QTAIM, NCI e IGMH | Distribuição e documentação catalogadas no manifesto | A01–A02 | Referência. NCI local tem validação analítica | Adaptador externo e tolerâncias numéricas |
| OVITO | Análise e exibição de grandes trajetórias | API catalogada no manifesto | A03–A04, INF03 | Candidato a consulta | Conferir fronteiras API/licença e benchmarks |
| GaussView | Preparação de inputs, modos, trajetórias e orbitais | Referência comercial catalogada no manifesto | G03, Q03–Q07 | Referência funcional complementar | Validação operacional comparativa |
| Molden | Convenções de arquivos e visualização de orbitais | Especificação de formato catalogada no manifesto | Q07 | Referência de formato. Importação testada via PySCF | Mais emissores, componentes esféricos e bases |
| VMD | Trajetórias, volumes e seleção | Referência catalogada no manifesto | G02, A03, A05 | Referência funcional complementar | Comparação de trajetórias e renderização |
| VESTA | Cristais, poliedros e visualização volumétrica | Referência catalogada no manifesto | A04, Q07 | Referência funcional complementar | Comparar planos e supercélulas |
| ReLibQC | Descoberta de bibliotecas | Índice catalogado no manifesto | INF01 | Descoberta de fontes | Auditar cada origem antes de integrar |

## Ciclos operacionais

| Ciclo | IDs prioritários | Evidência e continuidade |
|---|---|---|
| C1 · Visualização, interpretação, otimização e frequências | G01/G02, Q01/Q02/Q03 | Cena, SCAN, convergência, Opt+Freq e vetores. Ampliar Link1 e espectros nativos de HESS. |
| C2 · Caminhos, mecanismos e termodinâmica | Q01/Q02/Q04/Q05 | Painel interativo, ORCA IRC, união Gaussian, NEB, SCAN, geometrias e medidas. Ampliar auxiliares, protocolos de comparação e RRHO. |
| C3 · Estrutura eletrônica | Q07, A01 | Molden/CUBE, orbital, densidade, spin e MEP. Ampliar campos, bases, ECP e emissores. |
| C4 · Construção e arquivos de entrada | G03, A06 | Edição cartesiana, desfazer e exportação. Ampliar fragmentos, geração de arquivos e GUI de valência. |
| C5 · Topologia, interações e populações | A01/A02 | Cargas e amostragem NCI com testes analíticos. Integrar ferramentas externas e confirmar topologia. |
| C6 · Espectroscopia | Q03/Q08 | Modos, IR/Raman e UV-Vis. Ampliar RMN/ECD e intensidades experimentais. |
| C7 · Dinâmica e sistemas periódicos | A03/A04 | RDF, MSD, CIF e POSCAR em casos cobrertos. Ampliar períodos, desordem e visualização. |
| C8 · Ergonomia, desempenho e distribuição | G02, INF03, A05/A07 | Releases Ubuntu, medições na nuvem e relatos físicos. Ampliar projetos, aceitação no laboratório e Windows. |

Os portões F0–F6 e os testes por módulo continuam no [mapa de execução](MAPA_EXECUCAO.md).

## Fontes consultadas e integradas na dev7

| Fonte | Uso e evidência |
|---|---|
| Chemcraft | Referência operacional para distinguir pares impressos e detecção por distância, ajuste de pares e consulta contextual. As licenças das builds 132 e 816bt foram consultadas. Implementação independente. [Manual](https://www.chemcraftprog.com/help/ccbasicinfo.html) |
| Cordero et al., periodictable e SciPy | Raios covalentes de Cordero via biblioteca e consulta espacial cKDTree. O adaptador aceita intervalos específicos por par e registra a escolha. [Publicação dos raios](https://doi.org/10.1039/B801115J) |
| ORCA e cclib | Leitor independente da tabela impressa de Mayer por coordenadas verificadas. Corpus público do cclib como referência numérica. |
| RDKit | Integração com DetermineBondOrders na janela, escopo de camada fechada e origem da atribuição explícitos. |
| ASE, VTK, PyQtGraph | Células dos leitores ASE, geometria de Miller própria desenhada como polígono VTK e gráfico g_AB(r) a partir do núcleo científico. |


## Fontes do ABP

| Fonte | Licença/uso e domínio |
|---|---|
| Cordero e Pyykkö–Atsumi | Raios em Å por periodictable. A tolerância extrapolada usa as incertezas e uma escala aprendida nos dados RDKit. [Cordero](https://doi.org/10.1039/B801115J) · [Pyykkö–Atsumi](https://doi.org/10.1002/chem.200800987) |
| RDKit, SciPy | RDKit BSD, tabelas SDF, ciclos e atribuição de valência; SciPy BSD, cKDTree e função logística. Dois conjuntos de calibração e dois de avaliação em revisão RDKit 2351e36e8c3afd1edeead05601a3bef88a7ad637. |
| wwPDB CCD | Referências CC0 com coordenadas ideais e grafos curados. Avaliação independente dos parâmetros distribuídos. [Corpus](../benchmarks/data/ccd/ORIGEM.md) |
| Proxima, Chemcraft | Literatura e manual como referência operacional e científica. Implementação independente. [Proxima](https://doi.org/10.1021/acs.jcim.0c00076) · [Pares](https://www.chemcraftprog.com/help/ccbasicinfo.html) · [Edição](https://www.chemcraftprog.com/help/editmenu.html) · [Ferramentas](https://www.chemcraftprog.com/help/toolsmenu.html) · [Descrição](https://www.chemcraftprog.com/description.html) |
| PySCF, cclib, ASE, VTK | PySCF Apache-2.0, conversão Molden e integral AO. cclib BSD, arquivos de referência. ASE LGPL, dados S22/G2 e raios vdW. VTK BSD, cena, opacidade e traços. Hoppe usa distância média iterada, pesos exp(1−(d/dm)⁶) e ECoN. [Hoppe](https://doi.org/10.1524/zkri.1979.150.14.23) |
| PLIP | Referência para critérios geométricos de centros de anel (5,5 Å, 30°, desvio lateral 2 Å) e cátion–π (6 Å). Foram usados parâmetros publicados em implementação própria. Atri­buição de ânion–π requer potencial eletrônico para confirmação. [PLIP](https://doi.org/10.1093/nar/gkaf361) |


Dev11. mendeleev 1.1.0 fornece a coluna en_allen (eV). A tabela derivada em model/allen.py preserva lacunas. A revisão RDKit 2351e36 fornece estruturas MMFF94 com coordenadas e topologia para calibração adicional.
