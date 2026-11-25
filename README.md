# LQCViw

Projeto do Laboratório de Química Computacional (LQC) para visualizar, editar e analisar resultados de química computacional. A base de engenharia reúne a especificação v0.1, o protótipo experimental e o roteiro de desenvolvimento F0–F6.

## Documentação e código

- [AGENTS.md](AGENTS.md) e [checkpoint do projeto](docs/ESTADO_PROJETO.json) orientam a retomada.
- [Índice de engenharia](docs/INDICE_ENGENHARIA.md) liga as fases e os 21 módulos às seções científicas, ao código, aos testes iniciais e às fontes candidatas. [Mapa de execução](docs/MAPA_EXECUCAO.md) e [mapa de módulos](docs/MAPA_MODULOS.json) são as referências de arquitetura.
- [Especificação Markdown](docs/ESPECIFICACAO.md) é o documento de trabalho. [Especificação Word](docs/LQCViw_Especificacao_Tecnica.docx) é a versão de leitura. A [referência visual](assets/interface_referencia.png) contém o nome provisório e dados ilustrativos.
- [Protocolo e evidências de validação](docs/VALIDACAO.md) registram os testes e o alcance do protótipo.
- [Manifesto de fontes](docs/MANIFESTO_FONTES.json) cataloga candidatos, referências e licenças a revisar.
- [starter/](starter/) contém o [projeto Python](starter/pyproject.toml), o [núcleo](starter/lqcviw/core.py), a [GUI experimental](starter/lqcviw/gui.py), o [exemplo XYZ](starter/examples/water.xyz) e os [testes iniciais](starter/tests/test_core.py).

## Executar o starter

A plataforma-alvo inicial é Ubuntu 24.04 x86_64. Consulte o [ambiente efetivamente testado](docs/VALIDACAO.md#verificação-da-organização-do-repositório).

```sh
cd starter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
python -m lqcviw examples/water.xyz
```

Para experimentar o leitor cclib ou a GUI em um ambiente gráfico apropriado, instale os extras opcionais.

```sh
python -m pip install -e '.[science,gui]'
python -m lqcviw.gui examples/water.xyz
```

## Consultar o acervo de fontes

O [lock de fontes](vendor/source-lock.json) fixa cclib v1.8.1 e PyQtGraph 0.14.0 em submódulos em `vendor/`. Para baixar as revisões exatas, execute da raiz.

```sh
git submodule update --init --depth 1
```

Da raiz, execute `python tools/acquire_sources.py --list --tier 3` para listar os candidatos Git do manifesto sem acesso à rede. Na fase F0, após revisar o manifesto, o [script de aquisição](tools/acquire_sources.py) aceita `--tier 1 --execute` e pode reutilizar revisões com `--lock vendor/source-lock.json`. As licenças principais dos dois acervos foram verificadas nas revisões fixadas. A auditoria F0 ainda cobre componentes, dependências transitivas, corpus e direitos de uso.
