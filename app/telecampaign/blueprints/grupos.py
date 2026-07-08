from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify

from .. import telegram_client as tg
from ..database import get_db, execute_db, query_db
from ..security import restringir_telecampaign

bp = Blueprint("grupos", __name__, url_prefix="/grupos")
bp.before_request(restringir_telecampaign)


@bp.route("/")
def listar():
    grupos = query_db(
        """
        SELECT g.*, s.nome AS sessao_nome,
               (SELECT COUNT(*) FROM campanhas c WHERE c.grupo_id = g.id) AS total_campanhas
        FROM grupos g
        JOIN sessoes s ON s.id = g.sessao_id
        ORDER BY g.criado_em DESC
        """
    )
    return render_template("telecampaign/grupos/listar.html", grupos=grupos)


@bp.route("/novo", methods=["GET", "POST"])
def novo():
    sessoes = query_db("SELECT * FROM sessoes WHERE status = 'ativa' ORDER BY nome")

    if request.method == "POST":
        sessao_id = request.form.get("sessao_id")
        telegram_id = request.form.get("telegram_id", "").strip()
        nome_manual = request.form.get("nome", "").strip()

        if not sessao_id or not telegram_id:
            flash("Selecione a sessão e informe o ID do grupo.", "erro")
            return render_template("telecampaign/grupos/novo.html", sessoes=sessoes)

        sessao = query_db("SELECT * FROM sessoes WHERE id = ?", (sessao_id,), one=True)

        nome = nome_manual
        tipo = None
        if not nome:
            try:
                info = tg.buscar_entidade_por_id(
                    sessao["session_file"], sessao["api_id"], sessao["api_hash"], telegram_id
                )
                nome = info["nome"]
            except Exception as e:
                flash(f"Não foi possível buscar o grupo pelo ID informado: {e}", "erro")
                return render_template("telecampaign/grupos/novo.html", sessoes=sessoes)

        try:
            execute_db(
                "INSERT INTO grupos (sessao_id, telegram_id, nome, tipo) VALUES (?, ?, ?, ?)",
                (sessao_id, telegram_id, nome, tipo),
            )
            flash("Grupo adicionado com sucesso.", "sucesso")
            return redirect(url_for("grupos.listar"))
        except Exception as e:
            flash(f"Erro ao salvar grupo (talvez já esteja cadastrado): {e}", "erro")

    return render_template("telecampaign/grupos/novo.html", sessoes=sessoes)


@bp.route("/buscar-dialogos/<int:sessao_id>")
def buscar_dialogos(sessao_id):
    sessao = query_db("SELECT * FROM sessoes WHERE id = ?", (sessao_id,), one=True)
    if sessao is None:
        return jsonify({"erro": "Sessão não encontrada"}), 404
    try:
        dialogos = tg.listar_dialogos(sessao["session_file"], sessao["api_id"], sessao["api_hash"])
        ja_cadastrados = {
            r["telegram_id"] for r in query_db(
                "SELECT telegram_id FROM grupos WHERE sessao_id = ?", (sessao_id,)
            )
        }
        for d in dialogos:
            d["ja_cadastrado"] = d["telegram_id"] in ja_cadastrados
        return jsonify({"grupos": dialogos})
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@bp.route("/adicionar-rapido", methods=["POST"])
def adicionar_rapido():
    dados = request.get_json(force=True)
    sessao_id = dados.get("sessao_id")
    telegram_id = dados.get("telegram_id")
    nome = dados.get("nome")
    tipo = dados.get("tipo")

    if not all([sessao_id, telegram_id, nome]):
        return jsonify({"erro": "Dados incompletos"}), 400

    try:
        execute_db(
            "INSERT INTO grupos (sessao_id, telegram_id, nome, tipo) VALUES (?, ?, ?, ?)",
            (sessao_id, telegram_id, nome, tipo),
        )
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"erro": str(e)}), 400


@bp.route("/<int:grupo_id>/excluir", methods=["POST"])
def excluir(grupo_id):
    db = get_db()
    db.execute("DELETE FROM grupos WHERE id = ?", (grupo_id,))
    db.commit()
    flash("Grupo removido.", "sucesso")
    return redirect(url_for("grupos.listar"))
