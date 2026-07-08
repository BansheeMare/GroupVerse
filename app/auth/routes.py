from flask import Blueprint, render_template, redirect, url_for, session, flash, request, g
from werkzeug.security import check_password_hash, generate_password_hash

from .forms import LoginForm, RegisterForm
from .. import models

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/entrar", methods=["GET", "POST"])
def login():
    if g.get("user"):
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        identificador = form.username.data.strip()
        senha = form.password.data

        user = models.get_user_by_username(identificador) or models.get_user_by_email(identificador)

        erro = None
        if user is None:
            erro = "Usuário ou senha incorretos."
        elif not check_password_hash(user["password_hash"], senha):
            erro = "Usuário ou senha incorretos."
        elif not user["ativo"]:
            erro = "Esta conta foi desativada. Contate um administrador."

        if erro is None:
            session.clear()
            session["user_id"] = user["id"]
            if form.lembrar.data:
                session.permanent = True
            models.registrar_log("login", usuario_id=user["id"], detalhes=f"login de {user['username']}")
            flash(f"Bem-vindo de volta, {user['username']}!", "success")
            destino = request.args.get("next") or url_for("main.index")
            return redirect(destino)

        flash(erro, "error")

    return render_template("auth/login.html", form=form)


@bp.route("/cadastro", methods=["GET", "POST"])
def register():
    if g.get("user"):
        return redirect(url_for("main.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()

        erro = None
        if models.get_user_by_username(username):
            erro = "Este nome de usuário já está em uso."
        elif models.get_user_by_email(email):
            erro = "Este e-mail já está cadastrado."

        if erro is None:
            senha_hash = generate_password_hash(form.password.data)
            user_id = models.create_user(username, email, senha_hash, role="usuario")
            models.registrar_log("cadastro", usuario_id=user_id, detalhes=f"novo usuário {username}")
            session.clear()
            session["user_id"] = user_id
            flash("Conta criada com sucesso! Bem-vindo(a).", "success")
            return redirect(url_for("main.index"))

        flash(erro, "error")

    return render_template("auth/register.html", form=form)


@bp.route("/sair")
def logout():
    if g.get("user"):
        models.registrar_log("logout", usuario_id=g.user["id"], detalhes="logout")
    session.clear()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.index"))
