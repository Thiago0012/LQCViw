# LQCViw 0.1.0.dev7 para Ubuntu 24.04

## Inspecionar uma ligação

Abra um cálculo e escolha **Analisar cálculo → Ligações e ordens**. Cada linha mostra os dois identificadores atômicos, a distância em Å e a grandeza disponível para o quadro. Clique em uma linha para localizar os átomos e a medida na cena. O CSV preserva arquivo, quadro e origem. A figura mostra um output público do divinilbenzeno em ORCA.

![Janela do LQCViw com o par C11–C15 selecionado no output ORCA, a distância na cena e o índice de Mayer na tabela.](img/interface-0.1.0.dev7.png)

| Fonte escolhida no painel | Interpretação e condições |
|---|---|
| Tabela MDL V2000 | O leitor preserva a conectividade explícita, inclusive o código de aromaticidade. A tabela identifica a ordem aromática. A cena convencional desenha um cilindro para esse caso. |
| Índices de Mayer do ORCA | O leitor confere coordenadas cartesianas, sequência de elementos, identificadores e término da tabela. A associação requer um quadro identificável de forma única. Um índice é adimensional e depende da análise eletrônica. A tabela só contém os pares impressos acima do limite do output. A prévia tracejada mostra esses pares. |
| Pares por distância | A busca espacial consulta os raios covalentes publicados por Cordero e colaboradores. Por padrão aceita 0,3 Å < d ≤ 1,20 (r₁ + r₂). Selecionar dois átomos e usar **Intervalo por par** substitui esse critério para o par de elementos nos quadros daquele documento aberto. **Restaurar raios** reverte a escolha. A exportação registra os intervalos. |
| Valência atribuída | RDKit recebe a geometria, a conectividade aproximada e a carga total informada. A atribuição requer molécula isolada de camada fechada com H explícitos e elementos suportados. O acabamento de ligações múltiplas da prévia usa a ordem atribuída no quadro. Metais estão fora do domínio deste método. |

No output público `ORCA/basicORCA5.0/water_mp2.out`, as duas entradas O–H são 0,9549. Em `dvb_sp.out`, a janela exibiu 21 pares acima de 0,1. O par C11–C15 tem índice 1,9013 e distância de 1,34423 Å. A análise externa por RDKit foi comparada ao CO₂ com duas ligações duplas. No material privado do LQC, a janela localizou um par com alumínio no quadro com tabela verificada. Os dados do laboratório ficaram no ambiente de ensaio.

## Materiais, espectros e navegação

- **Cristalografia** desenha as 12 arestas da célula e uma seção da família de planos de Miller. Usa a célula do quadro atual, informa a, b, c, α, β, γ, volume e d(hkl). A geometria satisfaz hu + kv + lw = n em coordenadas fracionárias. A distância resulta do inverso da norma do vetor recíproco, sem fator 2π.
- **Distribuição radial** calcula a média de g_AB(r) em todos os quadros com a normalização de cada caixa. Exige periodicidade tridimensional ortorrômbica, espécies presentes e raio até metade da menor aresta. A janela permanece responsiva pelo uso do trabalhador Qt. O cancelamento é consultado entre quadros. O CSV preserva as espécies, o corte e a discretização.
- **IR por Hessiana ORCA** usa as intensidades em km/mol somente após verificar frequências e direções dos modos. O teste público da água confirmou 55,4767, 4,6148 e 26,1717 km/mol. A seleção de um pico aciona o modo correspondente.
- **Analisar cálculo** reúne operações conforme o documento aberto. Menus temáticos, ícones de resultado, menu de contexto da árvore e colunas ajustadas ao conteúdo ajudam a localizar e consultar informações. Um clique na propriedade revela o valor integral e a origem. Seis atalhos científicos podem ser alterados em **Ferramentas → Atalhos de teclado**.
- **Visualizador → Acabamento da cena** oferece estrutura analítica, volume molecular e traçado de ligações. A primeira configuração usa luz de estúdio e fundo branco. As preferências anteriores continuam válidas. **Orientar pelo plano médio** calcula o plano de mínimos quadrados e preserva as coordenadas do arquivo.

## Auditoria das operações da janela

A tabela diferencia os fluxos exercitados e os controles inspecionados no código. Os testes por ID e o corpus estão em [VALIDACAO.md](VALIDACAO.md) e [COVERAGE.md](COVERAGE.md).

| Entrada ou controle | Implementação, evidência e limite |
|---|---|
| Arquivos e projeto | Abertura em trabalhador Qt, seleção de execução Gaussian/ORCA, massas para Hessiana e número de imagens ASE. A janela mantém vários arquivos na árvore. O JSON de projeto salva um arquivo, os parâmetros do leitor e um quadro. Os testes A07 cobrem portabilidade e reabertura. |
| Editor e seleção | Edição cartesiana cria cópia, com desfazer/refazer e exportação XYZ. G03 cobre a invalidação de propriedades da geometria original. Fragmentos, simetria, restrições e criação completa de entradas permanecem abertos. |
| Barra, cena e janelas | Abrir, salvar projeto, medir distância/ângulo, enquadrar, superfície, orbitais, espectros, trajetória e aparência encaminham para operações do núcleo. G02 exercita seleção, medidas, renderização, exportação e alternância de resultados. Os três painéis Qt podem ser redimensionados, ocultados e destacados. A configuração manual de cada atalho e cada permutação do layout requer ensaio de ergonomia. |
| Estrutura e comparação | Medidas com 2–4 átomos, ajuste de Kabsch, RMSD e comparação com outro arquivo ou quadro. Candidatos de ligação de hidrogênio usam critérios geométricos e H explícito. A atribuição eletrônica de ordem fica identificada por origem em Ligações. |
| Otimização, trajetória e mecanismos | Os gráficos de energia, convergência, SCAN e IRC usam mapas de pontos para quadros. A reprodução atualiza a seleção. Duas séries podem ser comparadas. Pontos sem geometria preservam sua energia. NEB distingue imagem e TS refinado. Persistem as limitações de auxiliares descritas na dev6. |
| Vibrações, espectros e termoquímica | Modos, vetores, intensidade de IR, atividade Raman, UV-vis, gráficos e sincronização com a cena. A janela também calcula a contribuição vibracional harmônica a uma temperatura explícita. Perfis relativos exigem compatibilidade dos cálculos e revisão das condições pelo pesquisador. Raman de HESS, RMN e ECD aguardam validação própria. |
| Estrutura eletrônica | Diagramas α/β, cargas, orbitais Molden, densidade total, densidade de spin, potencial de todos os elétrons e isosuperfícies CUBE. Q07 e G02 cobrem geração por processo externo e reabertura de campo. ECP e potencial periódico permanecem pendentes. |
| Interações e topologia | Amostras NCI exportáveis a partir de densidade declarada, índices de Mayer por geometria e valência RDKit. QTAIM, ELF, LOL, IGMH e análise geral de aromaticidade continuam pendentes. |
| Materiais e dinâmica | CIF, POSCAR e EXTXYZ acessam célula, plano e RDF na janela. Em SiC da COD 1010995, d(111) = 2,510319 Å e a classe de maior g_CSi está centrada em 1,85 Å com intervalos de 0,1 Å. Supercélulas, poliedros, LAMMPS e RDF triclínica requerem desenvolvimento. |
| Ferramentas, ajuda e exportações | Diagnóstico gráfico, instrução de medida, preferências e exportações por resultado (XYZ, PNG, tabelas e gráficos). A CLI conserva integrais de densidade, MSD desembrulhado, conversão externa formchk e exportação de malha VTP. O acesso a essas últimas operações pela janela continua pendente. |

## Evidência e limites

A suíte da árvore de fontes passou nos 82 testes no Ubuntu 24.04.5 com Qt, VTK, XCB e Xvfb. Os cinco testes adicionais cobrem o intervalo por par, associação e rejeição de tabelas de Mayer, a interação e exportação na janela, seção em célula oblíqua e a troca de célula durante a trajetória. Os dados periódicos de referência vêm do CIF público de SiC. A seleção física no notebook e a avaliação do acabamento da dev7 ficam a cargo do laboratório. O LQC confirmou a instalação e o uso da dev6 com cálculos reais.

As referências operacionais do Chemcraft foram seu manual de identificação de ligações e a documentação do ajuste por pares. A implementação usa os dados do próprio cálculo e bibliotecas documentadas na [matriz de fontes](MATRIZ_FONTES.md). As licenças distribuídas com as builds 132 e 816bt, §§1.4–1.6, reservam a engenharia reversa e a incorporação em outros produtos a condições específicas. A consulta à build 816bt usou o ZIP homônimo da distribuição oficial porque o anexo excedeu 32 MiB. [Manual de edição](https://www.chemcraftprog.com/help/editmenu.html) · [Informações básicas](https://www.chemcraftprog.com/help/ccbasicinfo.html) · [Distribuição do fabricante](https://www.chemcraftprog.com/download.html)
