# LQCViw

O LQCViw é um aplicativo de desktop para visualizar estruturas moleculares e analisar resultados de química computacional. A versão de desenvolvimento 0.1.0.dev11 instala uma interface Qt com cena VTK e uma CLI local. Consulte a [cobertura por programa e operação](docs/COVERAGE.md) para escolher um caso de uso que já foi testado.

Ao abrir um cálculo, a aba **Cálculo** reúne as análises disponíveis. Clique em uma transição para abrir o modo. A busca do projeto alcança propriedades individuais. Durante uma trajetória, os controles de reprodução ficam sob a cena. Em estruturas com um sítio polar compartilhado, **Pontes** abre a medida angular e a exportação dos dois braços.

Abra **Editor → Construção molecular** para desenhar átomos e ligações na cena 3D, mover fragmentos e exportar a estrutura. Abra um Molden para consultar ocupações e projetar a DOS nos átomos selecionados. **Visualizador → Fixar quadro em segundo visualizador** mantém uma segunda cena enquanto você navega na trajetória. Use **Analisar cálculo → Ligações e ordens** para conferir o índice de Mayer de um par, suas coordenadas e a origem. Nos cristais, o mesmo menu abre a célula, os planos de Miller e a distribuição radial. Expanda uma geometria, frequência, energia ou orbital na árvore para abrir a análise. O painel inferior mantém as curvas e os modos vinculados ao cálculo. [Relatório e captura da versão 0.1.0.dev11](docs/MELHORIAS-0.1.0.dev11.md)

## Instalar no Ubuntu 24.04 x86_64

Extraia o ZIP desta revisão ou clone o repositório. Execute os comandos na raiz, dentro de uma sessão gráfica. O instalador verifica os hashes da wheel do LQCViw e das dependências de Python 3.12 e cria um ambiente virtual novo.

```sh
sudo apt-get install xwayland python3.12-venv libgl1 libopengl0 libegl1 libgl1-mesa-dri libxcb-cursor0 libxcb-shape0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-xinerama0 libxkbcommon-x11-0 libglib2.0-0t64 libdbus-1-3 fonts-dejavu-core
bash packaging/instalar-ubuntu.sh "$PWD/.venv-lqcviw"
.venv-lqcviw/bin/lqcviw starter/examples/water.xyz
```

No kit baixável, extraia em uma pasta própria, execute `bash instalar.sh` e abra com `bash abrir.sh`. A inicialização seleciona XCB em X11 e em Wayland com XWayland. O menu **Ajuda → Diagnóstico gráfico** identifica a janela e o driver em uso.

Clique em dois átomos da água para medir a ligação, em três para o ângulo e em quatro para a torção. Na barra de menus, **Análise** reúne espectros IR, Raman e UV-vis, modos vibracionais, perfil de energias e isosuperfícies de arquivos CUBE. **Arquivos** permite salvar a imagem ou as coordenadas. Os valores dependem das propriedades presentes no arquivo aberto.

Para abrir uma execução de um arquivo Gaussian/ORCA concatenado, use **Arquivos → Abrir execução Gaussian/ORCA** e informe o índice a partir de 1. Projetos salvos preservam essa seleção.

A CLI imprime valores, unidades, origem e estado da execução em JSON. As opções de exportação gravam um arquivo novo.

```sh
.venv-lqcviw/bin/lqcviw-cli starter/examples/water.xyz --perceive-bonds 0
.venv-lqcviw/bin/lqcviw-cli arquivo.log --job 2 --charges mulliken
.venv-lqcviw/bin/lqcviw-cli estrutura.molden --molden-orbital 5 --spin alpha --output orbital5.cube
.venv-lqcviw/bin/lqcviw-cli estrutura.molden --molden-density --grid-points 96 --output densidade.cube
.venv-lqcviw/bin/lqcviw-cli densidade.cube --density-integral
.venv-lqcviw/bin/lqcviw-cli cristal.cif --hkl 1 1 1
.venv-lqcviw/bin/lqcviw-cli dinamica.extxyz --rdf C O 3.0 --bins 60
.venv-lqcviw/bin/lqcviw-cli orbital5.cube --cube-iso 0.03 --output orbital5.vtp
```

O primeiro comando usa o exemplo incluído. Os outros requerem arquivos locais compatíveis. O campo de um orbital contém amplitudes. A opção `--nci-density` requer um CUBE de **densidade eletrônica** em e/bohr³. A CLI documenta as demais opções em `--help`.

## Documentação e desenvolvimento

- [Índice de engenharia](docs/INDICE_ENGENHARIA.md) para localizar equações, fontes, módulos e testes.
- [Mapa por ID](docs/MAPA_MODULOS.json), [roteiro F0–F6](docs/MAPA_EXECUCAO.md) e [estado atual](docs/ESTADO_PROJETO.json).
- [Especificação de trabalho](docs/ESPECIFICACAO.md), [edição Word](docs/LQCViw_Especificacao_Tecnica.docx) e [referência visual](assets/interface_referencia.png).
- [Validação e reprodução](docs/VALIDACAO.md), [decisão VTK/Avogadro](docs/decisions/0001-renderizador.md), [SBOM](packaging/sbom.cdx.json) e [avisos de terceiros](THIRD_PARTY_NOTICES).
- [Manifesto das fontes](docs/MANIFESTO_FONTES.json) e [revisões verificadas](vendor/source-lock.json) e [auditoria por componente](docs/AUDITORIA_FONTES.md).
- [Código Python](starter/lqcviw), [testes por ID](starter/tests), [distribuição](packaging/wheels) e [instruções para contribuições](AGENTS.md).

Para desenvolvimento, faça uma cópia Git com os submódulos e instale os extras da suíte. O ZIP do GitHub inclui o código da aplicação e a distribuição. O Git armazena os dois submódulos por referência, por isso a reprodução dos testes de corpus usa um clone.

```sh
git submodule update --init --depth 1
python3 -m venv .venv
.venv/bin/python -m pip install -e './starter[test,science,gui]'
sudo apt-get install xvfb xauth
OMP_NUM_THREADS=1 xvfb-run -a .venv/bin/python -m pytest -q starter/tests
```

`python tools/acquire_sources.py --tier 1 --execute` materializa as seis fontes prioritárias em `vendor/` e verifica os hashes de licença. `--name CREST --name RDKit --name ASE --execute` faz a mesma operação para os três acervos especializados fixados. Os checkouts adicionais ficam locais e podem ser reconstruídos pelo lock. [Detalhes de uso e licença](THIRD_PARTY_NOTICES)
