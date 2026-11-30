# Validação do LQCViw

A [distribuição de desenvolvimento](#checkpoint-de-desenvolvimento-de-25112026) tem resultados de instalação, interface e testes científicos. As seções iniciais preservam a verificação histórica do pacote original e do PR de preparação.

## Validação do pacote original

Executados no ambiente de preparação: `PYTHONPATH=. python -m pytest -q` em starter: **9 testes aprovados** (XYZ, medida, energia relativa, Boltzmann, espectro, arquivo truncado, elemento inválido, ângulo indefinido, temperatura inválida). Um aviso de depreciação de np.trapz na integração numérica do teste. `python -m lqcviw examples/water.xyz`: 3 átomos, 1 frame, sem propriedades inventadas. `compileall`: sem erro de sintaxe. `tools/acquire_sources.py --list`: execução bem-sucedida. `git ls-remote https://github.com/cclib/cclib.git HEAD`: falha de DNS; nenhum repositório externo clonado. PySide6 e cclib não instalados, GUI e adaptador cclib não executados. VTK disponível, mas sem teste de janela. O código é experimental, não validação científica de produção.

| Área | Estado | Próxima prova |
|---|---|---|
| Núcleo geométrico básico | testes sintéticos aprovados | casos reais, diedros, RMSD, PBC |
| GUI VTK/Qt | código inicial, sem execução | abrir janela, manipular, medir, comparar FPS |
| cclib | adaptador inicial, sem execução | corpus versionado e unidades verificadas |
| Orbitais / superfícies / modos | especificados, não implementados | cubes, Hessianas, spin, convenções |
| IRC / NEB / CREST / termodinâmica | especificados; utilitários matemáticos parciais | fixtures reais, sincronização, ΔG |
| Dinâmica / cristal / topologia | especificados, não implementados | PBC, análises, licenças |
| Instalação / integração / desempenho | não validado | builds, CI, benchmark e laboratório |

Nenhuma equivalência ao Chemcraft ou completude de 100% demonstrada. Manter testes e relatórios por ID de requisito conforme a especificação.

## Verificação da organização do repositório

Verificação feita em 25/11/2026 no ambiente de nuvem, Debian 13.7 x86_64, Python 3.12.14, pytest 9.2.0, Git 2.56.1 e GitHub CLI 2.46.0. O repositório privado respondeu à leitura autenticada. O ambiente-alvo Ubuntu 24.04 e o Windows ainda precisam de testes próprios.

### Integridade e rastreabilidade

- O ZIP passou na verificação CRC de todas as entradas. O commit de importação `2de2a9f9198a2a388becfaa9a1c1397b870cc8d9` registra os 18 arquivos nos caminhos originais, byte a byte. SHA-256 do ZIP `df41d90c0fc024d4fb51797d765c36ebebc64a24258f71553cc16b0f4ac7e61e`.
- Os anexos avulsos `MAPA_EXECUCAO.md` e `LQCViw_Especificacao_Tecnica.docx` são idênticos às cópias em `docs/`. A seção 16 da especificação Markdown repetia o corpo do mapa byte a byte, descontadas as quebras de linha nas bordas. A seção passa a apontar para o mapa. O DOCX e a imagem de referência preservam suas funções de leitura e navegação. A imagem incorporada no DOCX é idêntica ao PNG externo.
- Os mapas e o estado cobrem os mesmos 21 IDs nas fases F0–F6. As dependências por ID existem e não têm ciclos. Todos os cinco caminhos atuais distintos do JSON existem. Os 57 caminhos-alvo e 21 testes por ID correspondem entre os mapas. O lock parcial de fontes é o único caminho-alvo materializado. Os 134 links locais da documentação foram conferidos. O [índice de engenharia](INDICE_ENGENHARIA.md) aponta para o código e para os casos sintéticos já presentes.
- O manifesto contém 24 entradas, incluindo seis candidatos tier 1. A listagem local em tier 3 retornou 15 candidatos Git. Com a autorização complementar, cclib e PyQtGraph foram baixados e fixados em submódulos. As licenças principais BSD-3-Clause e MIT foram conferidas nas revisões exatas e registradas no [lock](../vendor/source-lock.json). As outras fontes, o corpus e a auditoria transitiva seguem pendentes.

### Verificações executadas

| Verificação | Resultado |
|---|---|
| Instalação editável de `starter[test]` em ambiente virtual e `pip check` | Instalação concluída e requisitos consistentes |
| `python -m pytest -q` com NumPy 2.5.5, antes da correção | 8 aprovados e 1 falha no teste de espectro. `np.trapz` estava indisponível |
| `python -m pytest -q` com NumPy 2.5.5, após a correção | 9 aprovados |
| `python -m pytest -q` com NumPy 1.26.4, após a correção | 9 aprovados |
| `python -m lqcviw examples/water.xyz` | XYZ sintético com 3 átomos, 1 quadro, estado `unknown` e propriedades vazias |
| `python -m compileall -q starter/lqcviw starter/tests tools` | Sem erros |
| `python tools/acquire_sources.py --list --tier 1` e `--list --tier 3` | Listagem concluída |

A correção aplica a mesma integração trapezoidal em NumPy 1.x e 2.x e mantém a asserção do teste. O código do núcleo, da GUI, da CLI e da aquisição foi preservado. VTK 9.3.1 estava disponível no runtime compartilhado. PySide6 e cclib não estavam instalados no ambiente de testes. O pacote ainda precisa de corpus científico real, validação do parser e da janela, benchmark de renderizadores, complementação do lock, SBOM, avisos de terceiros, licença final, builds nas plataformas-alvo e aceite do LQC. Os portões F0–F6 estão descritos no [índice de engenharia](INDICE_ENGENHARIA.md#insumos-e-portões-de-fase).

## Checkpoint de desenvolvimento de 25/11/2026

A instalação limpa do pacote 0.1.0.dev1 foi executada em Ubuntu 24.04.5 LTS x86_64, Python 3.12.3. O instalador conferiu o SHA-256 e instalou as wheels do lock a partir de um cache local. `pip check` confirmou a consistência das dependências. A suíte foi iniciada em `/tmp`, usando o pacote de `site-packages`, com Xvfb, OpenGL por software e um único thread OpenMP. Foram **46 testes aprovados**, incluindo os nove iniciais e casos nos 21 arquivos de módulo. Nenhum teste foi pulado nesse ensaio. Em Debian, o ambiente de desenvolvimento também passou nos 46 testes.

A interação Qt abriu a água do exemplo de forma assíncrona, clicou em dois átomos projetados na tela, mediu 0,9572 Å e exportou uma imagem com conteúdo. Durante a preparação do sistema mínimo foi identificada a dependência nativa `libxcb-shape0`, agora listada na instalação. O lock e o SBOM cobrem as 26 wheels de runtime selecionadas para CPython 3.12 x86_64. O arquivo de verificação de distribuição compara o código empacotado byte a byte com o checkout.

| Conferência independente | Resultado observado |
|---|---|
| Última energia SCF no Gaussian 16, água | −76,3406656990 Eh |
| Frequências do mesmo output | 1668,2293, 3866,1598 e 3976,5311 cm⁻¹ |
| Última energia MP2 no ORCA 4.2, água | −74,9993738140 Eh |
| Última energia total xTB, 21 átomos | −39,6290795722 Eh |
| CREST 3.0.2, `-cregen`, janela de 100 kcal/mol | 50 confôrmeros com energias relativas compatíveis com a precisão da tabela impressa, tolerância absoluta de 0,00051 kcal/mol |
| SCAN Gaussian 09 | 13 pontos, primeiro −382,30827 e último −382,30826 Eh |
| CUBE real de CO, isovalor +0,03 | 10.338 vértices e 20.672 células |
| Molden 5.7, orbital 5 da água e orbital beta 1 irrestrito | Normas CᵀSC próximas de 1. O teste verifica lóbulos de sinais opostos da água e intervalo do campo beta. |

Para reproduzir os testes de corpus externo, materialize cclib-data e CREST com `tools/acquire_sources.py`. Em diretório temporário, copie `struc.xyz` e `xtb.trj` de `vendor/CREST/examples/expl-3/`. Execute `crest struc.xyz -cregen xtb.trj -ewin 100` com o binário oficial 3.0.2. Na raiz da cópia Git e com o ambiente da aplicação ativo, execute `python tools/validate_corpus.py vendor/cclib-data /caminho/da/execucao-cregen`. O programa compara cada energia com o número impresso pelo motor. Os arquivos de terceiros usados nessa execução permanecem nas origens. As rotinas de NCI, MSD, RDF e cristalografia têm testes com resultados analíticos, cuja abrangência está especificada na matriz.

Para reproduzir a suíte no Ubuntu, adicione `xvfb xauth` aos pacotes de sistema do README, inicialize os submódulos e instale `pytest==8.3.5` no ambiente da distribuição. Execute `OMP_NUM_THREADS=1 xvfb-run -a .venv-lqcviw/bin/python -m pytest --import-mode=importlib -q starter/tests`. Use `.venv-lqcviw/bin/python packaging/check-wheel.py` para conferir o artefato. [Desempenho e método](decisions/0001-renderizador.md) · [Cobertura e limites por ID](COVERAGE.md)

### Densidade, espectros e simetria

A densidade total da água MP2 foi avaliada diretamente dos coeficientes e ocupações Molden. O traço tr(PS) reproduziu os 10 elétrons. A quadratura trapezoidal em caixa finita com margem de 6 bohr deu 9,9133 elétrons em grade 80³ e 10,0112 em 96³. A diferença expõe a dependência de resolução. Nos outputs Gaussian 09 do DVB, a suíte verificou todas as atividades Raman e forças de oscilador TD impressas e a área dos perfis. A janela também desenhou o perfil Raman e a malha de CO durante o teste de interação.

O CIF do carbeto de silício cúbico da COD 1010995 forneceu 4 C e 4 Si após expansão, grupo espacial 216 e d(111) = 2,51031897 Å. Para a aresta experimental de 4,348 Å, o primeiro pico C–Si caiu no intervalo 1,8–1,9 Å da RDF. A comparação usa a distância da estrutura blenda, a√3/4. Acrescente `--ase vendor/ASE` ao comando do corpus para repetir. O arquivo vem dos dados de H. Braekken, *Zur Kristallstruktur des kubischen Karborunds* (1930), reproduzidos no acervo de teste do ASE. [Registro COD 1010995](https://www.crystallography.net/cod/1010995.html)

### Responsividade e tamanho de entrada

Cada execução abriu a janela real e acompanhou um temporizador Qt de período nominal 30 ms. As trajetórias de teste, geradas para o benchmark, contêm 1.000 átomos por quadro. A origem do XYZ foi um arquivo anônimo em memória no Linux. O leitor gravou as coordenadas em armazenamento temporário mapeado, em blocos por quadro. O tempo medido inclui leitura, análise, busca de vizinhos para o quadro exibido e apresentação. O disco e a GPU do laboratório podem alterar os resultados.

| Operação | Volume | Tempo | Intervalo Qt p95 / máximo |
|---|---:|---:|---:|
| Abrir 2.570 quadros | 100.011.550 bytes | 3,01 s | 37,03 / 93,80 ms |
| Abrir 25.698 quadros | 1.000.037.670 bytes | 28,67 s | 37,67 / 81,13 ms |
| Cancelar leitura após o primeiro progresso | 1.000.037.670 bytes | 6,36 ms entre pedido e confirmação | 34,66 / 35,27 ms |

Reprodução em Linux com display e ambiente da aplicação ativos: `python benchmarks/large_xyz.py 100`, `python benchmarks/large_xyz.py 1000` e `python benchmarks/large_xyz.py 1000 --cancel`. Cada arquivo grande precisa de capacidade para a entrada temporária e para o cache de coordenadas. As medidas de rotação e o protocolo de comparação de backend estão no [ADR](decisions/0001-renderizador.md).

Em dez novos processos Qt, `python benchmarks/startup.py` mediu p50/p95 de 3,65/3,83 s até a janela processar os primeiros eventos, 31,31/53,05 ms para abrir 100 átomos e 266,84/267,46 MiB de RSS em repouso. A inicialização excedeu a meta aspiracional de 3 s neste ensaio. A medição manteve o cache do sistema operacional entre amostras.

## Checkpoint 0.1.0.dev2

O diagnóstico gráfico (INF03), a seleção e a trajetória (G01/G02), as Hessianas FCHK e a termoquímica harmônica (Q03/Q05) têm evidências no [relatório da distribuição](MELHORIAS-0.1.0.dev2.md). O [estado](ESTADO_PROJETO.json) registra o canal de acesso e o que depende de validação adicional.

## Checkpoint 0.1.0.dev3

65 testes passaram no checkout e na wheel instalada no Ubuntu 24.04.5 com display virtual. Para repetir a suíte da wheel, use um diretório fora do checkout e execute o Python do ambiente instalado com `-m pytest --import-mode=importlib -q /caminho/LQCViw/starter/tests`, sob Xvfb e com os submódulos inicializados. Os ensaios adicionais de Gaussian Opt+Freq, dois pontos estacionários, ORCA HESS, IRC com 103 estruturas, xTB e CREST foram executados na janela Qt/VTK. A aceitação física da dev3 continua aberta. [Dados e resultados](MELHORIAS-0.1.0.dev3.md)

## Checkpoint 0.1.0.dev4

21 testes focados e 70 na suíte da wheel instalada passaram no Ubuntu 24.04.5 sob Xvfb. O ensaio adicional comparou 102 registros IRC dos dois ramos do Gaussian e verificou pela janela a seleção de estruturas, o painel ORCA 6 NEB-TS, o CUBE de spin e as superfícies do potencial da água. [Evidências e critérios numéricos](MELHORIAS-0.1.0.dev4.md)

## Checkpoint 0.1.0.dev5

A dev5 aprovou 27 testes focados e 71 na suíte da wheel em Ubuntu 24.04.5. Os ensaios incluíram início pela árvore, pausa, retomada, câmera, seleção e sincronização em IR/Raman. O benchmark usa a janela Qt/VTK, mede os eventos EndEvent e compara sistemas reais de 3 e 20 átomos no mesmo ambiente de nuvem. [Detalhes do benchmark](MELHORIAS-0.1.0.dev5.md)

## Checkpoint 0.1.0.dev6

Passaram 29 testes focados e 76 na suíte completa do Ubuntu 24.04.5. Foram conferidos sequência de geometrias, pontos sem geometrias, cursor durante reprodução, medidas, união de IRC e distinção entre estados convergidos e intermediários do corretor. Seis arquivos de laboratório foram usados em ambiente local. A imagem de distribuição usa um SCAN público do cclib. [Detalhes](MELHORIAS-0.1.0.dev6.md)

## Checkpoint posterior à dev6

O código importa as intensidades IR nativas de um ORCA HESS quando confirma frequência e vetor com correspondência única, com tolerância de 0,2 cm⁻¹ e sobreposição absoluta mínima de 0,995. As intensidades ficam indisponíveis quando a correspondência falha ou as massas são alteradas. A água do exemplo público forneceu três intensidades em km/mol. O clique na segunda transição abriu o modo correto na janela. [Hessiana pública do vibAnalysis](https://github.com/teixeirafilipe/vibAnalysis/blob/97b9a54149264e9e86ea65a15599843ea9450610/examples_orca/h2o-opthess.hess)

## Checkpoint 0.1.0.dev7

22 testes focados em G01/G02/A01/A04 e 82 testes na suíte do código-fonte em Ubuntu 24.04.5, Python 3.12 e Xvfb. Ensaios públicos verificaram a onda IR HESS, dois outputs ORCA 5 e o CIF da COD. O LQC confirmou a instalação e o uso físico da dev6. O aceite físico da dev7 está aberto. [Resultados por operação](MELHORIAS-0.1.0.dev7.md)

## Checkpoint 0.1.0.dev8

92 testes da árvore de fontes no Ubuntu 24.04.5, XCB e VTK. Comparação geométrica em 78 estruturas e evidências Qt/CSV por classe. [Evidências e limites](MATRIZ_ABP.md) · [Resultados quantitativos](MELHORIAS-0.1.0.dev8.md)

## Dev9

Os fluxos operacionais e os limites de aceitação da dev9 constam no relatório. A avaliação no notebook desta versão permanece aberta. [Relatório](MELHORIAS-0.1.0.dev9.md)

A revisão de distribuição dev9 passou nos **101 testes** da suíte completa de fonte no Ubuntu 24.04.5 com Qt/XCB, VTK e OpenGL por software.

O ZIP dev9 passou nos 101 testes em instalação limpa no Ubuntu 24.04.5, inclusive fluxos Qt/VTK. O job de wheel instalada do PR #8 também passou. O ensaio do modo 1 de dvb_raman.out (20 átomos, Mesa por software) registrou 57,99 quadros/s.

**Pós-dev9, Q07/Q08.** 107 testes de fonte aprovados em Ubuntu 24.04.5. Para RMN, foram confrontadas 60 blindagens com as tabelas impressas ORCA 4.1, 4.2 e 5.0. O teste gráfico seleciona um núcleo, consulta a referência por elemento e confere o CSV e os componentes do tensor. Acoplamentos, espectro multiplete e associação a múltiplas geometrias continuam pendentes.

**G03 após dev9.** No editor integrado ao centro da janela, o teste desenha dois carbonos com o mouse, cria e altera a ligação, arrasta o fragmento rígido, insere água, remove e recupera um átomo e reabre o MOL (coordenadas a 0,00006 Å). A rotação da câmera define outros planos para o arrasto. O editor molecular continua restrito a estruturas não periódicas; a inserção não otimiza a geometria.

**A02.** Critic2 oficial 1.7.0 Linux x86_64, arquivo tar.gz SHA-256 `2ef1ea6674973c81aa913912fb78caff640964b6e156ceea37df6b3d36b3fcdf`. Em Ubuntu, o CUBE de água foi calculado pelo PySCF a partir da fixture pública molden5.7_water_mp2.molden, com 72³ nós e margem de 6 bohr. O relatório JSON original está em `starter/tests/fixtures/critic2/agua-cpreport.json`. Houve três CP nucleares, dois de assinatura −1 e dois de +3, incluindo densidade interpolada negativa. A validação cobre o transporte dos resultados, coordenadas, seleção e exportação. A convergência física de todos os CPs requer refinamento da grade. O binário é opcional e externo ao kit. A variável LQCVIW_TEST_CRITIC2 habilita o ensaio de ponta a ponta em uma instalação com o binário.

**Distribuição dev10.** Suíte completa de fonte em Ubuntu 24.04.5, Qt/XCB, VTK e Mesa por software, com Critic2 1.7 disponível: **112 testes aprovados**. Os 101 testes da dev9 integram essa suíte. O pacote contém 85 arquivos Python conferidos byte a byte. O ensaio opcional de Critic2 requer o executável local.

**Distribuição e continuidade.** Os 112 testes passaram também em instalação limpa do ZIP dev10, com Critic2 externo. O diagnóstico gráfico Qt/XCB e o benchmark de vibração usaram Mesa por software; foram medidos 58,87 quadros/s no caso de 20 átomos. A página, as duas capturas e os dez kits dev1–dev10 servidos pelo GeoCore foram verificados.

**A03 após dev10.** A fixture `starter/tests/fixtures/lammps/argon.lammpstrj` foi produzida de fato com `lmp -in argon.in` (LAMMPS 4 Feb 2025, Debian), em caixa triclínica com origem não nula. São dois átomos, dez quadros e uma travessia de fronteira. O teste verifica o deslocamento contínuo, mudança da ordem das linhas e IDs externos, equivalência entre real e metal, e a restauração da origem da caixa. O caso balístico dá VACF de 250 Å²/ps² nos dois átomos; ao selecionar o segundo átomo, dá 100 Å²/ps². Há também comparação de todos os atrasos da FFT com soma direta não constante. A inspeção de um atraso permite escolher uma das origens e ir ao quadro correspondente.

Dev11. Suíte com Ubuntu 24.04, Qt/XCB, VTK e Critic2 externo na nuvem. A comparação gráfica usa o mesmo Gaussian público e os mesmos passos nas duas versões. O aceite da dev11 em hardware físico está aberto. [Resultados](MELHORIAS-0.1.0.dev11.md)

**Distribuição dev11.** O [GitHub Actions](https://github.com/Thiago0012/LQCViw/actions/runs/46338085104) instalou a wheel em Ubuntu 24.04, verificou os 89 fontes Python e passou 116 testes. O teste do Critic2 externo foi ignorado. Na suíte local com o executável, os 117 passaram. O ZIP de 592186 bytes, nas duas origens de distribuição, tem SHA-256 271140f8b7d1faf5bab6686390bd71e530ac1938f7d433d0ebf2972264b8d576.

**Checkpoint posterior.** Os 25 testes direcionados de A01/A04 e ABP passaram na nuvem. O ASE emitiu um aviso sobre a convenção trigonal no CIF de quartzo. Foram conferidos a multiplicidade, a primeira esfera e os deslocamentos inteiros de cada imagem. A suíte completa deste checkpoint fica para a próxima distribuição.
