CREATE TABLE IF NOT EXISTS lancamentos (
    id text PRIMARY KEY, valor numeric(14,2) NOT NULL, versao_origem bigint NOT NULL
);
CREATE TABLE IF NOT EXISTS controle (fluxo text PRIMARY KEY, ultima_seq bigint NOT NULL);
INSERT INTO controle VALUES ('lancamentos', 0) ON CONFLICT DO NOTHING;
