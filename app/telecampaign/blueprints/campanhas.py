from flask import Blueprint, render_template, request, redirect, url_for, flash

from ..database import get_db, execute_db, query_db
from ..security import restringir_telecampaign

bp = Blueprint("campanhas", __name__, url_prefix="/campanhas")
bp.before_request(restringir_telecampaign)


@bp.route("/")
def listar():
    campanhas = query_db(
        """
        SELECT c.*, g.nome AS grupo_nome, s.nome AS sessao_nome,
               (SELECT COUNT(*) FROM mensagens m WHERE m.campanha_id = c.id) AS total_mensagens,
               (SELECT COUNT(*) FROM logs_envio l WHERE l.campanha_id = c.id AND l.status = 'sucesso') AS total_sucesso,
               (SELECT COUNT(*) FROM logs_envio l WHERE l.campanha_id = c.id AND l.status = 'erro') AS total_erro
        FROM campanhas c
        JOIN grupos g ON g.id = c.grupo_id
        JOIN sessoes s ON s.id = c.sessao_id
        ORDER BY c.criado_em DESC
        """
    )
    return render_template("telecampaign/campanhas/listar.html", campanhas=campanhas)


@bp.route("/nova", methods=["GET", "POST"])
def nova():
    grupos = query_db("SELECT g.*, s.nome as sessao_nome FROM grupos g JOIN sessoes s ON s.id = g.sessao_id ORDER BY g.nome")
    sessoes = query_db("SELECT * FROM sessoes WHERE status = 'ativa' ORDER BY nome")

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        grupo_id = request.form.get("grupo_id")
        sessao_id = request.form.get("sessao_id")

        textos = request.form.getlist("mensagem_texto[]")
        horarios = request.form.getlist("mensagem_horario[]")
        repeticoes = request.form.getlist("mensagem_repetir[]")  # índices marcados

        if not nome or not grupo_id or not sessao_id:
            flash("Preencha nome, grupo e sessão da campanha.", "erro")
            return render_template("telecampaign/campanhas/nova.html", grupos=grupos, sessoes=sessoes, form=request.form)

        mensagens_validas = [(t, h) for t, h in zip(textos, horarios) if t.strip() and h.strip()]
        if not mensagens_validas:
            flash("Adicione ao menos uma mensagem com texto e horário.", "erro")
            return render_template("telecampaign/campanhas/nova.html", grupos=grupos, sessoes=sessoes, form=request.form)

        db = get_db()
        campanha_id = execute_db(
            "INSERT INTO campanhas (nome, grupo_id, sessao_id, status) VALUES (?, ?, ?, 'ativa')",
            (nome, grupo_id, sessao_id),
        )

        for idx, (texto, horario) in enumerate(mensagens_validas):
            repetir = str(idx) in repeticoes
            db.execute(
                "INSERT INTO mensagens (campanha_id, texto, horario, repetir_diariamente) VALUES (?, ?, ?, ?)",
                (campanha_id, texto.strip(), horario.strip(), 1 if repetir else 0),
            )
        db.commit()

        flash("Campanha criada com sucesso.", "sucesso")
        return redirect(url_for("campanhas.ver", campanha_id=campanha_id))

    return render_template("telecampaign/campanhas/nova.html", grupos=grupos, sessoes=sessoes, form={})


@bp.route("/<int:campanha_id>")
def ver(campanha_id):
    campanha = query_db(
        """
        SELECT c.*, g.nome AS grupo_nome, g.telegram_id AS grupo_telegram_id, s.nome AS sessao_nome
        FROM campanhas c
        JOIN grupos g ON g.id = c.grupo_id
        JOIN sessoes s ON s.id = c.sessao_id
        WHERE c.id = ?
        """,
        (campanha_id,), one=True,
    )
    if campanha is None:
        flash("Campanha não encontrada.", "erro")
        return redirect(url_for("campanhas.listar"))

    mensagens = query_db(
        "SELECT * FROM mensagens WHERE campanha_id = ? ORDER BY horario", (campanha_id,)
    )
    logs = query_db(
        "SELECT * FROM logs_envio WHERE campanha_id = ? ORDER BY enviado_em DESC LIMIT 30",
        (campanha_id,),
    )
    return render_template("telecampaign/campanhas/ver.html", campanha=campanha, mensagens=mensagens, logs=logs)


@bp.route("/<int:campanha_id>/status", methods=["POST"])
def alterar_status(campanha_id):
    novo_status = request.form.get("status")
    if novo_status not in ("ativa", "pausada", "finalizada"):
        flash("Status inválido.", "erro")
        return redirect(url_for("campanhas.ver", campanha_id=campanha_id))
    db = get_db()
    db.execute("UPDATE campanhas SET status = ? WHERE id = ?", (novo_status, campanha_id))
    db.commit()
    flash("Status da campanha atualizado.", "sucesso")
    return redirect(url_for("campanhas.ver", campanha_id=campanha_id))


@bp.route("/<int:campanha_id>/mensagem/nova", methods=["POST"])
def nova_mensagem(campanha_id):
    texto = request.form.get("texto", "").strip()
    horario = request.form.get("horario", "").strip()
    repetir = 1 if request.form.get("repetir") == "on" else 0

    if not texto or not horario:
        flash("Preencha o texto e o horário da mensagem.", "erro")
        return redirect(url_for("campanhas.ver", campanha_id=campanha_id))

    execute_db(
        "INSERT INTO mensagens (campanha_id, texto, horario, repetir_diariamente) VALUES (?, ?, ?, ?)",
        (campanha_id, texto, horario, repetir),
    )
    flash("Mensagem adicionada.", "sucesso")
    return redirect(url_for("campanhas.ver", campanha_id=campanha_id))


@bp.route("/mensagem/<int:mensagem_id>/excluir", methods=["POST"])
def excluir_mensagem(mensagem_id):
    db = get_db()
    row = db.execute("SELECT campanha_id FROM mensagens WHERE id = ?", (mensagem_id,)).fetchone()
    db.execute("DELETE FROM mensagens WHERE id = ?", (mensagem_id,))
    db.commit()
    flash("Mensagem removida.", "sucesso")
    if row:
        return redirect(url_for("campanhas.ver", campanha_id=row["campanha_id"]))
    return redirect(url_for("campanhas.listar"))


@bp.route("/mensagem/<int:mensagem_id>/alternar", methods=["POST"])
def alternar_mensagem(mensagem_id):
    db = get_db()
    row = db.execute("SELECT campanha_id, ativo FROM mensagens WHERE id = ?", (mensagem_id,)).fetchone()
    if row:
        db.execute("UPDATE mensagens SET ativo = ? WHERE id = ?", (0 if row["ativo"] else 1, mensagem_id))
        db.commit()
        return redirect(url_for("campanhas.ver", campanha_id=row["campanha_id"]))
    return redirect(url_for("campanhas.listar"))


@bp.route("/<int:campanha_id>/excluir", methods=["POST"])
def excluir(campanha_id):
    db = get_db()
    db.execute("DELETE FROM campanhas WHERE id = ?", (campanha_id,))
    db.commit()
    flash("Campanha excluída.", "sucesso")
    return redirect(url_for("campanhas.listar"))
