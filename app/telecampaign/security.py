from flask import g, redirect, url_for, flash, request, abort


def restringir_telecampaign():
    # Mesma regra de acesso do restante do painel administrativo: só quem
    # já está logado como admin ou moderador pode usar o TeleCampaign.
    if g.get("user") is None:
        flash("Você precisa entrar para acessar o painel administrativo.", "warning")
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] not in ("admin", "moderador"):
        abort(403)
