# LQCViw 0.1.0.dev6 — Mecanismos e trajetórias

Abra um IRC, SCAN, NEB ou XYZ de trajetória e acesse **Análise → Mecanismos e trajetórias**. Em IRC e trajetórias XYZ de até 50 mil quadros, o painel abre junto com o arquivo. Clique num ponto azul para abrir a geometria. Pontos cinza representam resultados sem estrutura associada, e o losango identifica o TS impresso. Durante a reprodução, o marcador acompanha o quadro exibido.

![Ponto selecionado em um SCAN público com a estrutura e a medida sincronizadas](img/interface-0.1.0.dev6.png)

## Fluxos disponíveis

| Ferramenta | Uso e interpretação |
|---|---|
| IRC ORCA | O painel lê energia eletrônica absoluta, relativa, gradiente máximo, RMS e parâmetros monitorados do `IRC PATH SUMMARY`. Registra o TS e o estado de convergência impresso por ramo. Energias relativas usam os valores impressos quando disponíveis. |
| Geometrias auxiliares | O leitor procura arquivos Full, F e B declarados no próprio output, no mesmo diretório. A associação exige ordem atômica, identificador nos comentários e concordância de toda a sequência de energia. Também confere o TS ou quadros sobrepostos verificáveis e distâncias monitoradas compatíveis. Ao faltar uma estrutura, o ponto continua consultável no gráfico e a exportação de XYZ desse ponto fica desabilitada. |
| IRC Gaussian | Cada ponto geométrico depende da aceitação do corretor. Quando a execução termina com erro, o painel exibe a causa identificada e os contadores de pontos aceitos e avaliações de SCF. **Unir ramos IRC Gaussian…** verifica TS, ordem atômica, energia, carga, multiplicidade, método e base em ambos os arquivos. O pesquisador confirma o mesmo protocolo, meio, dispersão e tratamento do caroço. |
| SCAN e NEB | O painel reutiliza as geometrias verificadas do SCAN Gaussian e a banda ASE. No ORCA NEB, a energia de cada imagem está acessível e a cena abre as estruturas identificadas no output. O TS refinado do NEB-TS permanece acessível no painel de energias/termoquímica. |
| Trajetórias | Use Anterior, Próximo e Reproduzir. A velocidade é em quadros por segundo. A reprodução percorre os pontos com geometria na ordem do caminho. Em XYZ isolado, a energia do comentário de ORCA é mostrada com unidade não indicada. Na ausência de energia anotada, o primeiro gráfico apresenta comprimento cartesiano acumulado em Å. |
| Medidas e ligações | Selecione dois, três ou quatro átomos e use **Medir seleção** para acompanhar distância, ângulo ou diedro. Com dois átomos, **Acompanhar ligação…** permite escolher um limiar de distância e registra cruzamentos entre quadros adjacentes verificados. A análise é geométrica e depende do limiar informado. |
| Comparação e exportação | **Comparar perfis de mecanismos…** abre duas curvas de energia eletrônica relativa. Cada caminho usa a primeira energia disponível como zero e ordenação normalizada dos pontos. Essa comparação descreve os perfis individuais. Para perfis termoquímicos, use **Comparar energias de cálculos…** com dados e metadados compatíveis. O painel exporta CSV, SVG, PNG e geometrias XYZ verificadas. |

## Ensaios

Em uma junção pública de dois IRC Gaussian do ARC, a transferência pela árvore e pelo gráfico foi validada com 101 pontos em ordem Reverse → TS → Forward. A suíte também simula um resumo ORCA com arquivos acompanhantes completos e separados, rejeitando arquivos com energia ou geometria incompatível. Uma regressão com cliques reais da janela Qt verifica o percurso e a correspondência entre cursor, estrutura e medidas. Um SCAN do cclib é a fonte da imagem desta distribuição.

Os seis arquivos do corpus privado foram exercitados na nuvem. O perfil ORCA foi conferido com a tabela impressa, as duas trajetórias tiveram o gráfico ligado à seleção e reprodução, as duas otimizações com análise vibracional animaram no quadro associado e o IRC Gaussian interrompido recebeu o diagnóstico. Os dados do laboratório permanecem de uso local.

A suíte focada aprovou **29 testes**. A suíte completa aprovou **76 testes** com a wheel instalada em Ubuntu 24.04.5, display virtual e Mesa llvmpipe. Os 71 testes da dev5 permanecem cobertos. A resposta observada em hardware físico é da dev5 e está registrada no estado do projeto.

A próxima ampliação depende de mais outputs e trajetórias auxiliares ORCA reais, perfis estruturais comparáveis entre diferentes orientações do TS e cobertura maior de comparação termoquímica. [Validação](VALIDACAO.md) · [Cobertura](COVERAGE.md) · [Matriz de fontes e ciclos](MATRIZ_FONTES.md)
