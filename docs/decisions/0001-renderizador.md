# ADR 0001 · VTK como renderizador primário do desktop

**Decisão de desenvolvimento em 25/11/2026.** A janela Qt usa VTK 9.4.2 para desenhar átomos, ligações e superfícies. O mesmo pipeline fornece os IDs de seleção por hardware, a imagem PNG e os polígonos dos campos CUBE. O Avogadro 2.1.0 serviu como referência gráfica independente. O LQCViw instala um único renderizador molecular.

## Ensaio comparativo

No mesmo display X11 virtual com Mesa, cada backend abriu o mesmo XYZ e exportou dez PNGs de 640 × 480 após uma exportação de aquecimento. O teste verificou resolução e variação de cor. Avogadro usou o cliente Python e a API RPC da aplicação Linux oficial. A medição inclui diferenças de representação padrão, codificação e transporte. Os percentis são interpolados sobre dez amostras.

| Átomos | VTK PNG p95 (ms) | Avogadro PNG p95 (ms) | Rotação VTK detalhada p95 (ms) |
|---:|---:|---:|---:|
| 3, água | 12,70 | 19,93 | 4,36 |
| 1.000, grade de carbono | 22,33 | 42,29 | 8,00 |
| 10.000, grade de carbono | 58,24 | 62,97 | 51,68 |

Com 10.000 átomos, a representação interativa por pontos baixou o p95 de rotação para 25,14 ms. O estilo molecular completo volta ao soltar o mouse. A busca espacial levou cerca de 55 ms nesse ensaio, com 28.599 pares encontrados. Os dados sustentam a escolha para o protótipo instalável. O portão de desempenho do laboratório requer medições de latência de entrada, memória e abertura de arquivos grandes no equipamento-alvo da §11. Os resultados de PNG do Avogadro medem a exportação via RPC e não medem sua rotação interativa.

## Reproduzir

A versão do Avogadro é a 2.1.0 para Linux x86_64, SHA-256 do AppImage `712d6f8e4f4481b6d1305a7ce93c9d1ec90109f5507740efccb2d5ce6e9b2823`. Usar o mesmo display, TMPDIR e ambiente gráfico para ambos. Iniciar `AppRun --rpc-name lqc-benchmark --skip-dialogs --skip-autosave` e disponibilizar o cliente Python `avogadro.connect` no ambiente do benchmark. A preparação e os comandos abaixo devem ser executados na raiz do repositório.

```sh
python benchmarks/grid.py 1000 > /tmp/grid-1000.xyz
python benchmarks/grid.py 10000 > /tmp/grid-10000.xyz
for xyz in starter/examples/water.xyz /tmp/grid-1000.xyz /tmp/grid-10000.xyz; do
    python benchmarks/renderers.py vtk "$xyz"
    python benchmarks/renderers.py avogadro "$xyz"
done
```

O script atual ativa o modo interativo de produção na medição de rotação. A coluna detalhada de 10.000 átomos corresponde ao ensaio antes da ativação desse modo. O lock fixa as revisões consultadas. [Fontes](../../vendor/source-lock.json) · [Avogadro](https://github.com/OpenChemistry/avogadroapp/releases/tag/2.1.0)
