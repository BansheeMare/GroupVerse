"""
Camada de modelos: funções que encapsulam as queries SQL parametrizadas
para cada entidade do sistema. Não é um ORM — usa sqlite3 puro conforme
solicitado, mas organiza o acesso a dados de forma modular.
"""
from flask import request

from .db import execute_db, query_db, get_db


# ---------------------------------------------------------------- Usuários
def get_user_by_id(user_id):
    return query_db("SELECT * FROM usuarios WHERE id = ?", (user_id,), one=True)


def get_user_by_username(username):
    return query_db("SELECT * FROM usuarios WHERE username = ?", (username,), one=True)


def get_user_by_email(email):
    return query_db("SELECT * FROM usuarios WHERE email = ?", (email,), one=True)


def create_user(username, email, password_hash, role="usuario"):
    return execute_db(
        "INSERT INTO usuarios (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (username, email, password_hash, role),
    )


def list_users():
    return query_db(
        """SELECT u.*, (SELECT COUNT(*) FROM grupos g WHERE g.dono_id = u.id) AS total_grupos
           FROM usuarios u ORDER BY u.criado_em DESC"""
    )


def update_user_role(user_id, role):
    execute_db("UPDATE usuarios SET role = ? WHERE id = ?", (role, user_id))


def set_user_active(user_id, ativo):
    execute_db("UPDATE usuarios SET ativo = ? WHERE id = ?", (1 if ativo else 0, user_id))


def delete_user(user_id):
    execute_db("DELETE FROM usuarios WHERE id = ?", (user_id,))


# ---------------------------------------------------------------- Categorias
def list_categorias():
    return query_db(
        """SELECT c.*, (SELECT COUNT(*) FROM grupos g WHERE g.categoria_id = c.id) AS total_grupos
           FROM categorias c ORDER BY c.nome ASC"""
    )


def get_categoria(categoria_id):
    return query_db("SELECT * FROM categorias WHERE id = ?", (categoria_id,), one=True)


def create_categoria(nome):
    return execute_db("INSERT INTO categorias (nome) VALUES (?)", (nome,))


def update_categoria(categoria_id, nome):
    execute_db("UPDATE categorias SET nome = ? WHERE id = ?", (nome, categoria_id))


def delete_categoria(categoria_id):
    execute_db("DELETE FROM categorias WHERE id = ?", (categoria_id,))


# ---------------------------------------------------------------- Tags
def list_tags():
    return query_db(
        """SELECT t.*, (SELECT COUNT(*) FROM grupo_tags gt WHERE gt.tag_id = t.id) AS total_grupos
           FROM tags t ORDER BY t.nome ASC"""
    )


def get_tag(tag_id):
    return query_db("SELECT * FROM tags WHERE id = ?", (tag_id,), one=True)


def get_or_create_tag(nome):
    nome = nome.strip().lower()
    tag = query_db("SELECT * FROM tags WHERE nome = ?", (nome,), one=True)
    if tag:
        return tag["id"]
    return execute_db("INSERT INTO tags (nome) VALUES (?)", (nome,))


def create_tag(nome):
    return execute_db("INSERT INTO tags (nome) VALUES (?)", (nome.strip().lower(),))


def update_tag(tag_id, nome):
    execute_db("UPDATE tags SET nome = ? WHERE id = ?", (nome.strip().lower(), tag_id))


def delete_tag(tag_id):
    execute_db("DELETE FROM tags WHERE id = ?", (tag_id,))


def get_tags_for_group(grupo_id):
    return query_db(
        """SELECT t.* FROM tags t
           JOIN grupo_tags gt ON gt.tag_id = t.id
           WHERE gt.grupo_id = ? ORDER BY t.nome""",
        (grupo_id,),
    )


def set_group_tags(grupo_id, tag_names):
    db = get_db()
    db.execute("DELETE FROM grupo_tags WHERE grupo_id = ?", (grupo_id,))
    seen = set()
    for raw in tag_names:
        nome = raw.strip().lower()
        if not nome or nome in seen:
            continue
        seen.add(nome)
        tag_id = get_or_create_tag(nome)
        db.execute("INSERT OR IGNORE INTO grupo_tags (grupo_id, tag_id) VALUES (?, ?)", (grupo_id, tag_id))
    db.commit()


# ---------------------------------------------------------------- Grupos
_BASE_SELECT = """
    SELECT g.*, c.nome AS categoria_nome, u.username AS dono_username
    FROM grupos g
    LEFT JOIN categorias c ON c.id = g.categoria_id
    LEFT JOIN usuarios u ON u.id = g.dono_id
"""


def _attach_tags(grupos):
    grupos = [dict(row) for row in grupos]
    for grupo in grupos:
        grupo["tags"] = [dict(t) for t in get_tags_for_group(grupo["id"])]
    return grupos


def list_grupos(busca=None, categoria_id=None, plataforma=None, tag=None,
                 apenas_aprovados=True, dono_id=None, limit=None, offset=0):
    where = []
    params = []

    if apenas_aprovados:
        where.append("g.aprovado = 1")
    if dono_id:
        where.append("g.dono_id = ?")
        params.append(dono_id)
    if categoria_id:
        where.append("g.categoria_id = ?")
        params.append(categoria_id)
    if plataforma:
        where.append("g.plataforma = ?")
        params.append(plataforma)
    if busca:
        where.append("(g.nome LIKE ? OR g.descricao LIKE ? OR g.descricao_curta LIKE ? OR c.nome LIKE ?)")
        like = f"%{busca}%"
        params.extend([like, like, like, like])
    if tag:
        where.append(
            "g.id IN (SELECT gt.grupo_id FROM grupo_tags gt JOIN tags t ON t.id = gt.tag_id WHERE t.nome = ?)"
        )
        params.append(tag.strip().lower())

    sql = _BASE_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY g.prioridade DESC, g.criado_em DESC"
    if limit:
        sql += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

    rows = query_db(sql, tuple(params))
    return _attach_tags(rows)


def count_grupos(busca=None, categoria_id=None, plataforma=None, tag=None, apenas_aprovados=True, dono_id=None):
    where = []
    params = []
    if apenas_aprovados:
        where.append("g.aprovado = 1")
    if dono_id:
        where.append("g.dono_id = ?")
        params.append(dono_id)
    if categoria_id:
        where.append("g.categoria_id = ?")
        params.append(categoria_id)
    if plataforma:
        where.append("g.plataforma = ?")
        params.append(plataforma)
    if busca:
        where.append("(g.nome LIKE ? OR g.descricao LIKE ? OR g.descricao_curta LIKE ? OR c.nome LIKE ?)")
        like = f"%{busca}%"
        params.extend([like, like, like, like])
    if tag:
        where.append(
            "g.id IN (SELECT gt.grupo_id FROM grupo_tags gt JOIN tags t ON t.id = gt.tag_id WHERE t.nome = ?)"
        )
        params.append(tag.strip().lower())

    sql = "SELECT COUNT(*) AS total FROM grupos g LEFT JOIN categorias c ON c.id = g.categoria_id"
    if where:
        sql += " WHERE " + " AND ".join(where)
    row = query_db(sql, tuple(params), one=True)
    return row["total"] if row else 0


def get_grupo(grupo_id):
    row = query_db(_BASE_SELECT + " WHERE g.id = ?", (grupo_id,), one=True)
    if not row:
        return None
    grupo = dict(row)
    grupo["tags"] = [dict(t) for t in get_tags_for_group(grupo_id)]
    return grupo


def get_grupos_relacionados(grupo, limite=4):
    rows = query_db(
        _BASE_SELECT + """ WHERE g.aprovado = 1 AND g.id != ?
           AND (g.categoria_id = ? OR g.id IN (
               SELECT gt.grupo_id FROM grupo_tags gt
               WHERE gt.tag_id IN (SELECT tag_id FROM grupo_tags WHERE grupo_id = ?)
           ))
           ORDER BY g.prioridade DESC, g.criado_em DESC LIMIT ?""",
        (grupo["id"], grupo["categoria_id"], grupo["id"], limite),
    )
    return _attach_tags(rows)


def create_grupo(nome, descricao, descricao_curta, plataforma, link_convite,
                  banner_url, imagem_url, categoria_id, dono_id, prioridade=0):
    return execute_db(
        """INSERT INTO grupos (nome, descricao, descricao_curta, plataforma, link_convite,
                                banner_url, imagem_url, categoria_id, dono_id, prioridade)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (nome, descricao, descricao_curta, plataforma, link_convite,
         banner_url, imagem_url, categoria_id, dono_id, prioridade),
    )


def update_grupo(grupo_id, nome, descricao, descricao_curta, plataforma, link_convite,
                  banner_url, imagem_url, categoria_id, prioridade=None):
    if prioridade is None:
        execute_db(
            """UPDATE grupos SET nome=?, descricao=?, descricao_curta=?, plataforma=?, link_convite=?,
                                  banner_url=?, imagem_url=?, categoria_id=?, atualizado_em=datetime('now')
               WHERE id=?""",
            (nome, descricao, descricao_curta, plataforma, link_convite,
             banner_url, imagem_url, categoria_id, grupo_id),
        )
    else:
        execute_db(
            """UPDATE grupos SET nome=?, descricao=?, descricao_curta=?, plataforma=?, link_convite=?,
                                  banner_url=?, imagem_url=?, categoria_id=?, prioridade=?,
                                  atualizado_em=datetime('now')
               WHERE id=?""",
            (nome, descricao, descricao_curta, plataforma, link_convite,
             banner_url, imagem_url, categoria_id, prioridade, grupo_id),
        )


def update_grupo_prioridade(grupo_id, prioridade):
    execute_db("UPDATE grupos SET prioridade = ? WHERE id = ?", (prioridade, grupo_id))


def set_grupo_aprovado(grupo_id, aprovado):
    execute_db("UPDATE grupos SET aprovado = ? WHERE id = ?", (1 if aprovado else 0, grupo_id))


def delete_grupo(grupo_id):
    execute_db("DELETE FROM grupos WHERE id = ?", (grupo_id,))


def increment_views(grupo_id):
    execute_db("UPDATE grupos SET visualizacoes = visualizacoes + 1 WHERE id = ?", (grupo_id,))


def increment_clicks(grupo_id):
    execute_db("UPDATE grupos SET cliques = cliques + 1 WHERE id = ?", (grupo_id,))


# ---------------------------------------------------------------- Planos de visibilidade
def list_planos(apenas_ativos=False):
    sql = "SELECT * FROM planos_visibilidade"
    if apenas_ativos:
        sql += " WHERE ativo = 1"
    sql += " ORDER BY preco_centavos ASC"
    return query_db(sql)


def get_plano(plano_id):
    return query_db("SELECT * FROM planos_visibilidade WHERE id = ?", (plano_id,), one=True)


def create_plano(nome, descricao, visibilidade, duracao_dias, preco_centavos):
    return execute_db(
        """INSERT INTO planos_visibilidade (nome, descricao, visibilidade, duracao_dias, preco_centavos)
           VALUES (?, ?, ?, ?, ?)""",
        (nome, descricao, visibilidade, duracao_dias, preco_centavos),
    )


def update_plano(plano_id, nome, descricao, visibilidade, duracao_dias, preco_centavos):
    execute_db(
        """UPDATE planos_visibilidade SET nome=?, descricao=?, visibilidade=?, duracao_dias=?, preco_centavos=?
           WHERE id=?""",
        (nome, descricao, visibilidade, duracao_dias, preco_centavos, plano_id),
    )


def set_plano_ativo(plano_id, ativo):
    execute_db("UPDATE planos_visibilidade SET ativo = ? WHERE id = ?", (1 if ativo else 0, plano_id))


def delete_plano(plano_id):
    execute_db("DELETE FROM planos_visibilidade WHERE id = ?", (plano_id,))


# ---------------------------------------------------------------- Compras de visibilidade (impulsionamento)
_COMPRA_SELECT = """
    SELECT cv.*, g.nome AS grupo_nome, g.dono_id AS grupo_dono_id, u.username AS usuario_username
    FROM compras_visibilidade cv
    JOIN grupos g ON g.id = cv.grupo_id
    JOIN usuarios u ON u.id = cv.usuario_id
"""


def create_compra(grupo_id, usuario_id, plano):
    """Cria um pedido 'pendente', congelando os valores do plano no momento da compra."""
    return execute_db(
        """INSERT INTO compras_visibilidade
               (grupo_id, usuario_id, plano_id, plano_nome, visibilidade, duracao_dias, preco_centavos)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (grupo_id, usuario_id, plano["id"], plano["nome"], plano["visibilidade"],
         plano["duracao_dias"], plano["preco_centavos"]),
    )


def get_compra(compra_id):
    row = query_db(_COMPRA_SELECT + " WHERE cv.id = ?", (compra_id,), one=True)
    return dict(row) if row else None


def list_compras(usuario_id=None, grupo_id=None, status=None):
    where, params = [], []
    if usuario_id:
        where.append("cv.usuario_id = ?")
        params.append(usuario_id)
    if grupo_id:
        where.append("cv.grupo_id = ?")
        params.append(grupo_id)
    if status:
        where.append("cv.status = ?")
        params.append(status)
    sql = _COMPRA_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY cv.criado_em DESC"
    return [dict(r) for r in query_db(sql, tuple(params))]


def set_compra_pix(compra_id, pix_codigo="", pix_qr_url=""):
    """Preenche manualmente os dados de pagamento (ex: código copia-e-cola e imagem do QR)."""
    execute_db(
        "UPDATE compras_visibilidade SET pix_codigo = ?, pix_qr_url = ? WHERE id = ?",
        (pix_codigo, pix_qr_url, compra_id),
    )


def aprovar_compra(compra_id):
    """
    Marca o pedido como aprovado na DB e, imediatamente, soma a visibilidade do plano
    à prioridade do grupo (início do período). Define quando o bônus deve ser removido.
    Idempotente: se já estava aplicado, não soma de novo.
    """
    compra = get_compra(compra_id)
    if not compra or compra["status"] == "aprovado":
        return compra

    db = get_db()
    db.execute(
        """UPDATE compras_visibilidade
           SET status = 'aprovado', aprovado_em = datetime('now'), inicio_em = datetime('now'),
               fim_em = datetime('now', ? || ' days')
           WHERE id = ?""",
        (f"+{compra['duracao_dias']}", compra_id),
    )
    db.commit()

    if not compra["aplicado"]:
        db.execute(
            "UPDATE grupos SET prioridade = prioridade + ? WHERE id = ?",
            (compra["visibilidade"], compra["grupo_id"]),
        )
        db.execute("UPDATE compras_visibilidade SET aplicado = 1 WHERE id = ?", (compra_id,))
        db.commit()

    return get_compra(compra_id)


def recusar_compra(compra_id):
    execute_db("UPDATE compras_visibilidade SET status = 'recusado' WHERE id = ? AND status = 'pendente'", (compra_id,))


def cancelar_compra(compra_id):
    execute_db("UPDATE compras_visibilidade SET status = 'cancelado' WHERE id = ? AND status = 'pendente'", (compra_id,))


def compras_vencidas_para_remover():
    """Pedidos aprovados, já aplicados, ainda não removidos, cujo prazo já acabou."""
    rows = query_db(
        """SELECT * FROM compras_visibilidade
           WHERE status = 'aprovado' AND aplicado = 1 AND removido = 0
             AND fim_em IS NOT NULL AND fim_em <= datetime('now')"""
    )
    return [dict(r) for r in rows]


def remover_visibilidade_compra(compra_id):
    """Ao final do período: subtrai a visibilidade concedida e marca o pedido como removido/expirado."""
    compra = query_db("SELECT * FROM compras_visibilidade WHERE id = ?", (compra_id,), one=True)
    if not compra or compra["removido"]:
        return
    db = get_db()
    db.execute(
        "UPDATE grupos SET prioridade = MAX(0, prioridade - ?) WHERE id = ?",
        (compra["visibilidade"], compra["grupo_id"]),
    )
    db.execute(
        "UPDATE compras_visibilidade SET removido = 1, status = 'expirado' WHERE id = ?",
        (compra_id,),
    )
    db.commit()


# ---------------------------------------------------------------- Favoritos
def toggle_favorito(usuario_id, grupo_id):
    existe = query_db(
        "SELECT id FROM favoritos WHERE usuario_id = ? AND grupo_id = ?", (usuario_id, grupo_id), one=True
    )
    if existe:
        execute_db("DELETE FROM favoritos WHERE id = ?", (existe["id"],))
        return False
    execute_db("INSERT INTO favoritos (usuario_id, grupo_id) VALUES (?, ?)", (usuario_id, grupo_id))
    return True


def is_favorito(usuario_id, grupo_id):
    row = query_db(
        "SELECT id FROM favoritos WHERE usuario_id = ? AND grupo_id = ?", (usuario_id, grupo_id), one=True
    )
    return bool(row)


def list_favoritos(usuario_id):
    rows = query_db(
        _BASE_SELECT + """ JOIN favoritos f ON f.grupo_id = g.id
           WHERE f.usuario_id = ? ORDER BY f.criado_em DESC""",
        (usuario_id,),
    )
    return _attach_tags(rows)


# ---------------------------------------------------------------- Logs
def registrar_log(tipo, usuario_id=None, detalhes=""):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr) if request else None
    ua = request.headers.get("User-Agent", "") if request else ""
    execute_db(
        "INSERT INTO logs (tipo, usuario_id, ip, user_agent, detalhes) VALUES (?, ?, ?, ?, ?)",
        (tipo, usuario_id, ip, ua, detalhes),
    )


def registrar_visualizacao(grupo_id, usuario_id=None):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr) if request else None
    execute_db(
        "INSERT INTO visualizacoes (grupo_id, usuario_id, ip) VALUES (?, ?, ?)",
        (grupo_id, usuario_id, ip),
    )
    increment_views(grupo_id)


def registrar_pesquisa(termo, categoria_id=None, tag=None, plataforma=None, resultados=0, usuario_id=None):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr) if request else None
    execute_db(
        """INSERT INTO pesquisas (termo, categoria_id, tag_id, plataforma, resultados, usuario_id, ip)
           VALUES (?, ?, NULL, ?, ?, ?, ?)""",
        (termo or "", categoria_id, plataforma, resultados, usuario_id, ip),
    )


def logs_recentes(limite=100, tipo=None):
    if tipo:
        return query_db(
            """SELECT l.*, u.username FROM logs l LEFT JOIN usuarios u ON u.id = l.usuario_id
               WHERE l.tipo = ? ORDER BY l.criado_em DESC LIMIT ?""",
            (tipo, limite),
        )
    return query_db(
        """SELECT l.*, u.username FROM logs l LEFT JOIN usuarios u ON u.id = l.usuario_id
           ORDER BY l.criado_em DESC LIMIT ?""",
        (limite,),
    )


def pesquisas_recentes(limite=50):
    return query_db(
        """SELECT p.*, u.username FROM pesquisas p LEFT JOIN usuarios u ON u.id = p.usuario_id
           ORDER BY p.criado_em DESC LIMIT ?""",
        (limite,),
    )


# ---------------------------------------------------------------- Métricas (dashboard)
def metricas_gerais():
    total_usuarios = query_db("SELECT COUNT(*) AS n FROM usuarios", one=True)["n"]
    total_grupos = query_db("SELECT COUNT(*) AS n FROM grupos", one=True)["n"]
    total_acessos = query_db("SELECT COUNT(*) AS n FROM logs WHERE tipo = 'acesso'", one=True)["n"]
    total_buscas = query_db("SELECT COUNT(*) AS n FROM pesquisas", one=True)["n"]
    total_cliques = query_db("SELECT COUNT(*) AS n FROM logs WHERE tipo = 'clique'", one=True)["n"]
    total_visualizacoes = query_db("SELECT COUNT(*) AS n FROM visualizacoes", one=True)["n"]

    por_plataforma = query_db(
        "SELECT plataforma, COUNT(*) AS total FROM grupos GROUP BY plataforma"
    )
    top_grupos = query_db(
        """SELECT g.id, g.nome, g.plataforma, g.visualizacoes, g.cliques, g.prioridade
           FROM grupos g ORDER BY g.visualizacoes DESC LIMIT 5"""
    )
    top_buscas = query_db(
        """SELECT termo, COUNT(*) AS total FROM pesquisas
           WHERE termo != '' GROUP BY termo ORDER BY total DESC LIMIT 5"""
    )
    acessos_por_dia = query_db(
        """SELECT date(criado_em) AS dia, COUNT(*) AS total FROM logs
           WHERE tipo = 'acesso' AND criado_em >= datetime('now', '-14 day')
           GROUP BY dia ORDER BY dia ASC"""
    )
    novos_usuarios_por_dia = query_db(
        """SELECT date(criado_em) AS dia, COUNT(*) AS total FROM usuarios
           WHERE criado_em >= datetime('now', '-14 day') GROUP BY dia ORDER BY dia ASC"""
    )

    return dict(
        total_usuarios=total_usuarios,
        total_grupos=total_grupos,
        total_acessos=total_acessos,
        total_buscas=total_buscas,
        total_cliques=total_cliques,
        total_visualizacoes=total_visualizacoes,
        por_plataforma=[dict(r) for r in por_plataforma],
        top_grupos=[dict(r) for r in top_grupos],
        top_buscas=[dict(r) for r in top_buscas],
        acessos_por_dia=[dict(r) for r in acessos_por_dia],
        novos_usuarios_por_dia=[dict(r) for r in novos_usuarios_por_dia],
    )
