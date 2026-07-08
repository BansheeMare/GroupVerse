-- Schema do TeleCampaign

CREATE TABLE IF NOT EXISTS sessoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    api_id TEXT NOT NULL,
    api_hash TEXT NOT NULL,
    telefone TEXT NOT NULL,
    session_file TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'pendente', -- pendente | aguardando_codigo | aguardando_senha | ativa | erro
    ultimo_erro TEXT,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS grupos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sessao_id INTEGER NOT NULL,
    telegram_id TEXT NOT NULL,
    nome TEXT,
    tipo TEXT, -- group | channel | supergroup
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sessao_id) REFERENCES sessoes(id) ON DELETE CASCADE,
    UNIQUE(sessao_id, telegram_id)
);

CREATE TABLE IF NOT EXISTS campanhas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    grupo_id INTEGER NOT NULL,
    sessao_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'ativa', -- ativa | pausada | finalizada
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (grupo_id) REFERENCES grupos(id) ON DELETE CASCADE,
    FOREIGN KEY (sessao_id) REFERENCES sessoes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mensagens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id INTEGER NOT NULL,
    texto TEXT NOT NULL,
    horario TEXT NOT NULL, -- HH:MM
    repetir_diariamente INTEGER NOT NULL DEFAULT 0,
    ativo INTEGER NOT NULL DEFAULT 1,
    ultimo_envio_data DATE,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (campanha_id) REFERENCES campanhas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS logs_envio (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id INTEGER,
    mensagem_id INTEGER,
    status TEXT NOT NULL, -- sucesso | erro
    detalhe TEXT,
    enviado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (campanha_id) REFERENCES campanhas(id) ON DELETE SET NULL,
    FOREIGN KEY (mensagem_id) REFERENCES mensagens(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_grupos_sessao ON grupos(sessao_id);
CREATE INDEX IF NOT EXISTS idx_campanhas_grupo ON campanhas(grupo_id);
CREATE INDEX IF NOT EXISTS idx_mensagens_campanha ON mensagens(campanha_id);
CREATE INDEX IF NOT EXISTS idx_logs_campanha ON logs_envio(campanha_id);
