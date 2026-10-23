-- Criando a Role restrita para as operações do pipeline
CREATE ROLE pipeline_user WITH LOGIN PASSWORD 'pipeline_secure_password';
-- Como o banco está sendo criado por ambiente/script e pode variar de nome na var de ambiente,
-- o script rodará automaticamente conectado ao banco especificado em POSTGRES_DB.
GRANT USAGE ON SCHEMA public TO pipeline_user;

-- 1. Estado
CREATE TABLE estado (
    id BIGINT PRIMARY KEY,
    codigo_ibge VARCHAR(2),
    sigla VARCHAR(2),
    nome VARCHAR(100),
    regiao VARCHAR(20),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 2. Município
CREATE TABLE municipio (
    id BIGINT PRIMARY KEY,
    codigo_ibge VARCHAR(7),
    nome VARCHAR(150),
    id_estado BIGINT REFERENCES estado(id),
    latitude NUMERIC(9,6),
    longitude NUMERIC(9,6),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 3. Série Temporal Anual
CREATE TABLE serie_temporal_anual (
    id BIGINT PRIMARY KEY,
    ano SMALLINT
);

-- 4. Série Temporal Mensal
CREATE TABLE serie_temporal_mensal (
    id BIGINT PRIMARY KEY,
    id_serie_anual BIGINT REFERENCES serie_temporal_anual(id),
    ano SMALLINT,
    mes SMALLINT,
    competencia VARCHAR(7)
);

-- 5. Operadora
CREATE TABLE operadora (
    id BIGINT PRIMARY KEY,
    registro_ans VARCHAR(6),
    cnpj VARCHAR(14),
    razao_social VARCHAR(200),
    nome_fantasia VARCHAR(200),
    modalidade VARCHAR(60),
    uf_sede VARCHAR(2),
    situacao VARCHAR(20),
    data_registro DATE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 6. Produto Saúde (Planos)
CREATE TABLE produto_saude (
    id BIGINT PRIMARY KEY,
    codigo_plano_ans VARCHAR(12),
    nome_plano VARCHAR(200),
    id_operadora BIGINT REFERENCES operadora(id),
    tipo_contratacao VARCHAR(30),
    segmentacao VARCHAR(50),
    cobertura VARCHAR(30),
    possui_copart BOOLEAN,
    ativo BOOLEAN,
    data_inicio_venda DATE,
    data_fim_venda DATE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 7. Abrangência Plano
CREATE TABLE abrangencia_plano (
    id_produto_saude BIGINT REFERENCES produto_saude(id),
    id_municipio BIGINT REFERENCES municipio(id),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_produto_saude, id_municipio)
);

-- 8. Preço Faixa Etária
CREATE TABLE preco_faixa_etaria (
    id BIGINT PRIMARY KEY,
    id_produto_saude BIGINT REFERENCES produto_saude(id),
    id_serie_mensal BIGINT REFERENCES serie_temporal_mensal(id),
    faixa_etaria VARCHAR(20),
    valor_mensalidade NUMERIC(12,2),
    reajuste_percentual NUMERIC(5,4),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 9. Market Share
CREATE TABLE market_share (
    id BIGINT PRIMARY KEY,
    id_municipio BIGINT REFERENCES municipio(id),
    id_serie_mensal BIGINT REFERENCES serie_temporal_mensal(id),
    id_operadora BIGINT REFERENCES operadora(id),
    total_beneficiarios INTEGER,
    percentual_market_share NUMERIC(5,4),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 10. Rede Credenciada Sintética
CREATE TABLE rede_credenciada_sintetica (
    id BIGINT PRIMARY KEY,
    id_produto_saude BIGINT REFERENCES produto_saude(id),
    id_municipio BIGINT REFERENCES municipio(id),
    tipo_servico VARCHAR(60),
    especialidade VARCHAR(100),
    quantidade_estimada INTEGER,
    fonte_estimativa VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 11. Perfil Saúde Pública
CREATE TABLE perfil_saude_publica (
    id BIGINT PRIMARY KEY,
    id_municipio BIGINT REFERENCES municipio(id),
    id_serie_anual BIGINT REFERENCES serie_temporal_anual(id),
    populacao_estimada INTEGER,
    idh NUMERIC(5,3),
    taxa_cobertura_plano_saude NUMERIC(5,4),
    renda_per_capita NUMERIC(12,2),
    taxa_mortalidade_infantil NUMERIC(6,2),
    indice_gini NUMERIC(5,3),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 12. Usuário
CREATE TABLE usuario (
    id BIGINT PRIMARY KEY,
    email VARCHAR(255),
    nome VARCHAR(150),
    senha_hash TEXT,
    perfil_busca JSONB,
    ativo BOOLEAN,
    ultimo_acesso TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 13. Histórico Busca
CREATE TABLE historico_busca (
    id BIGINT PRIMARY KEY,
    id_usuario BIGINT REFERENCES usuario(id),
    id_municipio BIGINT REFERENCES municipio(id),
    filtros_utilizados JSONB,
    resultado_ids JSONB,
    canal_acesso VARCHAR(30),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 14. Feedback Usuário
CREATE TABLE feedback_usuario (
    id BIGINT PRIMARY KEY,
    id_historico BIGINT REFERENCES historico_busca(id),
    id_produto_saude BIGINT REFERENCES produto_saude(id),
    nota SMALLINT,
    comentario TEXT,
    util BOOLEAN,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Concedendo permissões para as tabelas atuais e futuras à pipeline_user
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO pipeline_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO pipeline_user;

-- Colunas do DER v3 (ver infra/migrations/001_conformidade_der.sql)
ALTER TABLE preco_faixa_etaria ADD COLUMN IF NOT EXISTS faixa_etaria_inicial SMALLINT;
ALTER TABLE preco_faixa_etaria ADD COLUMN IF NOT EXISTS faixa_etaria_final SMALLINT;
ALTER TABLE abrangencia_plano ADD COLUMN IF NOT EXISTS tipo_abrangencia VARCHAR(30);
ALTER TABLE municipio ADD COLUMN IF NOT EXISTS populacao_estimada INTEGER;
ALTER TABLE municipio ADD COLUMN IF NOT EXISTS renda_media_per_capita NUMERIC(12,2);
ALTER TABLE produto_saude ADD COLUMN IF NOT EXISTS nota_sinistralidade_media NUMERIC(7,4);
