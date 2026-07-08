-- =========================================================
-- GruposHub - Schema SQLite3
-- =========================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS favoritos;
DROP TABLE IF EXISTS visualizacoes;
DROP TABLE IF EXISTS pesquisas;
DROP TABLE IF EXISTS logs;
DROP TABLE IF EXISTS grupo_tags;
DROP TABLE IF EXISTS grupos;
DROP TABLE IF EXISTS tags;
DROP TABLE IF EXISTS categorias;
DROP TABLE IF EXISTS usuarios;

CREATE TABLE usuarios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'usuario' CHECK (role IN ('admin', 'moderador', 'usuario')),
    ativo         INTEGER NOT NULL DEFAULT 1,
    criado_em     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE categorias (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nome      TEXT NOT NULL UNIQUE,
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE tags (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nome      TEXT NOT NULL UNIQUE,
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE grupos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nome          TEXT NOT NULL,
    descricao     TEXT NOT NULL DEFAULT '',
    descricao_curta TEXT NOT NULL DEFAULT '',
    plataforma    TEXT NOT NULL CHECK (plataforma IN ('discord', 'telegram', 'whatsapp')),
    link_convite  TEXT NOT NULL,
    banner_url    TEXT DEFAULT '',
    imagem_url    TEXT DEFAULT '',
    categoria_id  INTEGER,
    dono_id       INTEGER NOT NULL,
    prioridade    INTEGER NOT NULL DEFAULT 0,
    visualizacoes INTEGER NOT NULL DEFAULT 0,
    cliques       INTEGER NOT NULL DEFAULT 0,
    aprovado      INTEGER NOT NULL DEFAULT 1,
    criado_em     TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (categoria_id) REFERENCES categorias (id) ON DELETE SET NULL,
    FOREIGN KEY (dono_id) REFERENCES usuarios (id) ON DELETE CASCADE
);

CREATE TABLE grupo_tags (
    grupo_id INTEGER NOT NULL,
    tag_id   INTEGER NOT NULL,
    PRIMARY KEY (grupo_id, tag_id),
    FOREIGN KEY (grupo_id) REFERENCES grupos (id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
);

-- Logs genéricos: acesso, busca, clique, login, logout, cadastro
CREATE TABLE logs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo       TEXT NOT NULL CHECK (tipo IN ('acesso', 'busca', 'clique', 'login', 'logout', 'cadastro')),
    usuario_id INTEGER,
    ip         TEXT,
    user_agent TEXT,
    detalhes   TEXT,
    criado_em  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE TABLE pesquisas (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    termo      TEXT NOT NULL DEFAULT '',
    categoria_id INTEGER,
    tag_id     INTEGER,
    plataforma TEXT,
    resultados INTEGER NOT NULL DEFAULT 0,
    usuario_id INTEGER,
    ip         TEXT,
    criado_em  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE TABLE visualizacoes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    grupo_id   INTEGER NOT NULL,
    usuario_id INTEGER,
    ip         TEXT,
    criado_em  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (grupo_id) REFERENCES grupos (id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE SET NULL
);

CREATE TABLE favoritos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    grupo_id   INTEGER NOT NULL,
    criado_em  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (usuario_id, grupo_id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE,
    FOREIGN KEY (grupo_id) REFERENCES grupos (id) ON DELETE CASCADE
);

-- =========================================================
-- Planos de visibilidade e compras (impulsionamento de grupos)
-- =========================================================
CREATE TABLE planos_visibilidade (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nome          TEXT NOT NULL,
    descricao     TEXT NOT NULL DEFAULT '',
    visibilidade  INTEGER NOT NULL,           -- quanto soma na prioridade do grupo
    duracao_dias  INTEGER NOT NULL,           -- por quantos dias o bônus fica ativo
    preco_centavos INTEGER NOT NULL,          -- preço em centavos (evita float)
    ativo         INTEGER NOT NULL DEFAULT 1,
    criado_em     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE compras_visibilidade (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    grupo_id       INTEGER NOT NULL,
    usuario_id     INTEGER NOT NULL,
    plano_id       INTEGER NOT NULL,
    -- dados "congelados" no momento da compra (o plano pode mudar/ser excluído depois)
    plano_nome     TEXT NOT NULL,
    visibilidade   INTEGER NOT NULL,
    duracao_dias   INTEGER NOT NULL,
    preco_centavos INTEGER NOT NULL,
    status         TEXT NOT NULL DEFAULT 'pendente'
                   CHECK (status IN ('pendente', 'aprovado', 'recusado', 'expirado', 'cancelado')),
    pix_codigo     TEXT DEFAULT '',            -- "copia e cola" (preenchido manualmente por enquanto)
    pix_qr_url     TEXT DEFAULT '',             -- caminho da imagem do QR code (preenchido manualmente por enquanto)
    aplicado       INTEGER NOT NULL DEFAULT 0,  -- visibilidade já foi somada à prioridade do grupo?
    removido       INTEGER NOT NULL DEFAULT 0,  -- visibilidade já foi retirada ao fim do período?
    criado_em      TEXT NOT NULL DEFAULT (datetime('now')),
    aprovado_em    TEXT,
    inicio_em      TEXT,                        -- quando a visibilidade começa a valer
    fim_em         TEXT,                         -- quando a visibilidade deve ser removida
    FOREIGN KEY (grupo_id) REFERENCES grupos (id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE,
    FOREIGN KEY (plano_id) REFERENCES planos_visibilidade (id) ON DELETE RESTRICT
);

CREATE INDEX idx_compras_status ON compras_visibilidade (status);
CREATE INDEX idx_compras_grupo ON compras_visibilidade (grupo_id);
CREATE INDEX idx_compras_fim ON compras_visibilidade (fim_em);

CREATE INDEX idx_grupos_prioridade ON grupos (prioridade DESC, criado_em DESC);
CREATE INDEX idx_grupos_plataforma ON grupos (plataforma);
CREATE INDEX idx_grupos_categoria ON grupos (categoria_id);
CREATE INDEX idx_grupos_dono ON grupos (dono_id);
CREATE INDEX idx_logs_tipo ON logs (tipo);
CREATE INDEX idx_logs_criado_em ON logs (criado_em);
CREATE INDEX idx_pesquisas_criado_em ON pesquisas (criado_em);
CREATE INDEX idx_visualizacoes_grupo ON visualizacoes (grupo_id);
