# LQCViw — mapa mestre de execução e manutenção

## Regra de navegação
Este é o mapa da arquitetura final prevista, não uma listagem de funcionalidades prontas. Caminhos relativos à raiz do pacote. `starter/lqcviw/` é a raiz de código Python de produção planejada; preserve o caminho e migre gradualmente o `core.py` e `gui.py`, com testes antes de remover fachadas. Não crie uma segunda árvore concorrente. Caminhos-alvo ainda inexistentes devem ser criados apenas na fase correspondente. O JSON `MAPA_MODULOS.json` é o índice de busca por ID, fase, arquivo, dependência e teste. `ESTADO_PROJETO.json` é a memória de execução; atualizar a cada checkpoint.

## Fluxo obrigatório
F0 fontes/licenças/ADRs → F1 núcleo e render → F2 importação e editor → F3 mecanismos e vibrações → F4 orbitais, populações e espectros → F5 módulos especializados → F6 distribuição e validação. Dentro de cada fase, ordenar pelas dependências do índice. Um módulo só é aceito quando testes unitários, integração e evidências da especificação passam. A aquisição de fonte não significa incorporação. Antes de mexer no renderer, comparar VTK/Avogadro e registrar decisão. Espectros básicos podem entrar em F3 como subconjunto de Q08, cuja aceitação total é F4.

## Índice de localização
| ID / fase | Responsabilidade | Caminho-alvo | Seções da especificação | Teste |
|---|---|---|---|---|
| INF01 / F0 | Governança, licenças, lock e ADR | `docs/decisions/`; `vendor/source-lock.json`; `THIRD_PARTY_NOTICES` | 05, 12, 13, 15 | `starter/tests/test_inf01.py` |
| INF02 / F1 | Contratos de dados e eventos | `starter/lqcviw/model/records.py` | 04 | `starter/tests/test_inf02.py` |
| G01 / F1 | Abertura XYZ, seleção e medidas | `starter/lqcviw/io/xyz.py`; `starter/lqcviw/render/scene.py`; `starter/lqcviw/analysis/geometry.py` | 02, 04, 07, 14 | `starter/tests/test_g01.py` |
| G02 / F1 | Estilos, rótulos e câmera | `starter/lqcviw/render/styles.py`; `starter/lqcviw/render/camera.py`; `starter/lqcviw/ui/viewer.py` | 02, 03, 07, 14 | `starter/tests/test_g02.py` |
| Q01 / F2 | Importação cclib e auxiliares | `starter/lqcviw/io/registry.py`; `starter/lqcviw/io/cclib_adapter.py`; `starter/lqcviw/io/auxiliary.py` | 04, 06, 07 | `starter/tests/test_q01.py` |
| Q02 / F2 | Otimização e convergência | `starter/lqcviw/analysis/optimization.py`; `starter/lqcviw/ui/docks/convergence.py` | 06, 07 | `starter/tests/test_q02.py` |
| G03 / F2 | Editor e construtor | `starter/lqcviw/editor/commands.py`; `starter/lqcviw/editor/builder.py`; `starter/lqcviw/io/input_writer.py` | 03, 07, 14 | `starter/tests/test_g03.py` |
| Q03 / F3 | Vibrações e Hessiana | `starter/lqcviw/io/hessian.py`; `starter/lqcviw/analysis/vibrations.py`; `starter/lqcviw/ui/docks/vibrations.py` | 07, 09 | `starter/tests/test_q03.py` |
| Q04 / F3 | IRC, SCAN, NEB | `starter/lqcviw/io/reaction_paths.py`; `starter/lqcviw/analysis/reaction.py`; `starter/lqcviw/ui/docks/reaction.py` | 07, 14 | `starter/tests/test_q04.py` |
| Q05 / F3 | Termodinâmica e perfis | `starter/lqcviw/analysis/thermo.py`; `starter/lqcviw/ui/docks/thermo.py` | 07, 09, 10 | `starter/tests/test_q05.py` |
| Q06 / F3 | CREST, docking e conformações | `starter/lqcviw/io/crest.py`; `starter/lqcviw/analysis/conformers.py` | 06, 07, 09 | `starter/tests/test_q06.py` |
| Q07 / F4 | Orbitais, densidades e superfícies | `starter/lqcviw/io/wavefunction.py`; `starter/lqcviw/analysis/electronic.py`; `starter/lqcviw/render/volumes.py`; `starter/lqcviw/ui/docks/orbitals.py` | 08, 14 | `starter/tests/test_q07.py` |
| Q08 / F4 | Espectros básicos e avançados | `starter/lqcviw/analysis/spectra.py`; `starter/lqcviw/ui/docks/spectra.py` | 09 | `starter/tests/test_q08.py` |
| A01 / F4 | Populações e ordens de ligação | `starter/lqcviw/analysis/populations.py`; `starter/lqcviw/ui/docks/populations.py` | 08, 10, 14 | `starter/tests/test_a01.py` |
| A02 / F5 | QTAIM, NCI, ELF, LOL, IGMH | `starter/lqcviw/analysis/topology.py`; `starter/lqcviw/integrations/wave_analysis.py`; `starter/lqcviw/ui/docks/interactions.py` | 10, 14 | `starter/tests/test_a02.py` |
| A03 / F5 | Dinâmica molecular | `starter/lqcviw/io/trajectories.py`; `starter/lqcviw/analysis/dynamics.py`; `starter/lqcviw/ui/docks/dynamics.py` | 06, 10, 14 | `starter/tests/test_a03.py` |
| A04 / F5 | Cristalografia | `starter/lqcviw/io/crystals.py`; `starter/lqcviw/analysis/crystals.py`; `starter/lqcviw/render/crystals.py` | 06, 10, 14 | `starter/tests/test_a04.py` |
| A05 / F5 | Exportação de publicação | `starter/lqcviw/export/images.py`; `starter/lqcviw/export/tables.py`; `starter/lqcviw/export/animation.py` | 02, 10 | `starter/tests/test_a05.py` |
| A06 / F5 | NPAD e conversores externos | `starter/lqcviw/integrations/process.py`; `starter/lqcviw/integrations/npad.py` | 06, 10, 11 | `starter/tests/test_a06.py` |
| A07 / F6 | Extensões, projeto e workflows | `starter/lqcviw/project/store.py`; `starter/lqcviw/plugins/api.py`; `starter/lqcviw/services/workflows.py` | 04, 10, 11 | `starter/tests/test_a07.py` |
| INF03 / F6 | Desempenho, build, CI, aceitação | `benchmarks/`; `packaging/`; `.github/workflows/`; `docs/COVERAGE.md` | 11, 12 | `starter/tests/test_inf03.py` |

## Fluxo de dados e propriedade de responsabilidades
Arquivo bruto → `io/registry.py` (detecção) → adaptador do motor → `model/records.py` (validação, unidades e provenance) → serviços/controlador da sessão → cena 3D e docks. Módulos `analysis/` dependem do modelo, nunca de widgets; `render/` recebe cenas normalizadas e devolve IDs estáveis; `ui/` coordena eventos, sem parsing nem matemática química. `integrations/` executa ferramentas externas com autorização; `export/` usa registros normalizados; `project/` serializa estado e referências, não muda outputs. A infraestrutura de tarefas e cancelamento deve ficar em `services/tasks.py`, eventos em `services/events.py`, janela em `ui/main_window.py`, preferências em `ui/preferences.py`; são caminhos-alvo transversais. Evitar dependências circulares: model → nenhum módulo da UI; adaptadores → model; análise → model; serviços → interfaces; UI → serviços/render. A camada de composição é a única que escolhe backends.

## Roteiro para corrigir sem varrer o repositório
1. Reproduzir o defeito com arquivo mínimo e registrar ambiente/versão. Identificar ID pela matriz: energia incorreta Q01/Q05; modo errado Q03; orbital invertido Q07; rotação lenta G01/G02; RDF A03; exportação A05. Consultar apenas a seção correspondente e os arquivos do índice.
2. Verificar primeiro o contrato de fronteira: dado bruto → adaptador → unidade/provenance → cálculo derivado → apresentação. Se o número estiver errado no modelo, corrigir leitor ou matemática, nunca mascarar na interface.
3. Criar teste de regressão no arquivo de teste do ID antes do patch. Executar `cd starter && python -m pytest -q tests/test_<id>.py` (minúsculas); se ainda não existir, criar. Rodar suíte inteira para mudanças transversais e dependentes. Não alterar módulos não afetados.
4. Registrar resultado, arquivo, função, commit, teste e pendência em `ESTADO_PROJETO.json` e `VALIDACAO.md`. Atualizar índice apenas se decisão arquitetural registrada em ADR. Nunca remover testes para passar.
5. A cada nova sessão, ler AGENTS, estado, índice e seções pertinentes; usar o último checkpoint, não reconstruir do zero nem rebaixar critérios. Se contexto acabar, deixar o trabalho em estado consistente e próxima ação exata. Não alegar que uma conversa é suficiente para toda a implementação.

## Portões de entrega
F0: fonte/commit/licença + decisão de backend. F1: cena funcional com interação. F2: corpus de outputs e editor. F3: análise ligada a frames e comparação numérica. F4: campos eletrônicos e espectros validados. F5: integrações e performance. F6: instalação reproduzível e aceite no laboratório. Nenhum botão inerte conta como funcional. Registro por ID: not_started → implemented → tested → lab_validated; partial/blocked com motivo. Somente release se requisitos obrigatórios aprovados, documentação e avisos completos. Critérios em ESPECIFICACAO §12 e VALIDACAO.

## Checkpoint de desenvolvimento de 25/11/2026

O código ativo segue em `starter/lqcviw/`. Os 21 IDs têm um arquivo de testes no caminho previsto. Consulte `current_paths` no [mapa JSON](MAPA_MODULOS.json) para localizar as implementações e `target_paths` para o contrato arquitetural. A [matriz de cobertura](COVERAGE.md) registra os subconjuntos científicos demonstrados e as pendências de cada fase. A [decisão de renderer](decisions/0001-renderizador.md), o [protocolo](VALIDACAO.md) e o [estado estruturado](ESTADO_PROJETO.json) permitem retomar o trabalho na revisão ensaiada.

## Checkpoint 0.1.0.dev2

O diagnóstico gráfico (INF03), a seleção e a trajetória (G01/G02), as Hessianas FCHK e a termoquímica harmônica (Q03/Q05) têm evidências no [relatório da distribuição](MELHORIAS-0.1.0.dev2.md). O [estado](ESTADO_PROJETO.json) registra o canal de acesso e o que depende de validação adicional.

## Checkpoint 0.1.0.dev3

Q02/Q04 usam a associação explícita de pontos a quadros, Q03 confere a geometria dos modos, Q05 e Q07 expõem perfis e campos. O próximo passo de Q04 é validar arquivos nativos adicionais de IRC e NEB. [Evidências e limitações](MELHORIAS-0.1.0.dev3.md)

## Checkpoint 0.1.0.dev4

Q04 associa a geometria corrigida ao ponto aceito em Gaussian e expõe o resumo ORCA NEB-TS. Q07 usa processos isolados para gerar CUBE de spin e potencial eletrostático. O próximo passo usa os arquivos auxiliares de ORCA para ampliar a associação de geometrias. [Resultados e limites](MELHORIAS-0.1.0.dev4.md)

## Checkpoint 0.1.0.dev5

O primeiro ciclo operacional consolidou o fluxo da árvore ao modo vibracional e ao espectro. A próxima evolução de Q03 exige mais variantes Link1 e espectros nativos HESS. A sequência original F0–F6 e os portões de Q04, Q05 e módulos avançados permanecem em vigor. [Cobertura e benchmark](MELHORIAS-0.1.0.dev5.md)

## Checkpoint 0.1.0.dev6

O ciclo C2 integra IRC ORCA, união Gaussian, SCAN, NEB e trajetória com seleção de pontos, reprodução e exportação. Os ciclos C1–C8 complementam os portões F0–F6 e estão na [matriz de fontes](MATRIZ_FONTES.md). Os próximos critérios e limites constam no [relatório da dev6](MELHORIAS-0.1.0.dev6.md).

## Checkpoint 0.1.0.dev7

C3/C5 integram origens de ligação, C7 integra planos e RDF e C8 reorganiza os comandos por cálculo. O aceite de estados de spin adicionais, populações Gaussian e ligações periódicas permanece aberto. [Resultados por operação](MELHORIAS-0.1.0.dev7.md)

## Checkpoint 0.1.0.dev8

F1/F2/F3/F5/F6 e C1–C8 preservados. A–F são checkpoints de conectividade vinculados a G01, G02, Q01, Q04, A01, A02, A04 e INF03. A auditoria inicial foi realizada. B–F permanecem parciais segundo a matriz de aceite. [Evidências e limites](MATRIZ_ABP.md) · [Resultados quantitativos](MELHORIAS-0.1.0.dev8.md)

## Dev9

E1–E6 no checkpoint dev9: comparação em segunda cena, fontes eletrônicas censuradas, construtor, DOS/ECD, supercélula e dinâmica, projetos com navegação sob demanda. [Relatório](MELHORIAS-0.1.0.dev9.md)

**Checkpoint pós-dev9 · Q07.** Superfície de densidade total colorida pelo MEP. O teste em `test_q07.py` percorre abertura, leitura do segundo CUBE, cena, legenda, exportação VTP e troca de documento.

**Distribuição dev10.** G03, Q07, Q08, A02 e ABP-04/08 possuem fluxos novos verificados na interface e descritos no [relatório](MELHORIAS-0.1.0.dev10.md). Os critérios globais permanecem parciais. A03 é o próximo bloco de implementação.

**Pós-dev10 · A03.** Leitura LAMMPS em `io/lammps.py`, VACF em `analysis/dynamics.py` e navegação da defasagem em `ui/docks/dynamics.py`. Ver `tests/test_a03.py` e o input LAMMPS reproduzível em `tests/fixtures/lammps/`.

Dev11 · E1, E2, E3 e A03. Os fluxos validados, as duas capturas comparáveis e os limites estão no [relatório da dev11](MELHORIAS-0.1.0.dev11.md). Mantidos os portões individuais dos módulos.

Pós-dev11 · ABP-04/07/08, A01 e A04. O inspetor usa as translações de rede e os dois braços do caminho completo. As condições de aceite e os casos pendentes estão na [matriz ABP](MATRIZ_ABP.md).
