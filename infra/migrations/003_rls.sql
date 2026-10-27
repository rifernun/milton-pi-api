-- 003 — Row Level Security em todas as tabelas (exigência do Supabase para o schema public).
-- Idempotente. Sem policies, a Data API (anon/authenticated) não lê nem grava nada;
-- a pipeline conecta como postgres (dono das tabelas), que não é afetado pelo RLS.
-- Policies de leitura para o app entram aqui quando o backend for definido.
ALTER TABLE estado ENABLE ROW LEVEL SECURITY;
ALTER TABLE serie_temporal_anual ENABLE ROW LEVEL SECURITY;
ALTER TABLE municipio ENABLE ROW LEVEL SECURITY;
ALTER TABLE serie_temporal_mensal ENABLE ROW LEVEL SECURITY;
ALTER TABLE operadora ENABLE ROW LEVEL SECURITY;
ALTER TABLE produto_saude ENABLE ROW LEVEL SECURITY;
ALTER TABLE abrangencia_plano ENABLE ROW LEVEL SECURITY;
ALTER TABLE preco_faixa_etaria ENABLE ROW LEVEL SECURITY;
ALTER TABLE market_share ENABLE ROW LEVEL SECURITY;
ALTER TABLE rede_credenciada_sintetica ENABLE ROW LEVEL SECURITY;
ALTER TABLE perfil_saude_publica ENABLE ROW LEVEL SECURITY;
ALTER TABLE usuario ENABLE ROW LEVEL SECURITY;
ALTER TABLE historico_busca ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback_usuario ENABLE ROW LEVEL SECURITY;
