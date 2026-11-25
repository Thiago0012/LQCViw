# LQCViw | Especificação técnica de engenharia
**Laboratório de Química Computacional (LQC) · v0.1 · 25 de novembro de 2026**

## 01 — Visão, produto e limites
LQCViw será um aplicativo desktop gratuito de visualização, edição e pós-processamento de resultados de química computacional para diferentes linhas de pesquisa do LQC. Priorizar a experiência de uso do Chemcraft comercial: interação imediata, legibilidade, representação 3D de alta qualidade, acesso a dados sem excesso de painéis. GaussView inspira construção e edição; demais programas inspiram funcionalidades especializadas. Não é um novo motor DFT nem uma interface do GeoCore; integra motores de cálculo externos e ferramentas científicas de modo independente.

Requisitos de produto: local/offline após instalação; sem prazo de expiração, assinatura ou telemetria; português brasileiro e arquitetura i18n para inglês; Ubuntu 24.04 x86_64 prioritário e Windows posterior; interface acessível, atalhos e navegação por teclado; dados originais imutáveis. Projeto preferencialmente aberto, licença final a aprovar pelo LQC após auditoria. Nenhuma marca de terceiros na identidade do aplicativo.

Definição de sucesso: equivalência verificável nas funções centrais utilizadas pelo laboratório, com cobertura explícita por motor/versão. Não prometer 100% de todas as funções proprietárias; validar cada recurso. Códigos disponíveis não garantem compatibilidade, precisão ou licença adequada. Fases F0–F6 são entregas incrementais, não funcionalidades já presentes.

## 02 — Referência visual e contrato de interface
![Mockup aprovado](../assets/interface_referencia.png)
Figura 1. Conceito visual aprovado, gerado anteriormente; a barra de título ainda exibe o nome provisório. Substituir por LQCViw. A geometria, log, valores e curvas são ilustrativos e não constituem referência científica.

Janela principal: menus horizontais exatamente Editor, Arquivos, Visualizador, Análise, Ferramentas, Ajuda. Barra de ferramentas compacta, ícones com tooltip e atalhos. Canvas central branco padrão (#FFFFFF), cores CPK configuráveis, antialiasing, projeção ortográfica/perspectiva, fundo transparente na exportação. Painéis com fundo #F5F7FA, texto #182333 e acento #3979BD; sem ribbon volumoso. Proporção inicial 18% árvore, 58% canvas, 24% propriedades. Dock inferior recolhível, altura inicial 24%; abrir apenas a aba contextual, permitir divisão em múltiplos gráficos quando solicitada. Painéis redimensionáveis, destacáveis, ocultáveis; maximizar canvas com F11. Salvar/restaurar layout e tema. Suportar 1280×720 e escala HiDPI; não depender de resolução fixa.

Árvore à esquerda: projeto > pasta > cálculo > etapas (otimização, frequências, IRC, propriedades). Importação por arrastar/soltar; agrupamento por programa ou usuário; busca, filtro por estado, seleção múltipla, comparação. Não copiar arquivos grandes sem autorização. À direita: propriedades em seções recolhíveis; tabs Estrutura, Orbitais, Vibrações, Termodinâmica, Espectros, Interações. Mostrar apenas o que existe, com motivo para indisponibilidade e botão de arquivo complementar. Rodapé: átomos, carga, multiplicidade, método, frame e progresso; sem dados inventados.

## 03 — Menus e interação
| Menu | Ações obrigatórias previstas |
|---|---|
| Editor | Desfazer/refazer; seleção por elemento/fragmento; copiar/colar; tabela periódica; adicionar/remover átomos e ligações; valência; editar coordenadas, distância, ângulo, diedro; restrições; alinhamento; fragmentos; simetria |
| Arquivos | Abrir, pasta/projeto, anexar dados auxiliares, recentes, reabrir, fechar, salvar projeto, importar/exportar estruturas, imagens, vídeos, CSV/XLSX, inputs, preservar arquivo bruto |
| Visualizador | Ball-and-stick, CPK, wireframe, licorice, poliedros, superfícies, rótulos, cores, raios, ligações tracejadas, clipping, eixos, centro, zoom, projeção, iluminação, tela cheia |
| Análise | Propriedades, geometrias, comparação, energias, termodinâmica, vibrações, orbitais, DOS/PDOS, espectros, IRC/NEB/SCAN, conformações, cargas, interações, dinâmica, cristais |
| Ferramentas | Conversores, plugins, executáveis externos, preferências, gerenciar cache, inspeção do log, unidades, exportação em lote, diagnósticos, NPAD opcional |
| Ajuda | Manual, atalhos, exemplos, cobertura por formato, referências, licenças, versão, relatório de erro sem dados pessoais |

Interação proposta: arrastar botão esquerdo para rotacionar, central para transladar, roda para zoom; clique para selecionar, Ctrl para multisseleção, Esc para cancelar, Home para enquadrar. Configurável. Ferramenta de distância (2 átomos), ângulo (3), diedro (4), seleção sincronizada entre tabela e cena. Botões comuns: Abrir, Salvar, Desfazer, Distância, Ângulo, Diedro, Enquadrar, Superfícies, Orbitais, Espectros, Animação. Desabilitar ações sem dados com explicação. Alterações de estilo não mudam geometria; editar uma estrutura de cálculo cria cópia/ramo e invalida propriedades dependentes. Modo apresentação sem painéis.

## 04 — Arquitetura e contratos de dados
Camadas: UI Qt → serviços de aplicação (comandos, jobs e eventos) → núcleo químico → adaptadores de arquivos e módulos de análise → renderizador. Renderização desacoplada do parser; nenhuma leitura lenta na thread gráfica. Uma API de cena; renderer VTK ou AvogadroLibs selecionado após benchmark, não os dois na mesma cena. Python 3.12 no Ubuntu como base proposta, NumPy/SciPy para matemática, PySide6, PyQtGraph; C++ e shaders apenas se medição justificar. HDF5/Zarr opcional para grandes matrizes; JSON versionado para projetos, sem pickle.

Modelo CalculationRecord: id UUID, source_uri, SHA-256 opcional sob demanda, parser_id/version, programa/versão, jobs[], método, base/ECP, solvente/modelo, carga, multiplicidade, temperatura, pressão/estado padrão, status, warnings. GeometryFrame: Z[N], coords[N,3] Å, atom_ids, cell[3,3] Å, PBC[3], step, time, energy_ref, source_span. Property: key, value/array, unit, origin (extracted/converted/derived), method, uncertainty/status, source_span e dependencies. Ausente = null/indisponível, nunca zero. Wavefunction: AO/basis, representação esférica/cartesiana, coeficientes alpha/beta, ocupações, overlap, ECP, orbital energies, normalização. ModeSet: frequência, vetor, convenção, massas, intensidades. Trajectory: frames lazy, mapping de átomos, direção, coordenada, energias. Spectrum: transições discretas, intensidade, eixo/unidade, perfil. Grid: origem, eixos vetoriais, dimensões, valores, unidade, ordenação, periodicidade. Separar ligações explícitas, inferidas e índices de ligação; nunca representar Wiberg como ordem inteira sem aviso.

Interface Reader: detect(header, suffix, context) → confiança; parse(path, options, cancel) → CalculationRecord; capabilities() → formatos/versões/propriedades. File resolver vincula .out/.hess/.gbw pelo basename e identidade estrutural, não apenas nome. Em caso de ambiguidade pedir seleção. Validar dimensões, units, atom mapping e consistência. Resultado parcial permitido e distinguido de convergido, cancelado ou falho. Múltiplos jobs Link1 / concatenados são preservados; SCF final não é sinônimo de otimização concluída. Eventos: opened, frameChanged, selectionChanged, propertyReady, cancelled. API de plugins versionada, lazy load, permissões locais, subprocessos isolados quando necessário.

## 05 — Hierarquia das fontes e estratégia de integração
Tier 1 é prioridade de engenharia, tier 2 amplia cobertura, tier 3 módulos avançados e estudos específicos, tier 4 referências funcionais. Usar manifesto JSON para URLs e caminhos candidatos; nunca tratar disponibilidade do repositório como licença para copiar. Clonar revisão, revisar LICENSE/NOTICE de todo módulo e dependência, registrar SHA, licença, autor, origem e modificações; gerar SBOM (SPDX/CycloneDX). cclib/AvogadroLibs BSD-3-Clause e PySCF Apache-2.0 confirmados nas fontes consultadas. Outros termos precisam ser checados no commit. GPL/LGPL e licenças de dados têm obrigações próprias; subprocesso não garante por si só compatibilidade. Escolher licença do LQCViw com o LQC antes de redistribuir. Não descompilar Chemcraft, GaussView ou contornar trial. EULA Chemcraft §1.4 restringe engenharia reversa; usar manual e observação legítima de interface como referência. Solicitar autorização se necessário.

| Prioridade | Fonte | Aproveitamento planejado |
|---|---|---|
| 1 | cclib + cclib-data | Adaptadores de outputs, atributos, corpus de regressão; verificar direitos dos arquivos |
| 1 | AvogadroLibs ou VTK | Render, edição, seleção, geometrias; benchmark e escolha de backend |
| 1 | PySCF | Avaliação AO/MO, densidade e potencial quando dados suficientes |
| 1 | PyQtGraph | Gráficos interativos e espectros |
| 2 | ASE, RDKit, pymatgen | Trajetórias, formatos, cristalografia, fragmentos e quimioinformática |
| 2 | Open Babel, MDAnalysis | Conversões e dinâmica; avaliar licença e integrar opcionalmente |
| 2 | PyMOL open-source | Estilos, iluminação, imagens de publicação |
| 3 | Gabedit, IQmol, Jmol | Leitores, visualização eletrônica, espectros e simetria; revisar licenças |
| 3 | Multiwfn, Critic2, OVITO | Integrações opcionais de topologia e análise atomística |
| 4 | Chemcraft, GaussView, Molden, VMD, VESTA | Referência de UX, análise, formatos, dinâmica e poliedros; sem código proprietário |

Acervos: clonar fontes em vendor/ (fora do pacote inicial), registrar source-lock.json, manter patches próprios versionados; bibliotecas distribuídas via gerenciador de pacotes com hashes e lockfile por plataforma. Script de aquisição fornecido não clona submódulos; revisar URLs antes de adquiri-los. Separar vendor de src e não commitar binários. Fixar versões após testes; não presumir que o último commit é estável. Fonte original do LQCViw em starter/ é ponto de partida, não fork completo.

## 06 — Compatibilidade de leitura e interoperabilidade
| Origem | Formatos e dados prioritários | Caminho de integração |
|---|---|---|
| Gaussian | .log/.out, .gjf/.com, .fchk; .chk por conversão | cclib, leitor input, formchk local |
| ORCA | .out, .inp, .hess, .engrad, .xyz, .gbw, .property.txt, JSON, IRC/NEB | cclib, leitores próprios e utilitários ORCA |
| xTB | output, .xyz, coord, xtbopt, xtb.trj, charges, wbo, hessian, docking/path | cclib quando aplicável; leitores de auxiliares |
| CREST | crest_conformers.xyz, crest_best.xyz, crest.energies, log | multi-XYZ + metadados; não confundir energia e comentário |
| Outros quânticos | GAMESS, Psi4, NWChem, Q-Chem, Molpro, Turbomole, ADF/AMS | cclib conforme versão e cobertura; testes por motor |
| Intercâmbio | XYZ/extXYZ, MOL/SDF, MOL2, PDB, CML, CJSON, Molden, WFN/WFX, CUBE/DX | leitores dedicados, ASE/RDKit/Open Babel conforme termos |
| Periódicos | CIF, POSCAR/CONTCAR, XDATCAR, VASP outputs, Quantum ESPRESSO | ASE/pymatgen/adaptadores; células/PBC/k-points |
| Dinâmica | LAMMPS dump/data/log, DCD, XTC, TRR, multi-XYZ | ASE/MDAnalysis; topologia, tempo, unidades e PBC |

Conversores externos instalados/licenciados pelo usuário: Gaussian `formchk input.chk output.fchk`; ORCA `orca_2mkl nome -molden`, `orca_2json nome` (verificar versão e parâmetros), `orca_plot` e `orca_2aim` conforme manual. Resolver binário confiável, executar sem shell, validar argumentos, timeout, cancelamento, stderr, saída em pasta temporária e confirmação de substituição; não enviar arquivos para internet. Não burlar criptografia ou licenciamento. Dados não calculados só podem ser derivados se houver informação suficiente, e sempre com proveniência. A leitura de .out pode não conter coeficientes ou vetores; solicitar .fchk, .hess, .gbw convertido ou cube.

## 07 — Catálogo funcional e implementação científica I
| ID / fase | Funcionalidade | Implementação / critério principal |
|---|---|---|
| G01 F1 | Abrir, selecionar, zoom, rotação, medidas | 3D real, picking por ID; medidas verificadas |
| G02 F1 | Estilos, rótulos, cores, raios, imagens | CPK, ball/stick, wireframe, licorice, space filling; export PNG/SVG onde aplicável |
| G03 F2 | Editor e construtor | Comandos reversíveis; fragmentos; tabela periódica; inputs Gaussian/ORCA/xTB |
| Q01 F2 | Output e propriedades | cclib; SCF, método, base, carga, multiplicidade, status e provenance |
| Q02 F2 | Otimizações e convergência | Geometrias intermediárias, gradiente, energia, tolerâncias e frame sincronizados |
| Q03 F3 | Frequências, Hessiana e animação | Modo real/imaginário, intensidades, amplitude, velocidade, vetores e exportação |
| Q04 F3 | IRC/NEB/SCAN | Direções, energia, geometria, medidas vs frame, conectividade e correspondência de extremos |
| Q05 F3 | Termodinâmica e perfis | ΔE, ΔH, ΔG, TΔS, ZPE, referências e estequiometria; tabelas/figuras |
| Q06 F3 | CREST e docking | Ranking, RMSD, clustering, populações com condições e energia declaradas |
| Q07 F4 | MO e densidade | Alpha/beta, HOMO/LUMO/SOMO, isosuperfícies ±, grade, opacidade, gap |
| Q08 F4 | Espectros | IR/Raman/UV-Vis/NMR/ECD conforme dados, stick + alargamento, seleção vinculada |

Equações geométricas: dᵢⱼ = ‖rᵢ − rⱼ‖; θ = acos[(u·v)/(‖u‖‖v‖)], limitar argumento a [−1,1]. Diedro via atan2 das projeções no plano perpendicular à ligação central; documentar sinal e testar ±180°. RMSD = sqrt[Σᵢwᵢ‖Rrᵢ+t−sᵢ‖²/Σᵢwᵢ], Kabsch com det(R)=+1, correspondência e permutação explícitas. PBC: converter em coordenadas fracionárias e resolver imagem mínima corretamente inclusive células triclínicas. Para ligações inferidas, usar vizinhança espacial e raios covalentes; heurística d < f(r_cov,i+r_cov,j) não é ordem química; tratar metais, estados de transição, H-bond e ligações em evolução separadamente. Animação vibracional sem reconstrução instável de ligações por frame.

## 08 — Matemática e convenções de estrutura eletrônica
ψᵢ(r) = Σμ Cμᵢ χμ(r); cada χ é função de base contraída com primitivas gaussianas e fatores de normalização. ρ(r) = Σᵢ nᵢ|ψᵢ(r)|² = Σμν Pμν χμ(r)χν(r) para funções reais; P = C diag(n) Cᵀ. Para complexas usar conjugação. Densidade de spin = ρα − ρβ. Verificar CᵀSC ≈ I e Tr(PS) ≈ Nₑ (convenção de ocupações, ECP e spin explícitos). Em unidades atômicas, V(r)=Σ_A Z_A/|r−R_A|−∫ρ(r′)/|r−r′|dr′; tratar ECP e singularidades adequadamente. Para densidades correlacionadas usar matriz 1-RDM quando disponível; não assumir densidade de orbitais ocupados em todos os métodos. Fases de MO arbitrárias; comparar orbitais até sinal e subespaço degenerado por sobreposição.

PySCF: referência pyscf.tools.cubegen e avaliação AO; montar base, ordem de funções, normalização e convenção spherical/cartesian compatíveis com arquivo. Evitar reotimização/novo SCF. Validar com cubes oficiais; grade em bohr ou Å claramente indicada, origem e eixos completos, sinal e ordem de valores. Isosuperfícies por marching cubes (VTK FlyingEdges quando aplicável), suavização apenas visual e nunca alteração dos valores originais. Usar +isovalor e −isovalor para orbitais, densidade positiva e ESP mapeado sobre uma isodensidade definida. Cache por hash do estado, grade, isovalor e convenção. Limitar memória, processamento por blocos. Exportar cube preservando unidades. Gap = ε_LUMO − ε_HOMO para canais apropriados; não confundir gap orbital com gap fundamental ou excitação óptica. DOS/PDOS devem declarar alargamento e método de projeção (Mulliken etc.).

## 09 — Matemática vibracional, termodinâmica e espectroscopia
H = ∂²E/∂R∂R; F = M⁻¹/²HM⁻¹/²; Fqₖ=λₖqₖ; ν̃ₖ=sgn(λₖ)√|λₖ|/(2πc), após conversão de unidades coerente. Modos 3N−6 (não linear) ou 3N−5 (linear), ressalvas para restrições, sólidos, projeção e modos translacionais/rotacionais. R(t)=R₀+A M⁻¹/²qₖ cos(2πt/T) para q mass-weighted; se deslocamento cartesiano já fornecido, não dividir por massas novamente. Frequência imaginária é movimento ilustrativo ao animar, sem período físico real. Verificar sinais, normalização e massa contra arquivo; tolerância para frequências baixas configurável, nunca ocultar negativas. Um TS de primeira ordem possui uma negativa significativa, mas só mecanismo e IRC/validação geométrica demonstram conexão pretendida. Não aprovar automaticamente uma rota.

E_rel,i = (Eᵢ−E_ref)×627,509474 kcal/mol para Eh; 1 Eh≈27,211386 eV; 1 bohr≈0,529177 Å. cclib scfenergies/moenergies geralmente eV; enthalpy/freeenergy Eh, entropy Eh/K; verificar documentação da versão. H = E_el + correções térmicas conforme motor; G = H−TS; ZPE = (1/2)Σ hν (modos reais apropriados). ΔX_rxn = ΣνᵢXᵢ; ΔG‡=G_TS−G_R; ΔG_rxn=G_P−G_R; usar referências compatíveis, mesma composição total, carga, método, base, solvente, T e estado padrão. Single point composite: G≈E_high+(G_low−E_low) apenas com protocolos e geometria documentados. Correção ideal gás 1 atm → 1 M por espécie: RT ln(C°RT/p°) com unidades coerentes e Δn para reação; não aplicar automaticamente se solvatação já inclui conversão. Quasi-RRHO opcional com método, cutoff e referência explícitos. Eyring k=κkBT/h exp(−ΔG‡/RT) sob hipóteses TST, não taxa universal.

CREST: pᵢ=gᵢ exp(−ΔGᵢ/RT)/Σⱼgⱼ exp(−ΔGⱼ/RT); usar ΔE somente rotulando aproximação; não somar degenerescência duas vezes. Diferentes composições/estados não combináveis sem tratamento químico. Espectro S(x)=ΣᵢIᵢK(x−xᵢ); Gauss normalizada K=exp(−x²/2σ²)/(σ√(2π)), σ=FWHM/[2√(2ln2)]; Lorentz K=(γ/π)/(x²+γ²), FWHM=2γ; Voigt opcional. IR eixo cm⁻¹ invertível; intensidades e transmitância não equivalentes sem modelo/calibração. UV-Vis λ[nm]=1239,841984/E[eV], tratar transformação de densidade espectral com jacobiano quando pertinente; RMN: deslocamento químico relativo a referência, δ≈σ_ref−σ_sample. Escala de frequência documentada e não aplicada silenciosamente. Raman depende de atividades e condições experimentais para converter intensidades.

## 10 — Módulos avançados, dinâmica, cristais e exportação
| ID / fase | Capacidade | Requisito científico |
|---|---|---|
| A01 F4 | Cargas/ligação, Mulliken, Löwdin, Hirshfeld, NPA, Wiberg/Mayer | Exibir esquema, base, origem e unidades; NBO somente se dados/licença disponíveis |
| A02 F5 | QTAIM, ELF, LOL, NCI/IGMH, aromaticidade | Integrar Multiwfn/Critic2 autorizados; ler WFN/WFX/cube; mostrar método e parâmetros |
| A03 F5 | Dinâmica (LAMMPS, outros) | Frames lazy, PBC, unwrap, tempo, RMSD, RMSF, RDF, MSD; seleção estável |
| A04 F5 | Cristalografia | CIF/POSCAR, células unitárias, simetria, supercélulas, planos, poliedros, PBC |
| A05 F5 | Publicações | PNG alta resolução/alpha, SVG de gráficos, PDF de figuras, CSV/XLSX, MP4/GIF opcional |
| A06 F5 | NPAD e integração | SSH/SFTP opt-in, consulta squeue, download, acompanhar jobs; não armazenar senha; nenhuma submissão sem confirmação |
| A07 F6 | Extensões e workflows | API documentada, comparações em lote, projeto compartilhável, histórico e export reproduzível |

QTAIM: ∇ρ=0 em pontos críticos, classificar por autovalores da Hessiana de ρ; caminhos de ligação não são prova isolada de enlace químico. NCI: s=|∇ρ|/[2(3π²)^(1/3)ρ^(4/3)]; mapear sign(λ₂)ρ, λ₂ autovalor intermediário da Hessiana da densidade. ELF/LOL/IGMH: preferir implementações científicas validadas e registrar convenções de spin, fragmentos e grade; não substituir por aproximação sem rotular. RDF g_AB(r)=contagem média normalizada pelo número de referências, densidade e volume da casca; tratar A=B e PBC. RMSFᵢ=sqrt(⟨‖rᵢ−⟨rᵢ⟩‖²⟩); MSD=⟨‖r(t)−r(0)‖²⟩ com unwrap; D≈slope(MSD)/(2d) no regime difusivo. Para cristal r=A f, A matriz de vetores de célula; simetria e tolerâncias explícitas.

Exportar resultados com método, unidades, referência e origem. Perfis energéticos: pontos/patamares discretos e interpolação rotulada apenas como guia visual, não superfície de energia real; export XLSX com células e gráfico editáveis, opcional CSV. Imagens: resolução DPI e tamanho configuráveis, transparência, projeção, escalas, cores e legenda; exportar parâmetros de cena para reprodução. Não inferir estrutura periódica a partir de XYZ simples sem célula.

## 11 — Desempenho, robustez e distribuição
Metas iniciais, não medições: notebook Ryzen 7 5825U, 8 GB RAM, Ubuntu 24.04; documentar GPU, driver, resolução, versão e carga. Inicialização a frio ≤3 s como meta aspiracional (medir p50/p95 de 10 execuções); abertura XYZ 100 átomos ≤1 s; rotação 1000 átomos alvo 60 FPS ou p95 frame ≤16,7 ms em cenário padrão, mínimo aceitável a negociar 30 FPS; 10 mil átomos ≥30 FPS com LOD em modo otimizado; RSS ocioso alvo ≤500 MB; arquivos de 100 MB/1 GB sem bloquear UI, progresso e cancelamento. Medir separadamente parser, preparação e GPU. Usar mesma máquina e cena ao comparar Chemcraft, VTK e Avogadro; registrar versões e drivers. Sem afirmações de superioridade sem benchmark.

Instanciamento, impostors de esferas/cilindros, batching por material, frustum culling, LOD durante rotação, atualização incremental e vizinhos por cell list/k-d tree (não O(N²) em produção). Cache LRU de grids e frames com orçamento configurável, streaming de trajetórias, memmap quando seguro, worker threads/processos, cancel tokens, progress signal e operações pesadas fora da UI. Preservar a geometria original, nunca reduzir precisão científica para renderizar mais rápido. fallback software/driver Mesa quando compatível, testar antes. Monitorar RAM e VRAM; preflight de grid NxNyNz×bytes e limite de arquivo. Erros locais com mensagens úteis, autosave atômico, recuperação de sessão; não interpretar outputs como scripts. Desabilitar execução de plugins desconhecidos, não abrir arquivos comprimidos sem limites; proteger contra path traversal e dados maliciosos. Logs sem secrets; política opt-in para enviar diagnóstico.

Empacotamento: venv dev e lockfiles com hashes; testar AppImage/DEB ou pacote equivalente e instalador Windows. Sem Wine. CI Linux e Windows, unit/integration/GUI, testes de regressão de imagem com tolerância e comparação numérica; SBOM e THIRD_PARTY_NOTICES, documentação de instalação, desinstalação e atualização manual. Escolher mecanismo de distribuição com LQC; não incorporar Gaussian, ORCA ou Chemcraft binários. Versionamento semântico; schema de projetos com migrações, backups e release notes.

## 12 — Plano de execução e aceitação
| Fase | Entrega demonstrável | Bloqueio para avançar |
|---|---|---|
| F0 | Inventário/licenças/locks, ADRs, VTK vs Avogadro, arquitetura | Licenças revisadas e benchmark reproduzível |
| F1 | GUI branca funcional, árvore, XYZ, estilos, picking e medidas | Arquivos reais e testes de interação |
| F2 | cclib, ORCA/Gaussian/xTB, editor e provenance | Matriz por formato; múltiplos jobs e falhas tratadas |
| F3 | Frequências, IRC/SCAN/NEB, CREST, termodinâmica e espectros básicos | Comparação numérica com arquivos e visualizadores |
| F4 | Orbitais/densidades, cargas, espectros avançados | Integração de densidade, convenções AO, spin, cubes validados |
| F5 | Dinâmica, cristais, topologia, exportação, integração externa | Benchmarks, testes de módulos e licenças |
| F6 | Instalação, documentação, testes de laboratório, release candidato | Relatório de falhas, critérios críticos aprovados pelo LQC |

Aceitação: comparar com output original (fonte primária) e Chemcraft/GaussView/Molden como referências independentes; ausência de divergência visual não prova validade. Tolerâncias iniciais para dados extraídos: 1e−6 Eh ou precisão impressa, 1e−4 Å, 0,01°, 0,1 cm⁻¹, 0,01 kcal/mol após conversão; ajustar pela resolução do arquivo. Para cálculos derivados, fixtures analíticos, comparação de grid (RMSE e integral), sinal orbital e mapeamento; tolerâncias específicas por algoritmo. Testar moléculas pequenas, radical, íon, ECP, metais, bases d/f, modos degenerados/lineares, arquivos corrompidos, trabalhos incompletos, IRC nos dois sentidos, múltiplos jobs, PBC, estruturas 100/1000/10000 átomos. Integração: clicar gráfico → frame correto, clicar frequência → modo correto, editar → invalidação, exportar → abrir arquivo externo, reabrir projeto → mesmo estado.

Amostras do laboratório: rotas Si–Si, Al–Al, Si–Al, Na+, estados de transição, IRC Gaussian/ORCA, xTB Dock e CREST; pedir autorização e anonimizar antes de versionar. Adicionar linhas de pesquisa de outros membros: dinâmica, materiais, espectroscopia, coordenação. Testes de usabilidade: abertura de arquivo, medida, frequência imaginária, orbital, comparação de rota e exportação; medir taxa de conclusão, erros e tempo comparado ao Chemcraft, recolher feedback. Critérios críticos: nenhum valor científico inventado, sem corrupção de arquivos, sem crash em fixtures, sem funcionalidades falsas. Status por ID: não iniciado, implementado, testado, validado no laboratório, bloqueado. O relatório VALIDACAO.md registra o estado inicial real.

## 13 — Fontes e referências técnicas
Fontes oficiais consultadas nesta preparação (25/11/2026). Os demais projetos e seus links estão no manifesto, para verificação durante F0. Não se fez auditoria integral de commits.
- cclib: https://github.com/cclib/cclib ; documentação https://cclib.github.io/ ; corpus https://github.com/cclib/cclib-data
- AvogadroLibs: https://github.com/OpenChemistry/avogadrolibs ; estrutura de módulos descrita em AGENTS.md do projeto.
- PySCF: https://github.com/pyscf/pyscf ; licença Apache 2.0 e pyscf/tools/cubegen.py.
- ORCA: https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html ; https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html
- Chemcraft EULA: https://chemcraftprog.com/eula.html ; cláusula 1.4. Referência funcional, não fonte autorizada.
- IQmol3: https://github.com/nutjunkie/IQmol3 ; revisar LICENSE e submódulos.
- VTK: https://github.com/Kitware/VTK ; PyQtGraph: https://github.com/pyqtgraph/pyqtgraph ; consultar APIs da versão escolhida.
- Referências conceituais para bibliografia futura: Kabsch (alinhamento RMSD), Bader (QTAIM), Johnson et al. (NCI), Becke e Edgecombe (ELF), Henkelman et al. (NEB), Fukui (IRC). Conferir artigos, DOI e convenções antes de documentação científica final.

## 14 — Anexo de algoritmos gráficos e científicos complementares
**Renderização 3D.** Representar átomos como esferas parametrizadas por r = r₀ + R(sinθ cosφ, sinθ sinφ, cosθ); ligações como cilindros orientados pelo vetor unitário u = (rⱼ−rᵢ)/dᵢⱼ. Para ligação bicolor, dividir o cilindro em duas metades com as cores dos átomos. Instanciar malhas ou impostors; usar raios de visualização independentes dos raios covalentes e de van der Waals. Ocultar H, filtrar por seleção e representar interações com linhas tracejadas sem modificar o grafo químico. Usar tabelas de cores e raios com referência/versionamento, editáveis. Gerar poliedros de coordenação por casco convexo dos ligantes identificados, com filtro de distância e tratamento de geometria coplanar.

**Câmera, luz e seleção.** Transformar vértices por p_clip = P V M p_model, dividir por w para coordenadas normalizadas, aplicar viewport. Projeção ortográfica para comparação de medidas e perspectiva opcional. Rotação por quatérnions unitários, atualização q ← normalize(δq ⊗ q), evitando singularidade de Euler; zoom e pan desacoplados de coordenadas moleculares. Iluminação de referência Blinn–Phong: I = kₐIₐ + Σ_l I_l[k_d max(0,n·l) + k_s max(0,n·h)^s], h = normalize(l+v); aplicar espaço linear e conversão sRGB. Antialiasing MSAA/FXAA conforme backend; z-buffer, transparência ordenada ou OIT se suportada. Seleção por buffer de IDs ou interseção raio–esfera: ‖o+td−c‖²=R², escolher menor t positivo; usar ID persistente, não posição na lista. Rótulos projetados em tela, evitar colisão visual; medidas calculadas sempre em coordenadas 3D. Fonte candidata: Avogadro rendering e QtOpenGL; VTK Domains/Chemistry e Rendering; PyMOL para qualidade de imagem; verificar APIs de cada revisão.

**Campos volumétricos.** Para grade com eixos a,b,c, posição r_ijk = r₀+ia+jb+kc. Interpolar trilinearmente dentro de célula por Σ_{u,v,w∈{0,1}} f_{uvw} W_u(x)W_v(y)W_w(z), W₀(t)=1−t e W₁(t)=t. Na aresta entre f₀ e f₁, t=(iso−f₀)/(f₁−f₀); interseção p=p₀+t(p₁−p₀). Marching cubes/FlyingEdges constrói malha, normais a partir de ∇f com tratamento da transformação da grade e casos ambíguos. Testar esfera analítica, sinal de MO, grade não ortogonal, NaN e volume integrado. Exibir escala e legenda com unidades; não atribuir significado químico à cor sem indicar campo. Para superfícies moleculares: diferenciar vdW (união de esferas), SAS (raios expandidos por sonda) e SES (envoltória da sonda); não rotular aproximação de união de esferas como SES. Referências: PyMOL, VTK, Avogadro, IQmol e Molden.

**Funções de base.** GTO cartesiana primitiva χ = N(x−Aₓ)^l(y−Aᵧ)^m(z−A_z)^n exp(−α‖r−A‖²); χ contraída = Σ_p d_p χ_p. Funções esféricas usam harmônicos sólidos e transformação específica do programa; testar s, p, d, f e componentes de spin contra referência. Matrizes e densidades não devem ser transpostas sem verificar a convenção. Gradiente e Hessiana de ρ podem ser avaliados analiticamente por produtos de AO e derivados; diferenças finitas somente com convergência de passo demonstrada. Laplaciano ∇²ρ=tr(Hρ). Não substituir coeficientes faltantes por números sintéticos. PySCF e os leitores de Molden/FCHK são candidatos para essa etapa.

**População e ligação.** Para base AO real, população Mulliken no átomo A = Σ_{μ∈A}(PS)μμ; carga q_A=Z_A−pop_A, com elétrons de caroço/ECP tratados consistentemente. Löwdin usa P′=S^(1/2) P S^(1/2). Mayer (convenção fechada) B_AB=Σ_{μ∈A,ν∈B}(PS)μν(PS)νμ; para camada aberta usar fórmula apropriada e validar. Wiberg em base ortonormal = Σ_{μ∈A,ν∈B}|P′μν|², não confundir com NBO/Wiberg em NAO. Hirshfeld w_A(r)=ρ_A^0(r)/Σ_Bρ_B^0(r), q_A=Z_A−∫w_Aρ dr. Dipolo em unidades atômicas μ=Σ_A Z_A R_A−∫rρ dr; origem é relevante para sistemas carregados. Usar Multiwfn/PySCF e valores extraídos por cclib para validação cruzada; preservar método de população.

**Topologia e interações.** Em QTAIM classificar pontos críticos não degenerados (3,−3), (3,−1), (3,+1), (3,+3) por assinatura da Hessiana; integrar trajetórias do gradiente e usar bacias de fluxo zero. Para ELF em camada fechada, τ=½Σ_i n_i|∇ψ_i|², τ_W=|∇ρ|²/(8ρ), τ_TF=(3/10)(3π²)^(2/3)ρ^(5/3); ELF=1/[1+((τ−τ_W)/τ_TF)²]. LOL na convenção correspondente = 1/[1+τ/τ_TF]. Extensões spin-polarizadas, correntes, densidades baixas e IGMH exigem manual e testes da versão escolhida. IGMH: decompor ρ em parcelas atômicas de Hirshfeld, computar diferença entre soma das normas dos gradientes e norma da soma, separar contribuição inter/intrafragmento segundo definição publicada. Não implementar por uma fórmula genérica de NCI. Contrato: dados WFN/WFX ou densidades/AO suficientes, fragmentos e unidades explícitos, importar malhas/pontos de ferramentas autorizadas. Referência https://www.umsyar.com/multiwfn/overview.html e Critic2.

**Mecanismos e dinâmica.** IRC segue, idealmente, dQ/ds=−∇_Q E/‖∇_Q E‖ em coordenadas ponderadas por massa, iniciando em direções opostas a partir do TS. Exibir s fornecido pelo motor ou comprimento cumulativo claramente definido; não misturar passos forward/backward nem energia e Gibbs de frames sem frequências. NEB: força efetiva Fᵢ=−∇Eᵢ|⊥+F_spring|∥, com tangente e variante (climbing image) registradas; visualizar imagens reais, não calcular caminho por spline. SCAN relaxado/constrangido: coordenada medida vs energia; marcar convergência. Em MD, velocidade v≈(r(t+Δt)−r(t−Δt))/(2Δt) somente se tempo e unwrap corretos. RDF: g_AB(r_k)=⟨N_AB(r_k)⟩/(N_A ρ_B ΔV_k), ΔV_k=4π(r_outer³−r_inner³)/3, com autocontagem e volume variáveis tratados. Cristal: G=AᵀA, d²=ΔfᵀGΔf; plano (hkl) normal ∝ A⁻ᵀ(h,k,l)ᵀ, d_hkl=1/‖A⁻ᵀ(h,k,l)ᵀ‖. Usar ASE, pymatgen, MDAnalysis, OVITO e VESTA como referências conforme licença.

**Validação matemática por domínio.** Cada equação acima deve ter unidade de entrada e saída, convenção, pré-condições, caso analítico, caso real e tolerância especificada. Validar sinais e normalização com dados oficiais, e não só concordância visual. Para valores extraídos, tolerância deve refletir arredondamento do arquivo; para grades e integrais registrar erro de discretização. Testes de referência: água (ângulo, modos), molécula diatômica (3N−5), radical (alpha/beta), base d/f (ordenação), complexo metálico (conectividade), cubo analítico (isosuperfície), IRC completo/truncado, conformações degeneradas, célula triclínica, trajetória atravessando PBC. Equações são especificação de implementação, não transcrição das rotinas internas de terceiros. Para algoritmos de bibliotecas, a revisão exata de fonte e suas convenções são a referência operacional.

## 15 — Acervo de fontes para auditoria e implementação
O catálogo abaixo é a versão legível do manifesto. Os caminhos são pontos de partida a confirmar no commit; não foram baixados nem auditados integralmente. O Codex deve construir uma ficha por fonte com módulos escolhidos, funções/classes reais, fórmulas e convenções efetivamente usadas, testes de origem, alterações, dependências transitivas, licença e justificativa de inclusão. Não copiar todo o código de todos os programas para a aplicação. Criar inventário de rastreabilidade REQ → algoritmo → fonte/commit → adaptador → teste → status. Usar o ReLibQC como índice de descoberta, e não como dependência obrigatória.

**1 · cclib** — Leitores, unidades, atributos e regressões. Biblioteca. Licença: BSD-3-Clause confirmada.

Origem: https://github.com/cclib/cclib.git. Inspecionar: cclib/parser; cclib/io; cclib/method.

**1 · cclib-data** — Corpus de outputs; não redistribuir automaticamente. Fixtures somente após revisão. Licença: Licenças dos dados a verificar.

Origem: https://github.com/cclib/cclib-data.git. Inspecionar: pastas por motor.

**1 · AvogadroLibs** — Percepção, geometria, OpenGL e edição. Candidato a renderer/editor. Licença: BSD-3-Clause confirmada.

Origem: https://github.com/OpenChemistry/avogadrolibs.git. Inspecionar: avogadro/core; io; quantumio; rendering; qtplugins.

**1 · VTK** — MoleculeMapper, volumes e isosuperfícies. Candidato a renderer. Licença: BSD-3-Clause a verificar no commit.

Origem: https://github.com/Kitware/VTK.git. Inspecionar: Domains/Chemistry; Rendering; Filters.

**1 · PySCF** — Avaliação de AO e densidade; validar convenções. Biblioteca opcional. Licença: Apache-2.0 confirmada.

Origem: https://github.com/pyscf/pyscf.git. Inspecionar: pyscf/tools/cubegen.py; gto; dft.

**1 · PyQtGraph** — Gráficos, espectros e seleção vinculada. Biblioteca. Licença: MIT a verificar no commit.

Origem: https://github.com/pyqtgraph/pyqtgraph.git. Inspecionar: pyqtgraph/graphicsItems.

**2 · ASE** — Trajetórias, células, formatos. Biblioteca após revisão. Licença: LGPL a verificar no commit.

Origem: https://gitlab.com/ase/ase.git. Inspecionar: ase/io; ase/geometry.

**2 · RDKit** — Quimioinformática, fragmentos e valência. Biblioteca opcional. Licença: BSD a verificar no commit.

Origem: https://github.com/rdkit/rdkit.git. Inspecionar: Code/GraphMol.

**2 · PyMOL** — Iluminação, estilos e publicação. Referência ou módulo após revisão. Licença: Licença BSD-like a verificar.

Origem: https://github.com/schrodinger/pymol-open-source.git. Inspecionar: layer0–layer5; modules.

**2 · pymatgen** — Cristais e simetria. Biblioteca. Licença: MIT a verificar.

Origem: https://github.com/materialsproject/pymatgen.git. Inspecionar: src/pymatgen/core; io.

**2 · MDAnalysis** — Trajetórias e análises. Opcional; revisão jurídica. Licença: GPL e exceções a verificar.

Origem: https://github.com/MDAnalysis/mdanalysis.git. Inspecionar: package/MDAnalysis/analysis; coordinates.

**2 · OpenBabel** — Conversão e conectividade. Conversor separado após revisão. Licença: GPL a verificar.

Origem: https://github.com/openbabel/openbabel.git. Inspecionar: src/formats.

**3 · IQmol3** — Orbitais, animação e UI. Estudo ou integração após revisão. Licença: Verificar LICENSE e submódulos.

Origem: https://github.com/nutjunkie/IQmol3.git. Inspecionar: src; submódulos.

**3 · Critic2** — Topologia eletrônica. Ferramenta externa opcional. Licença: GPL-3.0 a verificar.

Origem: https://github.com/aoterodelaroza/critic2.git. Inspecionar: src.

**3 · Jmol** — Simetria, cristalografia, scripts. Estudo de código. Licença: Verificar versão e licença.

Origem: https://sourceforge.net/projects/jmol/. Inspecionar: https://sourceforge.net/projects/jmol/.

**3 · Gabedit** — Espectros, pós-processamento. Estudo de código. Licença: Verificar licença e módulos.

Origem: https://sourceforge.net/projects/gabedit/. Inspecionar: https://sourceforge.net/projects/gabedit/.

**3 · Multiwfn** — QTAIM, NCI, IGMH, ELF, LOL. Integração externa autorizada. Licença: Verificar termos de uso/distribuição.

Origem: https://www.umsyar.com/multiwfn/. Inspecionar: https://www.umsyar.com/multiwfn/.

**3 · OVITO** — Grandes sistemas e análise atomística. Referência/API autorizada. Licença: Verificar licença Basic/Pro/API.

Origem: https://docs.ovito.org/python/. Inspecionar: https://docs.ovito.org/python/.

**3 · ReLibQC catalog** — Localizar bibliotecas de química quântica reutilizáveis. Índice de descoberta, não dependência. Licença: Catálogo; conferir termos de cada biblioteca.

Origem: https://github.com/ReLibQC/catalog.git. Inspecionar: README e categorias do catálogo.

**4 · Chemcraft** — Fluidez, layout, medidas, estilo e pós-processamento; não descompilar. Referência de comportamento. Licença: Proprietário; EULA §1.4.

Origem: https://chemcraftprog.com/eula.html. Inspecionar: https://chemcraftprog.com/eula.html.

**4 · GaussView** — Editor, inputs e análise. Referência funcional. Licença: Proprietário.

Origem: https://gaussian.com/gaussview6/. Inspecionar: https://gaussian.com/gaussview6/.

**4 · Molden** — Funções de base e orbitais. Referência de formato e comportamento. Licença: Código disponível com restrições; revisar.

Origem: https://www.theochem.ru.nl/molden/. Inspecionar: https://www.theochem.ru.nl/molden/.

**4 · VMD** — Trajetórias e visualização. Referência funcional. Licença: Termos de licença próprios.

Origem: https://www.ks.uiuc.edu/Research/vmd/. Inspecionar: https://www.ks.uiuc.edu/Research/vmd/.

**4 · VESTA** — Poliedros e cristalografia. Referência funcional. Licença: Termos de licença próprios.

Origem: https://jp-minerals.org/vesta/en/. Inspecionar: https://jp-minerals.org/vesta/en/.

Referências adicionais: https://avogadro.cc/api/ ; https://avogadro.cc/develop/rendering.html ; https://avogadro.cc/docs/display-types/ ; https://docs.vtk.org/en/latest/ ; https://github.com/cclib/cclib/blob/master/cclib/parser/data.py ; https://www.umsyar.com/multiwfn/overview.html .

## 16 — Mapa mestre de execução e manutenção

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

