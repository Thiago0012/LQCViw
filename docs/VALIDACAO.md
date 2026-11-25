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
