# LQCViw — pacote de engenharia para Codex
Laboratório de Química Computacional (LQC) · versão de planejamento 0.1 · 25/11/2026

**Comece por `AGENTS.md` e `docs/ESPECIFICACAO.md`.** A imagem `assets/interface_referencia.png` é o conceito visual aprovado; contém o nome antigo, que deve ser substituído por **LQCViw** na implementação. Os dados na imagem são fictícios.

- `docs/ESPECIFICACAO.md`: requisitos, arquitetura, matemática, interface, implementação e validação.
- `docs/MANIFESTO_FONTES.json`: inventário de fontes e licenças; nenhuma dependência foi vendorizada.
- `tools/acquire_sources.py`: aquisição explícita de repositórios, com SHA do commit e hashes de licenças. Não instala nem executa código de terceiros.
- `starter/`: núcleo científico inicial próprio, CLI, exemplo e testes; GUI opcional ainda não validada neste ambiente.
- `docs/VALIDACAO.md`: matriz de testes e resultados efetivamente obtidos.

## Execução inicial (Ubuntu 24.04)
```sh
cd starter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
python -m lqcviw examples/water.xyz
# Leitura cclib e GUI, opcionais, exigem acesso aos pacotes:
python -m pip install -e '.[science,gui]'
python -m lqcviw.gui examples/water.xyz
```
## Aquisição controlada
```sh
# Na raiz do pacote: listar sem acessar rede
python tools/acquire_sources.py --list
# Após revisar o manifesto, adquirir os candidatos principais
python tools/acquire_sources.py --tier 1 --execute
# Reutilizar exatamente os commits de um lock anterior
python tools/acquire_sources.py --tier 1 --execute --lock vendor/source-lock.json
```
O ambiente desta entrega não possui acesso DNS ao GitHub; os códigos externos não estão incluídos. O script é um mecanismo reprodutível de aquisição, não uma autorização para incorporar qualquer código. O LQCViw é um projeto novo, não uma versão do Chemcraft ou GeoCore.

## Mapa de execução e manutenção
- `docs/MAPA_EXECUCAO.md`: arquitetura final, sequência, caminhos e protocolo de correção.
- `docs/MAPA_MODULOS.json`: índice estruturado de 21 IDs para consulta pelo Codex.
- `docs/ESTADO_PROJETO.json`: checkpoint inicial; manter atualizado após cada tarefa.
