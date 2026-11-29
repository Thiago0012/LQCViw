# LQCViw 0.1.0.dev11 para Ubuntu

Ao abrir o Gaussian público dvb_raman.out, a aba Cálculo oferece acesso direto aos 54 modos, cargas e orbitais. Clique em um ponto do gráfico inicial para abrir o modo e a sua animação, quando houver vetor calculado. Pelo explorador, cada propriedade fornecida pelo leitor abre um registro com valor, unidade declarada e origem. Os controles para percorrer uma trajetória permanecem sob a estrutura enquanto outra análise ocupa a parte inferior.

| Dev10 | Dev11 |
|---|---|
| ![Janela da dev10 com o Gaussian público](img/comparacao-0.1.0.dev10.png) | ![Janela da dev11 com o mesmo cálculo e o gráfico de transições](img/interface-0.1.0.dev11.png) |

As capturas foram obtidas na mesma resolução, abrindo o mesmo arquivo, selecionando Cálculo e enquadrando a estrutura. O gráfico de cargas permite selecionar um átomo, trocar o esquema de população e exportar CSV com proveniência. A seleção na molécula acompanha o gráfico. Rótulos de carga sobre o átomo requerem geometria única. Uma população consolidada em arquivo multietapas permanece no escopo do cálculo.

**Ligações e materiais.** Pontes abre o caminho centro–sítio–centro do quadro, seleciona o trio na cena e permite exportar identificadores, comprimentos dos dois braços e ângulo. A classificação usa a topologia das arestas disponíveis e eletronegatividades de Allen. Foram testados caminhos com Fe, Pt, Al, Na e Si, o controle orgânico de três membros e espécies sem dados de eletronegatividade. O ABP dispõe de 23 classes pareadas calibradas. [Corpus, desvios e limites](MATRIZ_ABP.md)

**Editor e renderização.** Em Construção molecular, selecione três átomos e defina um plano em Simetria. Selecione os átomos ou o fragmento, aplique a reflexão e confira as coordenadas. O plano é fixo no espaço e a edição permite desfazer. A seleção por elemento parte dos átomos marcados. As isosuperfícies ganharam acabamento especular e controle persistente de opacidade.

**Dinâmica.** O leitor de dump LAMMPS acompanha IDs estáveis, imagens, célula triclínica e velocidades quando os metadados de unidade e espécie estão disponíveis. O painel aceita VACF e MSD multi-origem e a integral acumulada de Green–Kubo, com navegação e CSV. O teste usa uma trajetória produzida com o executável LAMMPS. Uma curva acumulada exige investigação do regime difusivo antes de reportar um coeficiente físico.

**Validação.** 117 testes automatizados na nuvem em Ubuntu 24.04 com Qt, VTK e Critic2 local. Os testes incluem arquivos públicos reais, interação Qt, exportação e releitura dos resultados. Os cálculos privados usados para verificação complementar foram mantidos fora da distribuição.

**Pendências.** A classificação polar é uma hipótese contextual para grafos moleculares. Faltam calibrações específicas para Al–O, Si–O e Na–O e validação prospectiva em mais famílias. Cargas consolidadas ainda dependem da associação que o output permite. Permanecem abertos caminhos periódicos por átomos em imagens distintas no novo inspetor, bacias e integrações completas de ELF, LOL e IGMH, e o aceite físico da dev11.
