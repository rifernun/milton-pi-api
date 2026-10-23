# Milton PI — Pipeline de Engenharia de Dados ANS

Pipeline Python para consumir os arquivos do [Portal de Dados Abertos da ANS](https://dadosabertos.ans.gov.br/FTP/PDA/), transformá-los e carregá-los em PostgreSQL.

---

## Arquitetura da Pipeline

```
config.json
    ↓
Downloader (FASE 03/04)    ← baixa 1 arquivo por vez para tempdir; lê CSV direto do ZIP
    ↓ chunks de 1000 linhas (só as colunas usadas)
Transforms (FASE 05/06)    ← sanitização, agregação sintética, De-Para
    ↓
Loader (FASE 07)           ← INSERT ... ON CONFLICT em lotes de 1000 (execute_values)
    ↓
PostgreSQL (FASE 02)       ← schema definido em infra/init.sql
```

### Módulos

| Arquivo | Responsabilidade |
|---|---|
| `src/database.py` | Conexão PostgreSQL, leitura do `.env`, validação de schema |
| `src/downloader.py` | Lista o diretório ANS, seleciona arquivos (regex do `config.json`), baixa em stream e entrega cada CSV (inclusive cada membro do ZIP) em chunks |
| `src/transforms.py` | Transformações por dataset + `Aggregator` (agregação incremental com memória limitada) + `stable_id` (ids determinísticos) |
| `src/loader.py` | Upsert idempotente em lotes, truncamento ao tamanho do VARCHAR, filtro de FKs, criação silenciosa de municípios, séries temporais |
| `src/orchestrator.py` | Orquestrador com CLI; executa os datasets em ordem de dependência dentro de uma transação por competência |
| `src/tests.py` | Testes unitários (pytest), sem rede e sem banco |

---

## Pré-requisitos

- Docker & Docker Compose
- Python 3.11+
- `.env` na raiz (já fornecido)

---

## Execução com Docker

```bash
# Subir banco com schema inicializado
docker-compose up db -d

# Aguardar healthcheck (banco pronto)
docker-compose ps

# Executar pipeline (competência atual)
docker-compose run --rm app sh -c "pip install -r requirements.txt -q && python -m src.orchestrator"

# Ou especificar competência e datasets
docker-compose run --rm app sh -c "pip install -r requirements.txt -q && python -m src.orchestrator 2024 3 operadora_ativa produto_saude"
```

---

## Execução local

```bash
# Instalar dependências
python -m venv .venv
.venv\Scripts\activate     # Windows
pip install -r requirements.txt

# Executar testes (sem banco)
python -m pytest src/tests.py -v

# Executar pipeline (porta definida no .env; o Compose expõe 55432)
python -m src.orchestrator
python -m src.orchestrator 2024 3
python -m src.orchestrator 2024 3 operadora_ativa produto_saude
python -m src.orchestrator 2024 3 --transacao-por-dataset   # commit por dataset (depuração)
python -m src.orchestrator 2024 3 -v                         # log DEBUG
```

---

## Regras de Negócio Implementadas

### Chunks de 1000 registros
Todos os CSVs são lidos em chunks de 1000 registros (sobrescrevível via `PIPELINE_CHUNK_SIZE`) e gravados em lotes de 1000. Os ZIPs são lidos em streaming direto do arquivo compactado — sem extração para disco — e **todos** os CSVs do ZIP são processados (o de prestadores tem um CSV por UF). Cada arquivo é apagado antes do download do próximo.

### Transação por competência
Por padrão a competência inteira roda em um único `BEGIN ... COMMIT`; qualquer falha (download, ZIP, carga) faz `ROLLBACK` de tudo e o status é `ERROR`. Com `--transacao-por-dataset` cada dataset tem sua própria transação e o status pode ser `PARTIAL`.

### Séries Temporais
Toda execução registra a competência mensal em `serie_temporal_mensal` antes de qualquer carga de dados (conforme instrucoes.md, regra 1).

### Sanitização de Faixas Etárias
A coluna `FAIXA_ETARIA` é normalizada via Regex de `"0 a 18 anos"` para `"0-18"` (instrucoes.md, regra 3).

Os códigos `CD_FAIXA_ETARIA` 1..10 do PDA 054 são mapeados para as faixas padrão da RN 63/2003 (`0-18` … `59+`).

### Preço por faixa etária
O VCM do PDA 054 é publicado por município; como `preco_faixa_etaria` não tem município, grava-se a média do VCM por `(plano, faixa)` da competência. É usado o `YYYYMM.zip` mais recente que não ultrapassa a competência.

### Rede Credenciada Sintética
O arquivo de prestadores hospitalares é agregado por `(id_plano, cd_municipio, tipo_servico)` com contagem sintética de hospitais, PAs, laboratórios e consultórios — nunca salva os registros brutos (instrucoes.md). Cada UF é agregada inteira antes da gravação, e o snapshot anterior da fonte é substituído na mesma transação.

### Market share
Contagem de beneficiários ativos (`sib_ativo_[UF].zip`) por `(operadora, município)`; `percentual_market_share` = beneficiários da operadora ÷ total do município (0..1).

### Taxa de cobertura
O PDA 047 é por município/ano, sem operadora, então vai para `perfil_saude_publica.taxa_cobertura_plano_saude` (= Σ beneficiários ÷ Σ população) e `populacao_estimada`.

### Idempotência
As tabelas fato só têm `id` como PK, então o `id` é derivado (hash determinístico) da chave natural e as cargas usam `INSERT ... ON CONFLICT`. Snapshots por competência (`preco_faixa_etaria`, `market_share`) e por fonte (`rede_credenciada_sintetica`) são apagados e regravados na mesma transação. Executar novamente produz o mesmo estado final.

### Integridade referencial
Linhas que referenciam plano/operadora inexistente são descartadas (contagem no log em `-v`). Operadoras canceladas citadas no PDA 008 são criadas com os dados do próprio arquivo. Municípios ausentes são criados apenas com o código IBGE (instrucoes.md, regra 4); o dataset `geografia` (PDA 054) preenche nome e UF.

---

## Variáveis de Ambiente (`.env`)

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=1234567890
POSTGRES_DB=milton_pi
POSTGRES_PORT=55432
# Opcionais
# POSTGRES_HOST=localhost
# PIPELINE_CHUNK_SIZE=1000
```

---

## Datasets Suportados

| dataset_id | Fonte ANS | Tabela PostgreSQL |
|---|---|---|
| `geografia` | `valor_comercial_medio_por_municipio_NTRP-054/pda-054-geografia.csv` | `estado`, `municipio` |
| `ibge_localidades` | API IBGE `localidades/estados` e `localidades/municipios` + SIDRA 6579 | `estado`, `municipio` (código IBGE de 7 dígitos, nome, população) |
| `operadora_cancelada` | `operadoras_de_plano_de_saude_canceladas/` | `operadora` (situação CANCELADA) |
| `operadora_ativa` | `operadoras_de_plano_de_saude_ativas/` | `operadora` |
| `produto_saude` | `caracteristicas_produtos_saude_suplementar-008/` | `produto_saude` (+ `operadora`) |
| `abrangencia_plano` | `area_comercializacao_planos_ntrp/` | `abrangencia_plano` |
| `valor_comercial_medio_municipio` | `valor_comercial_medio_por_municipio_NTRP-054/YYYYMM.zip` | `preco_faixa_etaria` |
| `rede_credenciada_hospitalar` | `produtos_e_prestadores_hospitalares/` | `rede_credenciada_sintetica` |
| `beneficiarios_operadora` | `dados_de_beneficiarios_por_operadora/sib_ativo_*.zip` | `market_share` |
| `painel_precificacao` | `painel_precificacao-031/` | `produto_saude.nota_sinistralidade_media` (média de PCT_DESP_ASS) |
| `taxa_cobertura` | `taxa_de_cobertura_de_planos_de_saude-047/` + população SIDRA do mesmo ano | `perfil_saude_publica` |

`operadora_acreditada`, `preco_faixa_etaria` (`rel_faixa_de_preco.csv` não tem `ID_PLANO`), `beneficiarios_vinculo_contratacao` e `servicos_opcionais` ficam como `SKIPPED`: não há tabela/coluna de destino no DDL. Nada é baixado para eles.

---

## Logs

Os logs vão para `logs/pipeline.log` (rotativo, 5 MB × 3) e para o stdout.

## Períodos

Cada fato é gravado na série temporal do **próprio dado**, não na competência passada na linha de comando: o market share usa o `ID_TEMPO_COMPETENCIA` do SIB, e o preço usa o `YYYYMM` do arquivo do PDA 054.

## Migrações

`infra/migrations/001_conformidade_der.sql` adiciona as colunas do DER v3 do cliente (faixa etária inicial/final, tipo de abrangência, população e renda do município, sinistralidade do plano). Ela é idempotente e já está incluída no `infra/init.sql` para instalações novas. Em um banco existente:

```bash
docker exec -i milton_postgres psql -U postgres -d milton_pi < infra/migrations/001_conformidade_der.sql
```
