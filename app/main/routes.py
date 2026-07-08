from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort, current_app

from .forms import GroupForm
from .. import models
from ..auth.utils import login_required, owner_or_staff
from ..utils import save_upload, Paginacao, centavos_para_reais

bp = Blueprint("main", __name__)


@bp.before_app_request
def registrar_acesso():
    # Loga toda navegação de páginas HTML (ignora arquivos estáticos e chamadas de API/ajax).
    if request.path.startswith("/static") or request.path.startswith("/api"):
        return
    if request.method == "GET":
        models.registrar_log(
            "acesso",
            usuario_id=g.user["id"] if g.get("user") else None,
            detalhes=request.path,
        )


@bp.route("/")
def index():
    pagina = request.args.get("pagina", 1, type=int)
    categoria_id = request.args.get("categoria", type=int)
    plataforma = request.args.get("plataforma")
    tag = request.args.get("tag")
    busca = request.args.get("q", "").strip()

    por_pagina = current_app.config["ITENS_POR_PAGINA"]
    total = models.count_grupos(busca=busca, categoria_id=categoria_id, plataforma=plataforma, tag=tag)
    pag = Paginacao(pagina, total, por_pagina)

    grupos = models.list_grupos(
        busca=busca, categoria_id=categoria_id, plataforma=plataforma, tag=tag,
        limit=por_pagina, offset=pag.offset,
    )

    if busca or categoria_id or plataforma or tag:
        models.registrar_pesquisa(
            termo=busca, categoria_id=categoria_id, plataforma=plataforma, resultados=total,
            usuario_id=g.user["id"] if g.get("user") else None,
        )

    categorias = models.list_categorias()
    tags = models.list_tags()

    return render_template(
        "main/index.html",
        grupos=grupos, categorias=categorias, tags=tags, pag=pag,
        filtros=dict(q=busca, categoria=categoria_id, plataforma=plataforma, tag=tag),
    )


@bp.route("/grupo/<int:grupo_id>")
def grupo_detalhe(grupo_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo or (not grupo["aprovado"] and not (g.get("user") and owner_or_staff(grupo, g.user))):
        abort(404)

    models.registrar_visualizacao(grupo_id, usuario_id=g.user["id"] if g.get("user") else None)
    grupo["visualizacoes"] += 1

    relacionados = models.get_grupos_relacionados(grupo)
    favorito = models.is_favorito(g.user["id"], grupo_id) if g.get("user") else False

    return render_template("main/grupo_detalhe.html", grupo=grupo, relacionados=relacionados, favorito=favorito)


@bp.route("/grupo/<int:grupo_id>/entrar")
def grupo_entrar(grupo_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo:
        abort(404)
    models.increment_clicks(grupo_id)
    models.registrar_log(
        "clique", usuario_id=g.user["id"] if g.get("user") else None, detalhes=f"grupo #{grupo_id} - {grupo['nome']}"
    )
    return redirect(grupo["link_convite"])


# ------------------------------------------------------------ Painel do usuário
@bp.route("/painel")
@login_required
def painel():
    grupos = models.list_grupos(dono_id=g.user["id"], apenas_aprovados=False)
    favoritos = models.list_favoritos(g.user["id"])
    return render_template("main/painel.html", grupos=grupos, favoritos=favoritos)


def _preencher_categorias(form):
    form.categoria_id.choices = [(0, "Sem categoria")] + [
        (c["id"], c["nome"]) for c in models.list_categorias()
    ]


@bp.route("/painel/grupo/novo", methods=["GET", "POST"])
@login_required
def grupo_novo():
    form = GroupForm()
    _preencher_categorias(form)

    if form.validate_on_submit():
        banner_url = save_upload(form.banner.data) or ""
        imagem_url = save_upload(form.imagem.data) or ""
        categoria_id = form.categoria_id.data or None
        tags = [t for t in form.tags.data.split(",")] if form.tags.data else []

        grupo_id = models.create_grupo(
            nome=form.nome.data.strip(),
            descricao=form.descricao.data.strip(),
            descricao_curta=form.descricao_curta.data.strip(),
            plataforma=form.plataforma.data,
            link_convite=form.link_convite.data.strip(),
            banner_url=banner_url,
            imagem_url=imagem_url,
            categoria_id=categoria_id,
            dono_id=g.user["id"],
            prioridade=0,
        )
        models.set_group_tags(grupo_id, tags)
        flash("Grupo cadastrado com sucesso!", "success")
        return redirect(url_for("main.painel"))

    return render_template("main/grupo_form.html", form=form, titulo="Novo grupo", grupo=None)


@bp.route("/painel/grupo/<int:grupo_id>/editar", methods=["GET", "POST"])
@login_required
def grupo_editar(grupo_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo:
        abort(404)
    if not owner_or_staff(grupo, g.user):
        abort(403)

    form = GroupForm(data={
        "nome": grupo["nome"],
        "descricao_curta": grupo["descricao_curta"],
        "descricao": grupo["descricao"],
        "plataforma": grupo["plataforma"],
        "link_convite": grupo["link_convite"],
        "categoria_id": grupo["categoria_id"] or 0,
        "tags": ", ".join(t["nome"] for t in grupo["tags"]),
    })
    _preencher_categorias(form)

    if form.validate_on_submit():
        banner_url = save_upload(form.banner.data) or grupo["banner_url"]
        imagem_url = save_upload(form.imagem.data) or grupo["imagem_url"]
        categoria_id = form.categoria_id.data or None
        tags = [t for t in form.tags.data.split(",")] if form.tags.data else []

        models.update_grupo(
            grupo_id,
            nome=form.nome.data.strip(),
            descricao=form.descricao.data.strip(),
            descricao_curta=form.descricao_curta.data.strip(),
            plataforma=form.plataforma.data,
            link_convite=form.link_convite.data.strip(),
            banner_url=banner_url,
            imagem_url=imagem_url,
            categoria_id=categoria_id,
        )
        models.set_group_tags(grupo_id, tags)
        flash("Grupo atualizado com sucesso!", "success")
        return redirect(url_for("main.painel"))

    return render_template("main/grupo_form.html", form=form, titulo="Editar grupo", grupo=grupo)


@bp.route("/painel/grupo/<int:grupo_id>/excluir", methods=["POST"])
@login_required
def grupo_excluir(grupo_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo:
        abort(404)
    if not owner_or_staff(grupo, g.user):
        abort(403)
    models.delete_grupo(grupo_id)
    flash("Grupo excluído.", "info")
    return redirect(url_for("main.painel"))


# ------------------------------------------------------------ Visibilidade paga (impulsionar grupo)
@bp.route("/painel/grupo/<int:grupo_id>/impulsionar")
@login_required
def grupo_impulsionar(grupo_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo:
        abort(404)
    if not owner_or_staff(grupo, g.user):
        abort(403)

    planos = models.list_planos(apenas_ativos=True)
    compras_ativas = [
        c for c in models.list_compras(grupo_id=grupo_id, status="aprovado") if not c["removido"]
    ]
    return render_template(
        "main/impulsionar.html",
        grupo=grupo, planos=planos, compras_ativas=compras_ativas,
        centavos_para_reais=centavos_para_reais,
    )


@bp.route("/painel/grupo/<int:grupo_id>/impulsionar/<int:plano_id>", methods=["POST"])
@login_required
def grupo_comprar_visibilidade(grupo_id, plano_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo:
        abort(404)
    if not owner_or_staff(grupo, g.user):
        abort(403)

    plano = models.get_plano(plano_id)
    if not plano or not plano["ativo"]:
        flash("Esse plano não está mais disponível.", "error")
        return redirect(url_for("main.grupo_impulsionar", grupo_id=grupo_id))

    compra_id = models.create_compra(grupo_id=grupo_id, usuario_id=g.user["id"], plano=plano)
    return redirect(url_for("main.compra_checkout", compra_id=compra_id))


@bp.route("/painel/compras")
@login_required
def minhas_compras():
    lista = models.list_compras(usuario_id=g.user["id"])
    return render_template("main/minhas_compras.html", compras=lista, centavos_para_reais=centavos_para_reais)


@bp.route("/painel/compra/<int:compra_id>/checkout")
@login_required
def compra_checkout(compra_id):
    compra = models.get_compra(compra_id)
    if not compra:
        abort(404)
    if compra["usuario_id"] != g.user["id"] and g.user["role"] not in ("admin", "moderador"):
        abort(403)
    return render_template("main/checkout.html", compra=compra, centavos_para_reais=centavos_para_reais)


@bp.route("/painel/compra/<int:compra_id>/cancelar", methods=["POST"])
@login_required
def compra_cancelar(compra_id):
    compra = models.get_compra(compra_id)
    if not compra:
        abort(404)
    if compra["usuario_id"] != g.user["id"]:
        abort(403)
    models.cancelar_compra(compra_id)
    flash("Pedido cancelado.", "info")
    return redirect(url_for("main.minhas_compras"))
