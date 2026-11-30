# Arquitetura OpenBot

Plano e configuração do time de agentes do OpenBot: oito agentes (`Orquestrador`, `Arquiteto`, `UX`, `Android`, `iOS`, `Web`, `Backend/Dados` e `QA`) que recebem especificações por GitHub Issues, planejam, implementam e validam tarefas de vários projetos. O plano completo está na change OpenSpec [`estruturar-time-agentes-openbot`](openspec/changes/estruturar-time-agentes-openbot/).

A operação da VPS e da instalação do OpenBot fica num repositório privado de operação, fora deste.

## Pastas

| Pasta | O que guarda |
|---|---|
| [`agentes/`](agentes/) | Instruções de cada agente (`<papel>.md`) e as regras comuns (`_regras-comuns.md`). São a fonte de verdade: o texto daqui é copiado para o agente no OpenBot. |
| [`fluxos/`](fluxos/) | Fluxos do OpenBot exportados (`*.openbot-workflow.json`), sem IDs de conexão. [`fluxos/teste/`](fluxos/teste/) tem fluxos usados só para validar a plataforma. |
| [`modelos/`](modelos/) | [`adr.md`](modelos/adr.md) e [`convencoes-postgresql.md`](modelos/convencoes-postgresql.md). |
| [`modelos/repo-projeto/`](modelos/repo-projeto/) | O que todo repositório de projeto recebe: modelos de issue, rótulos (`labels.json`), CI (`ci.yml` com os scripts de cobertura), exclusões de cobertura e `AGENTS.md`. |
| [`projetos/`](projetos/) | [`registro.yaml`](projetos/registro.yaml): projetos atendidos, dono do time, responsáveis, solicitantes e `limite_paralelo`. Muda só por PR. |
| [`scripts/`](scripts/) | Utilitários: [`validar-registro.py`](scripts/validar-registro.py), [`montar-instrucoes.py`](scripts/montar-instrucoes.py) (texto de cada agente para colar no OpenBot), [`aplicar-rotulos.sh`](scripts/aplicar-rotulos.sh) (cria ou atualiza os rótulos do time num repositório), [`conferir-projeto.sh`](scripts/conferir-projeto.sh) (confere o cadastro de um projeto, só leitura) e testes em [`scripts/testes/`](scripts/testes/). |
| [`docs/`](docs/) | Operação e resultados: [`visao-geral.md`](docs/visao-geral.md) (desenho do fluxo, aprovações e agentes), [`plataforma.md`](docs/plataforma.md) (o que foi verificado no OpenBot), [`agentes.md`](docs/agentes.md), [`fluxos.md`](docs/fluxos.md) (fluxos do OpenBot e como atualizá-los), [`ci-modelo.md`](docs/ci-modelo.md) (CI dos projetos e verificação no piloto), [`novo-projeto.md`](docs/novo-projeto.md) (cadastro de projeto), [`conectar-repositorio.md`](docs/conectar-repositorio.md) (conectar repositório existente) e [`simulacoes/`](docs/simulacoes/). |
| [`openspec/`](openspec/) | Specs, design e tarefas (OpenSpec). |

## Registro de projetos

Antes de abrir um PR que muda `projetos/registro.yaml`:

```bash
python3 scripts/validar-registro.py                      # valida o registro
python3 -m unittest discover -s scripts/testes -v        # testes dos scripts e dos agentes
```

O script usa só a biblioteca padrão do Python, porque roda também no container do OpenBot, que não tem `pip`. Por isso o registro segue um subconjunto simples de YAML, descrito no início do script.

## Conectar um repositório

O dono do time abre uma issue com o modelo **Conectar repositório** (rótulo `conectar-repo`). O `Orquestrador` faz o diagnóstico, propõe o cadastro por PR e, se faltar algo, abre a especificação de adaptação no projeto (design D13).
