import random

from flask import Blueprint, render_template

from ..database import get_db
from ..security import restringir_telecampaign

bp = Blueprint("dashboard", __name__)
bp.before_request(restringir_telecampaign)


@bp.route("/")
def index():
    db = get_db()

    total_campanhas = db.execute("SELECT COUNT(*) AS n FROM campanhas").fetchone()["n"]

    # Leads capturados: ainda não há integração real, valor simulado
    leads_capturados = random.randint(120, 4800)

    mensagens_sucesso = db.execute(
        "SELECT COUNT(*) AS n FROM logs_envio WHERE status = 'sucesso'"
    ).fetchone()["n"]
    mensagens_erro = db.execute(
        "SELECT COUNT(*) AS n FROM logs_envio WHERE status = 'erro'"
    ).fetchone()["n"]

    total_sessoes_ativas = db.execute(
        "SELECT COUNT(*) AS n FROM sessoes WHERE status = 'ativa'"
    ).fetchone()["n"]
    total_grupos = db.execute("SELECT COUNT(*) AS n FROM grupos").fetchone()["n"]

    campanhas_recentes = db.execute(
        """
        SELECT c.id, c.nome, c.status, g.nome AS grupo_nome, s.nome AS sessao_nome,
               (SELECT COUNT(*) FROM mensagens m WHERE m.campanha_id = c.id) AS total_mensagens
        FROM campanhas c
        JOIN grupos g ON g.id = c.grupo_id
        JOIN sessoes s ON s.id = c.sessao_id
        ORDER BY c.criado_em DESC
        LIMIT 6
        """
    ).fetchall()

    ultimos_logs = db.execute(
        """
        SELECT l.status, l.detalhe, l.enviado_em, c.nome AS campanha_nome
        FROM logs_envio l
        LEFT JOIN campanhas c ON c.id = l.campanha_id
        ORDER BY l.enviado_em DESC
        LIMIT 8
        """
    ).fetchall()

    return render_template(
        "telecampaign/dashboard.html",
        total_campanhas=total_campanhas,
        leads_capturados=leads_capturados,
        mensagens_sucesso=mensagens_sucesso,
        mensagens_erro=mensagens_erro,
        total_sessoes_ativas=total_sessoes_ativas,
        total_grupos=total_grupos,
        campanhas_recentes=campanhas_recentes,
        ultimos_logs=ultimos_logs,
    )
