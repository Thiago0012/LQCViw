# Cobertura científica da versão 0.1.0.dev1

## O que abrir e o que conferir

| Programa ou formato | Evidência nesta revisão | Alcance e limitações |
|---|---|---|
| Gaussian 09 | 13 energias e coordenada de um SCAN otimizado de divinilbenzeno | A primeira e a última energia reproduzem o resumo do Gaussian dentro de 10⁻⁶ Eh. IRC bidirecional e pareamento de etapas distintas seguem abertos. |
| Gaussian 16 | Água MP2 do submódulo e `Gaussian16/water.log` do corpus externo | Geometria, energias e frequências. Etapas internas Link1 são sinalizadas. Execuções independentes concatenadas são recusadas para evitar atribuição cruzada. |
| ORCA 4.2 e 5.0 | Outputs de água MP2 de duas coleções | Última energia MP2 conferida com `FINAL SINGLE POINT ENERGY`. Outros métodos e arquivos auxiliares precisam de referências por versão. |
| xTB 6.7.1 (pré-lançamento) | Estrutura final XYZ de 21 átomos e energia total no output | O leitor exige estrutura final em XYZ. Arquivos de controle e todas as variantes de trajetória permanecem fora da matriz validada. |
| CREST 3.0.2 | Execução CREGEN, 50 confôrmeros de 12 átomos, comparados à tabela `crest.energies` | Energias absolutas por quadro e perfil relativo em kcal/mol. A aprovação não se estende a todos os protocolos CREST, pesos entrópicos ou docking. |
| XYZ, multi-XYZ, MOL/SDF V2000 | Geometrias, elementos, quadros e tabela de ligação | A ordem e a composição devem permanecer constantes. Aceita uma molécula por SDF. Conserva ordens explícitas. A inferência RDKit pela CLI requer hidrogênios explícitos, carga conhecida, camada fechada e elementos cobertos. |
| Molden 5.7 | Coeficientes da água MP2 restrita e canal beta do divinilbenzeno irrestrito | Geração de CUBE com PySCF, índice por spin e verificação CᵀSC. Valida os casos testados. Convenções de outros emissores, bases e ECPs precisam de comparação independente. |
| Gaussian CUBE | CUBE real de CO, malha VTK e teste analítico em grade oblíqua | Um campo escalar por arquivo. Os cubos multi-orbitais requerem extensão do leitor. Para NCI, o usuário informa que a grandeza é densidade em e/bohr³. |
| VASP POSCAR/CONTCAR | Célula com espécies explícitas, teste de coordenadas fracionárias e d(hkl) | Um conjunto de coordenadas por registro. Simetria cristalina, CIF, PBC de ligações e refinamento ainda exigem implementação e corpus. |

## Evidência por ID

Cada ID tem implementação parcial e um arquivo de teste executável. O mapa estruturado lista caminhos existentes, alvos futuros, módulos dependentes e critérios integrais. A evidência abaixo delimita a parte que pode ser usada hoje. [Mapa de módulos](MAPA_MODULOS.json) · [Testes](../starter/tests)

| ID | Operação implementada e verificada | Parte aberta para o aceite |
|---|---|---|
| INF01 | Oito revisões de fontes, conferência dos arquivos de licença, SBOM das wheels e decisão de backend | Licenças internas dos binários, direitos dos dados e licença do LQC |
| INF02 | Identidade por registro e por átomo, coordenadas finitas, unidades e origem por propriedade importada | Contratos de eventos completos e IDs persistentes entre sessões |
| G01 | Leitura XYZ, busca por árvore espacial, picking, distância, ângulo e diedro | Sistemas não convencionais, ligações periódicas e limites sob carga no hardware-alvo |
| G02 | Quatro estilos, câmera, seleção Qt/VTK, LOD a partir de 5.000 átomos, PNG real | Rótulos avançados, interação sob diferentes GPUs e densidades de tela |
| Q01 | cclib por adaptador, xTB e CREST por leitores locais, metadados e valores ausentes | Separação completa por job, mais versões e recuperação de arquivos truncados |
| Q02 | Séries de critérios e limiares de otimização, perfil SCF e estados presentes no output | Dock por critério, convenções e vínculo com cada etapa em todos os motores |
| G03 | Edição cartesiana, desfazer/refazer uma edição, invalidação de resultados derivados e exportação XYZ | Construtor por fragmentos, histórico completo e escritores de inputs |
| Q03 | Amostragem de modo cartesiano com amplitude visual e animação na GUI | Hessiana externa, projeção e associação segura a geometria em jobs compostos |
| Q04 | Comprimento cartesiano por quadro, variáveis e energias de SCAN Gaussian, gráfico por ponto | Leitura e montagem completa de IRC e NEB, alinhamento e coordenada de reação física |
| Q05 | Energia relativa em kcal/mol e propriedades termoquímicas fornecidas pelo parser | Reconstrução RRHO/quase-RRHO e perfis entre cálculos com convenções comuns |
| Q06 | Leitura de ensemble CREST, energias/pesos de Boltzmann e RMSD por Kabsch | Clustering com permutação de átomos, degenerescência e docking |
| Q07 | Molden → orbital alfa/beta → CUBE, isosuperfície VTK e exportação VTP | Integração de densidade por elétrons, equivalência AO em mais bases e formatos |
| Q08 | Perfil IR com largura explícita e alargamento gaussiano normalizado | Espectros Raman, UV-vis e demais técnicas com referências independentes |
| A01 | Extração de cargas por esquema presente no output | Mayer/Wiberg e comparação quantitativa entre esquemas |
| A02 | Amostragem NCI por gradiente reduzido e sinal de λ₂ em grade, conferida com função analítica | QTAIM, ELF, LOL, IGMH, comparação NCI em corpus e convergência de grade |
| A03 | MSD em Å² relativo ao quadro inicial de uma trajetória já desembrulhada | Difusão com médias por origem temporal, RDF, VACF e trajetórias periódicas |
| A04 | Célula POSCAR e espaçamento de planos hkl pela métrica recíproca | CIF, grupo espacial, expansão de simetria e planos desenhados |
| A05 | Exportação de PNG, CSV de coordenadas, XYZ e VTP de superfície | Vídeo, exportação vetorial e requisitos editoriais de resolução |
| A06 | Conversor formchk local com argumentos separados, timeout e saída em área temporária | Executável Gaussian licenciado, fixture de conversão real, NPAD e acesso remoto |
| A07 | Projeto JSON com caminho relativo ao arquivo e quadro escolhido, escrita atômica e reabertura | Projeto com múltiplos cálculos, extensões e workflows |
| INF03 | Wheel, instalação limpa Ubuntu 24.04, CI configurada, benchmarks repetíveis e comparação de fontes | Aceite no notebook do laboratório, grandes arquivos, Windows e versão candidata |

## Portões de aceite

F0 tem revisões prioritárias, decisão de backend e inventário de distribuição. F1 tem interação real e medições em X11 virtual. F2–F5 têm as verificações científicas discriminadas acima. F6 tem distribuição de desenvolvimento instalada em Ubuntu limpo. A liberação como versão candidata requer concluir as validações abertas na matriz, executar no hardware de referência e obter o aceite do LQC. [Estado do projeto](ESTADO_PROJETO.json) · [Protocolo e medições](VALIDACAO.md)
