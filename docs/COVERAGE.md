# Cobertura científica da versão 0.1.0.dev7

## O que abrir e o que conferir

| Programa ou formato | Evidência nesta revisão | Alcance e limitações |
|---|---|---|
| Gaussian 09 | 13 energias e coordenada de um SCAN otimizado de divinilbenzeno | A primeira e a última energia reproduzem o resumo do Gaussian dentro de 10⁻⁶ Eh. Os ramos IRC Forward e Reverse foram verificados separadamente. |
| Gaussian 09, espectros | Outputs DVB de TD e Raman | Forças de oscilador e atividades Raman comparadas linha a linha à impressão do Gaussian, perfil normalizado por número de onda. |
| Gaussian 16 | Água MP2 do submódulo e `Gaussian16/water.log` do corpus externo | Geometria, energias e frequências. Etapas internas Link1 são sinalizadas. A CLI e a janela separam execuções Gaussian/ORCA concatenadas pelo cabeçalho e registram o intervalo de bytes selecionado. |
| ORCA 4.2 e 5.0 | Outputs de água MP2 de duas coleções | Última energia MP2 conferida com `FINAL SINGLE POINT ENERGY`. Outros métodos e arquivos auxiliares precisam de referências por versão. |
| xTB 6.7.1 (pré-lançamento) | Estrutura final XYZ de 21 átomos e energia total no output | O leitor exige estrutura final em XYZ. Arquivos de controle e todas as variantes de trajetória permanecem fora da matriz validada. |
| CREST 3.0.2 | Execução CREGEN, 50 confôrmeros de 12 átomos, comparados à tabela `crest.energies` | Energias absolutas por quadro e perfil relativo em kcal/mol. A aprovação não se estende a todos os protocolos CREST, pesos entrópicos ou docking. |
| XYZ, multi-XYZ, MOL/SDF V2000 | Geometrias, elementos, quadros e tabela de ligação | A ordem e a composição devem permanecer constantes. Aceita uma molécula por SDF. Conserva ordens explícitas. A inferência RDKit pela CLI requer hidrogênios explícitos, carga conhecida, camada fechada e elementos cobertos. |
| Molden 5.7 | Coeficientes da água MP2 restrita e canal beta do divinilbenzeno irrestrito | Geração de CUBE com PySCF, índice por spin e verificação CᵀSC. Para a água, a densidade gerada das ocupações integrou a 10,0112 elétrons numa grade 96³. Valida os casos testados. Convenções de outros emissores, bases e ECPs precisam de comparação independente. |
| Gaussian CUBE | CUBE real de CO, malha VTK e teste analítico em grade oblíqua | Um campo escalar por arquivo. Os cubos multi-orbitais requerem extensão do leitor. Para NCI, o usuário informa que a grandeza é densidade em e/bohr³. |
| VASP POSCAR/CONTCAR | Célula com espécies explícitas, teste de coordenadas fracionárias e d(hkl) | Um conjunto de coordenadas por registro. Ligações periódicas e refinamento ainda exigem implementação e corpus. |
| CIF e extended XYZ | SiC cúbico da COD 1010995 via ASE, simetria e RDF parcial | CIF ordenado de um bloco e células por quadro em extended XYZ. RDF em caixas ortorrômbicas com três eixos periódicos. Ocupações parciais e RDF triclínica ficam fora da cobertura. |

## Evidência por ID

Cada ID tem implementação parcial e um arquivo de teste executável. O mapa estruturado lista caminhos existentes, alvos futuros, módulos dependentes e critérios integrais. A evidência abaixo delimita a parte que pode ser usada hoje. [Mapa de módulos](MAPA_MODULOS.json) · [Testes](../starter/tests)

| ID | Operação implementada e verificada | Parte aberta para o aceite |
|---|---|---|
| INF01 | Dez revisões de fontes, conferência dos arquivos de licença, SBOM das wheels e decisão de backend | Licenças internas dos binários, direitos dos dados e licença do LQC |
| INF02 | Identidade por registro e por átomo, coordenadas finitas, unidades e origem por propriedade importada | Contratos de eventos completos e IDs persistentes entre sessões |
| G01 | Leitura XYZ, busca por árvore espacial, picking, distância, ângulo e diedro | Sistemas não convencionais, ligações periódicas e limites sob carga no hardware-alvo |
| G02 | Quatro estilos, câmera, seleção Qt/VTK, rótulos, medida sobre a molécula, contatos geométricos, LOD a partir de 1.000 átomos, PNG ampliado | Rótulos avançados, interação sob diferentes GPUs e densidades de tela |
| Q01 | cclib por adaptador, xTB e CREST por leitores locais, metadados e valores ausentes | Vincular cada etapa interna Link1 a propriedades e geometria, mais versões e recuperação de arquivos truncados |
| Q02 | Séries e limiares de otimização, gráfico e seleção interativa dos passos com correspondência confirmada | Convenções e vínculo com cada etapa em mais motores |
| G03 | Edição cartesiana, desfazer/refazer uma edição, invalidação de resultados derivados e exportação XYZ | Construtor por fragmentos, histórico completo e escritores de inputs |
| Q03 | Hessianas FCHK/ORCA e modos verificados de Gaussian Opt+Freq, Link1 e ORCA OUT. Árvore, pausa, retomada, vetores e sincronização IR/Raman | Mais emissores, isótopos, blocos ambíguos e intensidades de .hess |
| Q04 | IRC ORCA com gradientes, convergência e auxiliares verificáveis, união Gaussian, SCAN e NEB interativos | Mais versões e sidecars ORCA reais, união de ramos em orientações diferentes e comparações de teoria adicionais |
| Q05 | Perfis SCF/H/G entre cálculos compatíveis, componente vibracional harmônica pela GUI | Reconstrução RRHO/quase-RRHO, misturas e estados padrão adicionais |
| Q06 | Leitura de ensemble CREST, energias/pesos de Boltzmann e RMSD por Kabsch | Clustering com permutação de átomos, degenerescência e docking |
| Q07 | Molden → orbital alfa/beta, densidade total ou densidade de spin → CUBE, integral em caixa finita, potencial eletrostático de todos os elétrons, isosuperfície VTK e VTP | Convergência de densidade em outras moléculas e equivalência AO em mais bases e formatos |
| Q08 | Perfis IR, atividade Raman e força de oscilador UV-vis. Transições IR/Raman clicáveis abrem o modo | Conversão de atividade Raman em intensidade experimental, NMR, ECD e outras técnicas |
| A01 | Cargas por esquema presente no output, acessíveis na GUI | Mayer/Wiberg e comparação quantitativa entre esquemas |
| A02 | Amostragem NCI por gradiente reduzido e sinal de λ₂ em grade, conferida com função analítica | QTAIM, ELF, LOL, IGMH, comparação NCI em corpus e convergência de grade |
| A03 | MSD em Å² sobre trajetória já desembrulhada e RDF parcial com normalização por pares elegíveis e célula por quadro | Médias por origem temporal, RDF triclínica, VACF e coeficiente de difusão |
| A04 | Célula POSCAR, CIF com grupo e expansão de simetria, d(hkl) pela métrica recíproca | Desordem, operações de supercélula e planos desenhados |
| A05 | Exportação de PNG, CSV, XYZ e VTP de superfície, SVG de perfis | Vídeo e exportação vetorial de moléculas |
| A06 | Conversor formchk local com argumentos separados, timeout e saída em área temporária | Executável Gaussian licenciado, fixture de conversão real, NPAD e acesso remoto |
| A07 | Projeto JSON com caminho relativo ao arquivo, execução e quadro escolhidos, escrita atômica e reabertura | Projeto com múltiplos cálculos, extensões e workflows |
| INF03 | Wheel, instalação limpa Ubuntu 24.04, CI configurada, benchmarks repetíveis e comparação de fontes | Aceite no notebook do laboratório, latência nos discos físicos do LQC, Windows e versão candidata |

## Portões de aceite

F0 tem revisões prioritárias, decisão de backend e inventário de distribuição. F1 tem interação real e medições em X11 virtual. F1 também tem ensaios de importação de 100 MB e 1 GB com a janela responsiva e cancelamento medido. F2–F5 têm as verificações científicas discriminadas acima. F6 tem distribuição de desenvolvimento instalada em Ubuntu limpo. A liberação como versão candidata requer concluir as validações abertas na matriz, executar no hardware de referência e obter o aceite do LQC. [Estado do projeto](ESTADO_PROJETO.json) · [Protocolo e medições](VALIDACAO.md)

A dev3 acrescenta validação com arquivos reais Gaussian e ORCA e um ensaio quantitativo de densidade de spin. O relatório identifica a geometria, as frequências e os valores de referência utilizados. [Relatório detalhado](MELHORIAS-0.1.0.dev3.md)

## Checkpoint 0.1.0.dev4

Os arquivos completos Gaussian e ORCA do ARC exercitam pontos de caminhos reacionais, geometria aceita, disponibilidade parcial de imagens e energia do TS refinado. O potencial em Eh/e foi comparado a integrais de referência. [Resultados da dev4](MELHORIAS-0.1.0.dev4.md)

## Checkpoint 0.1.0.dev5

A associação vibracional exige que o arquivo confirme as frequências, o quadro e os vetores. Os modos de Hessiana usam as coordenadas armazenadas na própria Hessiana. As medições de quadros por segundo são da nuvem. [Relatório](MELHORIAS-0.1.0.dev5.md)

## Checkpoint 0.1.0.dev6

O gráfico do painel Mecanismos é navegável e sincronizado com a reprodução. O leitor mantém ausência de geometria, origem e unidades explícitas. A [matriz de fontes](MATRIZ_FONTES.md) relaciona C1–C8 aos módulos. [Relatório da dev6](MELHORIAS-0.1.0.dev6.md)

## Checkpoint posterior à dev6

O código importa as intensidades IR nativas de um ORCA HESS quando confirma frequência e vetor com correspondência única, com tolerância de 0,2 cm⁻¹ e sobreposição absoluta mínima de 0,995. As intensidades ficam indisponíveis quando a correspondência falha ou as massas são alteradas. A água do exemplo público forneceu três intensidades em km/mol. O clique na segunda transição abriu o modo correto na janela. [Hessiana pública do vibAnalysis](https://github.com/teixeirafilipe/vibAnalysis/blob/97b9a54149264e9e86ea65a15599843ea9450610/examples_orca/h2o-opthess.hess)

## Checkpoint 0.1.0.dev7

G01/A01 consultam pares por quadro, ordens explícitas, valência RDKit, índices de Mayer ORCA e intervalos por elementos. A03/A04 levam célula, seção de Miller e g_AB(r) à GUI. Q03/Q08 usam intensidades IR HESS verificadas. [Resultados por operação](MELHORIAS-0.1.0.dev7.md)

## Checkpoint 0.1.0.dev8

ABP no caminho padrão. FCHK, MDL, Mayer ORCA, WBO xTB, Molden restrito e coordenação 3D com imagem periódica. Contatos direcionais e anéis explícitos em V2000. [Evidências e limites](MATRIZ_ABP.md) · [Resultados quantitativos](MELHORIAS-0.1.0.dev8.md)

## Dev9

A dev9 adiciona ECD Gaussian com convenção R(length) reconhecida, DOS por canal de spin, supercélula CIF/POSCAR, RMSD/RMSF/MSD por seleção e entradas moleculares nos formatos descritos no relatório. [Relatório](MELHORIAS-0.1.0.dev9.md)

**Q07 após a dev9.** MEP em Eh/e interpolado nos vértices de uma isodensidade positiva em e/bohr³, inclusive em grades oblíquas com origens e espaçamentos distintos. Os cabeçalhos identificam as grandezas. O programa rejeita incompatibilidade de geometria, origem Molden identificada divergente ou superfície fora do potencial. Campos antigos sem assinatura comum exibem origem não verificada. O VTP inclui coordenadas em Å, escalares, isovalor e proveniência. Outros cabeçalhos de programas externos ainda dependem de validação.

**PDOS molecular (Q07).** O leitor Molden usa coeficientes, ocupações, energias e sobreposição calculada pelo PySCF. A soma dos pesos |S½C|² nos AOs dos átomos selecionados determina a área de cada nível. O CSV identifica os sítios e canais. O ensaio irrestrito verifica a soma dos grupos complementares e a integral; a interface confere os cinco AOs de oxigênio no exemplo restrito de água. O limite de 600 AOs se aplica à projeção. A projeção depende da base e do esquema Löwdin. PDOS periódica permanece aberta.

**Pós-dev10 · A03.** Dump custom de texto LAMMPS, extensões .lammpstrj/.dump, com `id`, `element`, `dump_modify ... units yes` e unidades real ou metal. Suporta coordenadas cartesianas e escaladas, caixas ortogonais e triclínicas, origens deslocadas e imagens declaradas. A identidade é conferida a cada quadro. Para VACF, use também `vx vy vz` e `dump_modify ... time yes`. A FFT calcula a média de v(t)·v(t+τ) sobre as origens disponíveis e os átomos selecionados, em Å²/ps², com tempos uniformes e sem remoção de deriva. O CSV informa a seleção e o número de origens por defasagem. Dumps binários, unidades reduzidas, espécies variáveis e tipos numéricos sem mapa químico permanecem abertos.

Dev11. Navegação, cargas com seleção bidirecional e exportação, reflexão e pontes estão cobertas em test_g02.py, test_g03.py e test_abp.py. Dumps LAMMPS e integrais de velocidade estão em test_a03.py. [Limites por operação](MELHORIAS-0.1.0.dev11.md)

**Pós-dev11.** Em CIF/POSCAR com PBC 3D e até 128 sítios, Pontes abre a lista de caminhos polares por imagens. O gráfico e o CSV utilizam as coordenadas transladadas. Controles de quartzo, rutilo e sal-gema em test_a04.py.
