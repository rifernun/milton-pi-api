# SaúDash (`milton-pi-api`) — Observatório de Saúde Suplementar

Este repositório reúne o código-fonte, os scripts de engenharia de dados, as definições de banco de dados e a documentação do projeto **SaúDash** (também referenciado no repositório como **Milton PI**), uma solução web voltada à organização, integração e visualização territorial de dados públicos de saúde suplementar e saúde pública no Brasil.

A documentação acadêmica principal e os artefatos de apoio estão em [`docs/`](docs/), incluindo a monografia em [`docs/Saudesh_TCC_Revisado_Entrega_2026.docx`](docs/Saudesh_TCC_Revisado_Entrega_2026.docx). Este README apresenta o projeto, o estado real desta versão, a organização dos componentes e as instruções verificadas de execução.

## Identificação

- **Projeto:** SaúDash (`milton-pi-api` / Milton PI)
- **Equipe:** Gustavo Felix, Kevin Ramos, Richard Ferreira e Vinicius Ribeiro Lopes (papéis documentados em [`docs/resumo_projeto_integrador(1).md`](docs/resumo_projeto_integrador(1).md))
- **Orientação:** Antonio Cesar Munari e Andre Cassulino de Souza (Faculdade de Tecnologia de Sorocaba — CST em Análise e Desenvolvimento de Sistemas - AMS, Centro Paula Souza)
- **Cliente ou parceiro:** Projeto acadêmico sem cliente corporativo contratante, baseado em dados públicos da Agência Nacional de Saúde Suplementar (ANS), do Instituto Brasileiro de Geografia e Estatística (IBGE) e do Ministério da Saúde (CNES)
- **Disciplina/etapa:** Projeto Integrador / Trabalho de Graduação — ADS (AMS)
- **Versão analisada:** commit `c5d52b2`
- **Atualizado em:** 2026-12-05

## Resumo do projeto

Os dados públicos sobre saúde suplementar e atenção à saúde no Brasil ficam distribuídos em portais, APIs e arquivos distintos (ANS, IBGE e Ministério da Saúde), com formatos variados, identificadores próprios e terminologia técnica que dificultam a consulta por cidadãos, gestores públicos e agentes de operadoras.

Para endereçar esse cenário, o repositório organiza duas frentes complementares:

1. **Aplicação web SaúDash (`frontend/`):** painel interativo em HTML, CSS e JavaScript modular (D3.js e Chart.js) servido por uma API Flask + Waitress conectada ao PostgreSQL, com visão por três personas (**Convênios / Pessoa Comum**, **Governo** e **Operadoras**), mapa estadual, exploração municipal sob demanda via IBGE, busca nominal e por CEP (ViaCEP), consulta de estabelecimentos do CNES e catálogo oficial de planos e operadoras da ANS no perfil Convênios.
2. **Pipeline de engenharia de dados (`backend/pipeline/`):** ETL em Python para extração em streaming/chunks do Portal de Dados Abertos da ANS e APIs do IBGE (Localidades e SIDRA 6579) com carga idempotente em PostgreSQL segundo o DER v3, além de suporte a Docker, infraestrutura AWS RDS (CloudFormation) e agendamento via GitHub Actions.

**Resultados observados:**

- Aplicação web e API Flask operacionais em ambiente local, com separação explícita entre dados oficiais e dados demonstrativos.
- Integração real do catálogo oficial da ANS (PDA-008 + CADOP) no perfil Convênios em `frontend/` (carga documentada em 02/10/2026 com 166.244 registros de planos, 883.925 relações geográficas e 1.106 operadoras no CADOP; após filtro de plano ativo e operadora ativa, 28.990 planos de 863 operadoras).
- Consultas territoriais integradas com IBGE (27 UFs, cadastro municipal e malhas municipais sob demanda), ViaCEP e CNES (perfil Governo).
- Melhorias de segurança, consistência de agregações, acessibilidade por teclado e respeito a `prefers-reduced-motion` implementadas e cobertas por suítes de testes definidas no código (`frontend/tests/` e `backend/pipeline/src/tests.py`).

**Resultados esperados (ainda não concluídos ou não validados em produção):**

- Unificação definitiva entre o schema da pipeline ETL (`backend/pipeline/infra/init.sql`) e o schema usado pela aplicação web (`frontend/schema.sql`).
- Ingestão oficial contínua de preços por faixa etária, rede credenciada hospitalar, market share real e indicadores de saúde pública (vacinação, cobertura APS, leitos, profissionais e alertas) no painel principal.
- Implementação da API de usuário, histórico individual de busca, feedback e motor de comparação/recomendação personalizada de planos.
- Implantação pública e execução de testes formais de carga, segurança em produção e avaliação assistiva com leitores de tela (NVDA/JAWS).

## Problema, objetivos e avaliação

- **Problema ou necessidade:** A dispersão e a complexidade técnica das bases abertas da ANS, do IBGE e do Ministério da Saúde dificultam o acesso contextualizado às informações sobre operadoras, planos, abrangência geográfica e indicadores territoriais de saúde.
- **Objetivo:** Desenvolver uma aplicação web e uma arquitetura de ingestão e persistência em PostgreSQL para organizar, integrar e visualizar informações territoriais de saúde suplementar e pública, apresentando sempre a fonte, o período de referência e eventuais ausências de dados sem preenchimento fictício.
- **Pergunta ou hipótese:** Não aplicável como estudo experimental isolado; trata-se de desenvolvimento tecnológico aplicado documentado em [`docs/Saudesh_TCC_Revisado_Entrega_2026.docx`](docs/Saudesh_TCC_Revisado_Entrega_2026.docx).
- **Como será avaliado:** Por meio da validação de esquema (`frontend/validate_schema.py`), testes de integração em PostgreSQL (`frontend/tests/test_backend.py`, `frontend/tests/test_public_data.py`), testes unitários da pipeline (`backend/pipeline/src/tests.py`), testes JavaScript (`frontend/tests/frontend.test.js`, `frontend/tests/motion.test.js`) e verificação funcional em navegador. Até esta versão, há registros documentados de execuções locais anteriores em [`frontend/CORRECOES.md`](frontend/CORRECOES.md) e [`frontend/DESIGN-ACESSIBILIDADE.md`](frontend/DESIGN-ACESSIBILIDADE.md) (33 testes PostgreSQL e 11 testes JS aprovados em 11/09/2026; a base atual conta com 31 funções Python em `frontend/tests/` + 23 funções em `backend/pipeline/src/tests.py` e 22 testes JS em `frontend/tests/`, sem novo relatório unificado de execução anexado após a consolidação, além de testes formais de carga e leitores de tela pendentes).

## Escopo e situação desta versão

### Incluído ou produzido

- **Interface web SaúDash ([`frontend/`](frontend/)):** concluída em âmbito local com mapa interativo estadual em D3, carregamento de malha municipal do IBGE por UF, busca por cidade e CEP, alternância mapa ↔ tabela, gráficos Chart.js, três personas de visualização, modo claro/escuro e suporte a navegação por teclado e movimento reduzido.
- **API de consulta ([`frontend/backend/`](frontend/backend/), [`frontend/api.py`](frontend/api.py)):** implementada em Flask + Waitress com pool limitado, timeout SQL, validação de filtros/ordenação, headers de segurança e rotas `/api/snapshot`, `/api/operadoras`, `/api/market-share`, `/api/planos`, `/api/perfil-saude`, `/api/municipios`, `/api/localidades`, `/api/health`, `/api/pessoa-comum/*` e `/api/publico/*`.
- **Importadores do aplicativo ([`frontend/fetch_real_data.py`](frontend/fetch_real_data.py), [`frontend/import_ans_catalog.py`](frontend/import_ans_catalog.py), [`frontend/seed.py`](frontend/seed.py)):** carga real de UFs/municípios IBGE, CADOP e catálogo de produtos PDA-008 com manifesto SHA-256 e transações atômicas; seed demonstrativa explícita via `--demo` para os perfis Governo e Operadoras.
- **Pipeline ETL complementar ([`backend/pipeline/`](backend/pipeline/)):** implementada em código Python com leitura em streaming/chunks, 11 datasets mapeados (ANS e IBGE/SIDRA 6579), logs rotativos, infraestrutura Docker, migrações (`001` e `002`), template CloudFormation para AWS RDS ([`backend/pipeline/infra/aws/rds.yml`](backend/pipeline/infra/aws/rds.yml)) e workflow GitHub Actions ([`.github/workflows/etl.yml`](.github/workflows/etl.yml)).
- **Documentação acadêmica e de dados ([`docs/`](docs/)):** monografia TCC, DER v3, diagrama de casos de uso, dicionário De-Para e guias das fases.

### Fora do escopo ou ainda não iniciado

- **API de usuário, autenticação, histórico e feedback:** não implementada (`backend/README.md` informa que a API de usuário/histórico/feedback ainda não existe; `/api/historico` retorna HTTP `403`).
- **Motor de recomendação e comparação de planos:** previsto na concepção inicial, ainda não implementado.
- **Ingestão oficial completa de séries complementares no frontend:** preços por faixa etária, rede credenciada hospitalar, market share real, vacinação, cobertura APS, leitos, profissionais e alertas ainda dependem de ingestores específicos integrados ao painel.
- **Implantação em produção e validação assistiva formal:** deploy público, testes de carga em volume completo e testes manuais com leitores de tela (NVDA/JAWS) ainda não foram realizados.

### Limitações, premissas e riscos

- **Dois schemas em consolidação:** [`backend/pipeline/infra/init.sql`](backend/pipeline/infra/init.sql) utiliza IDs determinísticos por hash para carga em lote, enquanto [`frontend/schema.sql`](frontend/schema.sql) usa `GENERATED ALWAYS AS IDENTITY` e tabelas/colunas específicas da aplicação (`indicador_saude`, `ans_import_runs`). A integração direta entre a pipeline ETL e a aplicação web exige compatibilização prévia dos schemas.
- **Interpretação do catálogo ANS (Convênios):** conforme registrado em [`frontend/INTEGRACAO-ANS.md`](frontend/INTEGRACAO-ANS.md), cobertura geográfica cadastrada no PDA-008 não representa área de comercialização individual nem garante rede credenciada ou preço no município; valores ausentes permanecem `null`/indisponíveis.
- **Dependência de serviços externos:** o proxy `/api/publico/*` depende de conectividade HTTPS com `servicodados.ibge.gov.br`, `viacep.com.br` e `apidadosabertos.saude.gov.br` (além do FTP da ANS para cargas).
- **Automação e nuvem não provisionadas por padrão:** o workflow [`.github/workflows/etl.yml`](.github/workflows/etl.yml) e o template AWS RDS dependem de segredos/variáveis no GitHub e provisionamento na AWS, sem histórico de execução em produção comprovado neste repositório.

## Organização do código

O projeto adota **componentes separados** entre [`backend/`](backend/), [`frontend/`](frontend/) e [`docs/`](docs/), além da automação de CI/CD em [`.github/workflows/`](.github/workflows/).

| Pasta/arquivo | Propósito | Detalhes e uso no projeto |
|---|---|---|
| [`backend/`](backend/) | Engenharia de dados e futura API de usuário | Contém [`backend/pipeline/`](backend/pipeline/) (ETL Python ANS/IBGE → PostgreSQL no padrão DER v3, Docker, migrações e CloudFormation RDS). Ver [`backend/README.md`](backend/README.md) e [`backend/pipeline/README.md`](backend/pipeline/README.md). |
| [`frontend/`](frontend/) | Aplicação web SaúDash (interface + API Flask + banco do app) | Contém `dashboard.html`, assets modulares em `static/`, API Flask em `frontend/backend/` e `api.py`, schema e migrações (`schema.sql`, `migrations/`), importadores (`fetch_real_data.py`, `import_ans_catalog.py`), seed (`seed.py`) e testes (`tests/`). Ver [`frontend/README.md`](frontend/README.md). |
| [`docs/`](docs/) | Documentação acadêmica, modelagem e especificações | Contém a monografia (`Saudesh_TCC_Revisado_Entrega_2026.docx`), DER v3 (`miltonpiv3.drawio(1).png`), casos de uso (`casodeusomilton.drawio.jpeg`), dicionário De-Para (`Dicionarios_DePara_ETL.json`), `instrucoes.md`, `Fontes_Recomendadas.md` e `prompts/`. |
| [`.github/workflows/etl.yml`](.github/workflows/etl.yml) | Automação agendada da pipeline ETL | Executa testes unitários da pipeline e, quando configurado com `DATABASE_URL` e OIDC AWS, roda o orquestrador diariamente às 00:00 (UTC-3). |

### Estrutura resumida do repositório

```text
.github/
  workflows/etl.yml
backend/
  README.md
  pipeline/
    config.json
    docker-compose.yml
    requirements.txt
    README.md
    infra/
      init.sql
      db_setup.sh
      aws/rds.yml
      migrations/
    src/
      database.py
      downloader.py
      transforms.py
      loader.py
      orchestrator.py
      tests.py
frontend/
  api.py
  dashboard.html
  docker-compose.yml
  package.json
  requirements.txt
  schema.sql
  start.py
  migrate.py
  fetch_real_data.py
  import_ans_catalog.py
  seed.py
  validate_schema.py
  README.md
  INTEGRACAO-ANS.md
  DESIGN-ACESSIBILIDADE.md
  CORRECOES.md
  backend/
  migrations/
  static/
  tests/
docs/
  Saudesh_TCC_Revisado_Entrega_2026.docx
  Saudesh_TCC_Atualizado_2026.docx
  instrucoes.md
  Fontes_Recomendadas.md
  resumo_projeto_integrador(1).md
  Dicionarios_DePara_ETL.json
  miltonpiv3.drawio(1).png
  casodeusomilton.drawio.jpeg
  prompts/
```

## Componentes e evidências

| Componente ou frente | Estado | Evidência e localização |
|---|---|---|
| Aplicação web SaúDash (Frontend D3/Chart.js + API Flask) | Implementado em ambiente local | [`frontend/dashboard.html`](frontend/dashboard.html), [`frontend/static/`](frontend/static/), [`frontend/backend/`](frontend/backend/), [`frontend/api.py`](frontend/api.py), [`frontend/README.md`](frontend/README.md) |
| Integração oficial catálogo ANS (PDA-008 + CADOP) e IBGE/ViaCEP/CNES | Implementado para catálogo de planos, operadoras e consulta territorial | [`frontend/import_ans_catalog.py`](frontend/import_ans_catalog.py), [`frontend/fetch_real_data.py`](frontend/fetch_real_data.py), [`frontend/backend/public_data.py`](frontend/backend/public_data.py), [`frontend/INTEGRACAO-ANS.md`](frontend/INTEGRACAO-ANS.md) |
| Pipeline ETL ANS/IBGE (11 datasets, chunks, Docker, AWS RDS, CI) | Implementado no acervo ETL; consolidação com schema do app em andamento | [`backend/pipeline/src/`](backend/pipeline/src/), [`backend/pipeline/infra/`](backend/pipeline/infra/), [`.github/workflows/etl.yml`](.github/workflows/etl.yml), [`backend/pipeline/README.md`](backend/pipeline/README.md) |
| API de usuário, histórico autenticado, feedback e recomendação | Não iniciado (rota `/api/historico` bloqueada com 403) | [`backend/README.md`](backend/README.md), [`frontend/backend/routes.py`](frontend/backend/routes.py) |
| Testes automatizados e validação | Definidos em código; execuções anteriores documentadas em 09/2026 | [`frontend/tests/`](frontend/tests/), [`frontend/validate_schema.py`](frontend/validate_schema.py), [`backend/pipeline/src/tests.py`](backend/pipeline/src/tests.py), [`frontend/CORRECOES.md`](frontend/CORRECOES.md) |
| Documentação acadêmica, requisitos e modelagem | Concluído para entrega acadêmica (revisão 11/2026) | [`docs/Saudesh_TCC_Revisado_Entrega_2026.docx`](docs/Saudesh_TCC_Revisado_Entrega_2026.docx), [`docs/miltonpiv3.drawio(1).png`](docs/miltonpiv3.drawio(1).png), [`docs/casodeusomilton.drawio.jpeg`](docs/casodeusomilton.drawio.jpeg) |

## Rastreabilidade do projeto

A tabela abaixo sintetiza os principais vínculos documentados em [`docs/Saudesh_TCC_Revisado_Entrega_2026.docx`](docs/Saudesh_TCC_Revisado_Entrega_2026.docx) entre necessidades, requisitos, modelagem, implementação e evidências:

| Necessidade / objetivo | Requisito(s) | Modelo / caso de uso | Implementação | Validação / evidência | Estado |
|---|---|---|---|---|---|
| Explorar indicadores e cobertura por UF e município | RF01, RF02, RF05, RF19, RF20 | Casos de uso de mapa e pesquisa de município ([`docs/casodeusomilton.drawio.jpeg`](docs/casodeusomilton.drawio.jpeg)) | [`frontend/static/js/map.js`](frontend/static/js/map.js), [`location.js`](frontend/static/js/location.js), [`frontend/backend/public_data.py`](frontend/backend/public_data.py) | Testes em [`frontend/tests/test_public_data.py`](frontend/tests/test_public_data.py) e [`frontend/tests/frontend.test.js`](frontend/tests/frontend.test.js) | Implementado |
| Alternar visão por perfil e listar dados com busca/paginação | RF03, RF04, RNF04, RNF08 | Seleção de perfil e tabelas em [`frontend/DESIGN-ACESSIBILIDADE.md`](frontend/DESIGN-ACESSIBILIDADE.md) | [`frontend/static/js/app.js`](frontend/static/js/app.js), [`table.js`](frontend/static/js/table.js), [`accessibility.js`](frontend/static/js/accessibility.js), [`motion.js`](frontend/static/js/motion.js) | Testes em [`frontend/tests/frontend.test.js`](frontend/tests/frontend.test.js) e [`motion.test.js`](frontend/tests/motion.test.js) | Implementado |
| Consultar catálogo oficial de planos e operadoras da ANS | RF06, RF07, RF08, RF09, RF10, RF14 | DER v3 e fluxos do perfil Pessoa Comum ([`frontend/INTEGRACAO-ANS.md`](frontend/INTEGRACAO-ANS.md)) | [`frontend/import_ans_catalog.py`](frontend/import_ans_catalog.py), [`frontend/backend/routes.py`](frontend/backend/routes.py), [`queries.py`](frontend/backend/queries.py) | Carga de 02/10/2026 e testes em [`frontend/tests/test_backend.py`](frontend/tests/test_backend.py) | Implementado (Convênios) |
| Consultar estabelecimentos públicos de saúde | RF11, RF21 | Consulta territorial CNES no perfil Governo | [`frontend/backend/public_data.py`](frontend/backend/public_data.py), [`frontend/static/js/territory.js`](frontend/static/js/territory.js) | Testes de proxy e fallback em [`frontend/tests/test_public_data.py`](frontend/tests/test_public_data.py); demais séries de saúde pendentes | Parcial |
| Ingestão automatizada, idempotente e em lotes (ANS/IBGE → PostgreSQL) | RF15, RF16, RF17, RF18, RNF10, RNF11, RNF12, RNF13 | DER v3 ([`docs/miltonpiv3.drawio(1).png`](docs/miltonpiv3.drawio(1).png)), [`docs/instrucoes.md`](docs/instrucoes.md) e [`docs/prompts/`](docs/prompts/) | [`backend/pipeline/src/`](backend/pipeline/src/), [`backend/pipeline/infra/`](backend/pipeline/infra/), [`.github/workflows/etl.yml`](.github/workflows/etl.yml) | 23 testes unitários definidos em [`backend/pipeline/src/tests.py`](backend/pipeline/src/tests.py); consolidação em produção pendente | Em andamento |
| Comparar/recomendar planos e registrar histórico/feedback do usuário | RF12, RF13 | Casos de uso iniciais e tabelas `usuario`, `historico_busca`, `feedback_usuario` | Schema previsto em `init.sql` e `schema.sql`; rota `/api/historico` retorna 403 | Não implementado para uso público | Não iniciado / Previsto |

## Continuidade entre semestres

O projeto partiu da pesquisa de fontes públicas (ANS, IBGE e Ministério da Saúde), definição de papéis da equipe e modelagem relacional (DER v3 com 14 tabelas) descritos em [`docs/`](docs/). Em seguida, desenvolveu-se a pipeline ETL em [`backend/pipeline/`](backend/pipeline/) e, em paralelo, consolidou-se no repositório principal a aplicação web **SaúDash** em [`frontend/`](frontend/), incluindo refatoração modular do frontend e da API Flask, correções de segurança/agregação ([`frontend/CORRECOES.md`](frontend/CORRECOES.md)), melhorias de UX e acessibilidade ([`frontend/DESIGN-ACESSIBILIDADE.md`](frontend/DESIGN-ACESSIBILIDADE.md)) e integração oficial do catálogo PDA-008/CADOP no perfil Convênios ([`frontend/INTEGRACAO-ANS.md`](frontend/INTEGRACAO-ANS.md)). Permanecem como próximos passos a unificação definitiva de schema entre `backend/pipeline/` e `frontend/`, a ingestão de preços/rede/market share/indicadores oficiais no painel, o desenvolvimento da API de usuário/recomendação e a validação em ambiente produtivo.

## Como começar

> **Segurança e dados:** nunca versione arquivos `.env`, senhas, tokens ou dados pessoais reais. Em ambiente local de desenvolvimento e testes, utilize a flag `--demo` para dados sintéticos ou apenas bases públicas oficiais.

### 1. Executar a aplicação web SaúDash (`frontend/`)

**Pré-requisitos:** Python 3.11+, PostgreSQL 16+ (local ou via Docker) e Node.js 20+ (apenas para os testes JavaScript).

```powershell
cd frontend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edite o .env e defina MILTON_DB_PASS antes de subir o banco
docker compose up -d
```

Inicialização e execução:

```powershell
# Primeira execução (estrutura vazia) ou com base demonstrativa explícita:
python start.py --init-db
# ou: python start.py --init-db --demo

# Execuções seguintes:
python start.py
```

A aplicação ficará disponível em `http://127.0.0.1:5001`. Para importar cadastros públicos e o catálogo oficial da ANS (perfil Convênios), consulte [`frontend/INTEGRACAO-ANS.md`](frontend/INTEGRACAO-ANS.md) e [`frontend/README.md`](frontend/README.md).

Verificação (`frontend/`):

```powershell
python validate_schema.py
python -m pytest -q
npm test
```

### 2. Executar a pipeline ETL (`backend/pipeline/`)

**Pré-requisitos:** Docker & Docker Compose, Python 3.14 e arquivo `.env` criado a partir de [`backend/pipeline/.env.example`](backend/pipeline/.env.example).

```powershell
cd backend/pipeline
Copy-Item .env.example .env
docker-compose up db -d
```

Execução local com Python:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Testes unitários (sem rede e sem banco)
python -m pytest src/tests.py -v

# Execução da pipeline (ex.: competência e datasets específicos)
python -m src.orchestrator 2024 3 operadora_ativa produto_saude
```

Para execução via container (`docker-compose run`), parâmetros do orquestrador, migrações e provisionamento do banco na AWS RDS, consulte [`backend/pipeline/README.md`](backend/pipeline/README.md).
