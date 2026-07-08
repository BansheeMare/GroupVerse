import uuid

from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from .. import telegram_client as tg
from ..database import get_db, execute_db, query_db
from ..security import restringir_telecampaign

bp = Blueprint("sessoes", __name__, url_prefix="/sessoes")
bp.before_request(restringir_telecampaign)


@bp.route("/")
def listar():
    sessoes = query_db(
        """
        SELECT s.*, (SELECT COUNT(*) FROM grupos g WHERE g.sessao_id = s.id) AS total_grupos,
               (SELECT COUNT(*) FROM campanhas c WHERE c.sessao_id = s.id) AS total_campanhas
        FROM sessoes s ORDER BY s.criado_em DESC
        """
    )
    return render_template("telecampaign/sessoes/listar.html", sessoes=sessoes)


@bp.route("/nova", methods=["GET", "POST"])
def nova():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        api_id = request.form.get("api_id", "").strip()
        api_hash = request.form.get("api_hash", "").strip()
        telefone = request.form.get("telefone", "").strip()

        if not all([nome, api_id, api_hash, telefone]):
            flash("Preencha todos os campos.", "erro")
            return render_template("telecampaign/sessoes/nova.html", form=request.form)

        session_file = f"sessao_{uuid.uuid4().hex[:10]}"

        try:
            phone_code_hash = tg.enviar_codigo(session_file, api_id, api_hash, telefone)
        except Exception as e:
            flash(f"Erro ao enviar código: {e}", "erro")
            return render_template("telecampaign/sessoes/nova.html", form=request.form)

        sessao_id = execute_db(
            """
            INSERT INTO sessoes (nome, api_id, api_hash, telefone, session_file, status)
            VALUES (?, ?, ?, ?, ?, 'aguardando_codigo')
            """,
            (nome, api_id, api_hash, telefone, session_file),
        )

        session["phone_code_hash"] = phone_code_hash
        return redirect(url_for("sessoes.verificar", sessao_id=sessao_id))

    return render_template("telecampaign/sessoes/nova.html", form={})


@bp.route("/<int:sessao_id>/verificar", methods=["GET", "POST"])
def verificar(sessao_id):
    sessao = query_db("SELECT * FROM sessoes WHERE id = ?", (sessao_id,), one=True)
    if sessao is None:
        flash("Sessão não encontrada.", "erro")
        return redirect(url_for("sessoes.listar"))

    if request.method == "POST":
        etapa = request.form.get("etapa")
        db = get_db()

        if etapa == "codigo":
            codigo = request.form.get("codigo", "").strip()
            phone_code_hash = session.get("phone_code_hash")
            resultado = tg.confirmar_codigo(
                sessao["session_file"], sessao["api_id"], sessao["api_hash"],
                sessao["telefone"], codigo, phone_code_hash,
            )
            if resultado["status"] == "erro":
                flash(f"Código inválido: {resultado.get('erro')}", "erro")
                db.execute("UPDATE sessoes SET status = 'erro', ultimo_erro = ? WHERE id = ?",
                           (resultado.get("erro"), sessao_id))
                db.commit()
                return render_template("telecampaign/sessoes/verificar.html", sessao=sessao, etapa="codigo")

            db.execute("UPDATE sessoes SET status = ? WHERE id = ?", (resultado["status"], sessao_id))
            db.commit()

            if resultado["status"] == "aguardando_senha":
                return render_template("telecampaign/sessoes/verificar.html", sessao=sessao, etapa="senha")

            flash("Sessão autenticada com sucesso!", "sucesso")
            return redirect(url_for("sessoes.listar"))

        elif etapa == "senha":
            senha = request.form.get("senha", "")
            resultado = tg.confirmar_senha(
                sessao["session_file"], sessao["api_id"], sessao["api_hash"], senha,
            )
            if resultado["status"] == "erro":
                flash(f"Senha incorreta: {resultado.get('erro')}", "erro")
                db.execute("UPDATE sessoes SET status = 'erro', ultimo_erro = ? WHERE id = ?",
                           (resultado.get("erro"), sessao_id))
                db.commit()
                return render_template("telecampaign/sessoes/verificar.html", sessao=sessao, etapa="senha")

            db.execute("UPDATE sessoes SET status = 'ativa' WHERE id = ?", (sessao_id,))
            db.commit()
            flash("Sessão autenticada com sucesso!", "sucesso")
            return redirect(url_for("sessoes.listar"))

    etapa_inicial = "senha" if sessao["status"] == "aguardando_senha" else "codigo"
    return render_template("telecampaign/sessoes/verificar.html", sessao=sessao, etapa=etapa_inicial)


@bp.route("/<int:sessao_id>/excluir", methods=["POST"])
def excluir(sessao_id):
    db = get_db()
    db.execute("DELETE FROM sessoes WHERE id = ?", (sessao_id,))
    db.commit()
    flash("Sessão removida.", "sucesso")
    return redirect(url_for("sessoes.listar"))
