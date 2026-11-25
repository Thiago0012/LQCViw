# Estado real da entrega — 25/11/2026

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

A instalação limpa do pacote 0.1.0.dev1 foi executada em Ubuntu 24.04.5 LTS x86_64, Python 3.12.3. O instalador conferiu o SHA-256 e instalou as wheels do lock a partir de um cache local. `pip check` confirmou a consistência das dependências. A suíte foi iniciada em `/tmp`, usando o pacote de `site-packages`, com Xvfb, OpenGL por software e um único thread OpenMP. Foram **38 testes aprovados**, incluindo os nove iniciais e casos nos 21 arquivos de módulo. Nenhum teste foi pulado nesse ensaio. Em Debian, o ambiente de desenvolvimento também passou nos 38 testes.

A interação Qt abriu a água do exemplo de forma assíncrona, clicou em dois átomos projetados na tela, mediu 0,9572 Å e exportou uma imagem com conteúdo. Durante a preparação do sistema mínimo foi identificada a dependência nativa `libxcb-shape0`, agora listada na instalação. O lock e o SBOM cobrem as 25 wheels de runtime selecionadas para CPython 3.12 x86_64. O arquivo de verificação de distribuição compara o código empacotado byte a byte com o checkout.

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

Para reproduzir os testes de corpus externo, materialize cclib-data e CREST com `tools/acquire_sources.py`. Em diretório temporário, copie `struc.xyz` e `xtb.trj` de `vendor/CREST/examples/expl-3/`. Execute `crest struc.xyz -cregen xtb.trj -ewin 100` com o binário oficial 3.0.2. Na raiz da cópia Git e com o ambiente da aplicação ativo, execute `python tools/validate_corpus.py vendor/cclib-data /caminho/da/execucao-cregen`. O programa compara cada energia com o número impresso pelo motor. Os arquivos de terceiros usados nessa execução permanecem nas origens. As rotinas de NCI, MSD e cristalografia têm testes com resultados analíticos, cuja abrangência está especificada na matriz.

Para reproduzir a suíte no Ubuntu, adicione `xvfb xauth` aos pacotes de sistema do README, inicialize os submódulos e instale `pytest==8.3.5` no ambiente da distribuição. Execute `OMP_NUM_THREADS=1 xvfb-run -a .venv-lqcviw/bin/python -m pytest --import-mode=importlib -q starter/tests`. Use `.venv-lqcviw/bin/python packaging/check-wheel.py` para conferir o artefato. [Desempenho e método](decisions/0001-renderizador.md) · [Cobertura e limites por ID](COVERAGE.md)
