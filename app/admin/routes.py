from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort

from .forms import CategoriaForm, TagForm, PrioridadeForm, UsuarioRoleForm, PlanoVisibilidadeForm
from .. import models
from ..auth.utils import roles_required
from ..utils import reais_para_centavos, centavos_para_reais

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
def restringir_admin():
    # Toda rota /admin exige ao menos nível moderador (algumas ações abaixo exigem admin).
    if g.get("user") is None:
        flash("Você precisa entrar para acessar o painel administrativo.", "warning")
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] not in ("admin", "moderador"):
        abort(403)


@bp.route("/")
@roles_required("admin", "moderador")
def dashboard():
    metricas = models.metricas_gerais()
    return render_template("admin/dashboard.html", metricas=metricas)


# ------------------------------------------------------------ Usuários (somente admin)
@bp.route("/usuarios")
@roles_required("admin")
def usuarios():
    lista = models.list_users()
    return render_template("admin/usuarios.html", usuarios=lista, form=UsuarioRoleForm())


@bp.route("/usuarios/<int:user_id>/role", methods=["POST"])
@roles_required("admin")
def usuario_role(user_id):
    form = UsuarioRoleForm()
    if form.validate_on_submit():
        models.update_user_role(user_id, form.role.data)
        flash("Nível de acesso atualizado.", "success")
    return redirect(url_for("admin.usuarios"))


@bp.route("/usuarios/<int:user_id>/status", methods=["POST"])
@roles_required("admin")
def usuario_status(user_id):
    ativo = request.form.get("ativo") == "1"
    models.set_user_active(user_id, ativo)
    flash("Status do usuário atualizado.", "success")
    return redirect(url_for("admin.usuarios"))


@bp.route("/usuarios/<int:user_id>/excluir", methods=["POST"])
@roles_required("admin")
def usuario_excluir(user_id):
    if user_id == g.user["id"]:
        flash("Você não pode excluir sua própria conta por aqui.", "error")
        return redirect(url_for("admin.usuarios"))
    models.delete_user(user_id)
    flash("Usuário excluído.", "info")
    return redirect(url_for("admin.usuarios"))


# ------------------------------------------------------------ Grupos (admin + moderador)
@bp.route("/grupos")
@roles_required("admin", "moderador")
def grupos():
    lista = models.list_grupos(apenas_aprovados=False)
    return render_template("admin/grupos.html", grupos=lista, form=PrioridadeForm())


@bp.route("/grupos/<int:grupo_id>/prioridade", methods=["POST"])
@roles_required("admin", "moderador")
def grupo_prioridade(grupo_id):
    form = PrioridadeForm()
    if form.validate_on_submit():
        models.update_grupo_prioridade(grupo_id, form.prioridade.data)
        flash("Prioridade atualizada.", "success")
    return redirect(url_for("admin.grupos"))


@bp.route("/grupos/<int:grupo_id>/aprovacao", methods=["POST"])
@roles_required("admin", "moderador")
def grupo_aprovacao(grupo_id):
    aprovado = request.form.get("aprovado") == "1"
    models.set_grupo_aprovado(grupo_id, aprovado)
    flash("Status de aprovação atualizado.", "success")
    return redirect(url_for("admin.grupos"))


@bp.route("/grupos/<int:grupo_id>/excluir", methods=["POST"])
@roles_required("admin", "moderador")
def grupo_excluir(grupo_id):
    models.delete_grupo(grupo_id)
    flash("Grupo excluído.", "info")
    return redirect(url_for("admin.grupos"))


# ------------------------------------------------------------ Categorias (admin)
@bp.route("/categorias", methods=["GET", "POST"])
@roles_required("admin")
def categorias():
    form = CategoriaForm()
    if form.validate_on_submit():
        try:
            models.create_categoria(form.nome.data.strip())
            flash("Categoria criada.", "success")
        except Exception:
            flash("Já existe uma categoria com esse nome.", "error")
        return redirect(url_for("admin.categorias"))
    lista = models.list_categorias()
    return render_template("admin/categorias.html", categorias=lista, form=form)


@bp.route("/categorias/<int:categoria_id>/editar", methods=["POST"])
@roles_required("admin")
def categoria_editar(categoria_id):
    nome = request.form.get("nome", "").strip()
    if nome:
        models.update_categoria(categoria_id, nome)
        flash("Categoria atualizada.", "success")
    return redirect(url_for("admin.categorias"))


@bp.route("/categorias/<int:categoria_id>/excluir", methods=["POST"])
@roles_required("admin")
def categoria_excluir(categoria_id):
    models.delete_categoria(categoria_id)
    flash("Categoria excluída.", "info")
    return redirect(url_for("admin.categorias"))


# ------------------------------------------------------------ Tags (admin)
@bp.route("/tags", methods=["GET", "POST"])
@roles_required("admin")
def tags():
    form = TagForm()
    if form.validate_on_submit():
        try:
            models.create_tag(form.nome.data.strip())
            flash("Tag criada.", "success")
        except Exception:
            flash("Já existe uma tag com esse nome.", "error")
        return redirect(url_for("admin.tags"))
    lista = models.list_tags()
    return render_template("admin/tags.html", tags=lista, form=form)


@bp.route("/tags/<int:tag_id>/editar", methods=["POST"])
@roles_required("admin")
def tag_editar(tag_id):
    nome = request.form.get("nome", "").strip()
    if nome:
        models.update_tag(tag_id, nome)
        flash("Tag atualizada.", "success")
    return redirect(url_for("admin.tags"))


@bp.route("/tags/<int:tag_id>/excluir", methods=["POST"])
@roles_required("admin")
def tag_excluir(tag_id):
    models.delete_tag(tag_id)
    flash("Tag excluída.", "info")
    return redirect(url_for("admin.tags"))


# ------------------------------------------------------------ Planos de visibilidade (admin)
@bp.route("/planos", methods=["GET", "POST"])
@roles_required("admin")
def planos():
    form = PlanoVisibilidadeForm()
    if form.validate_on_submit():
        try:
            preco_centavos = reais_para_centavos(form.preco_reais.data)
            models.create_plano(
                nome=form.nome.data.strip(),
                descricao=(form.descricao.data or "").strip(),
                visibilidade=form.visibilidade.data,
                duracao_dias=form.duracao_dias.data,
                preco_centavos=preco_centavos,
            )
            flash("Plano de visibilidade criado.", "success")
        except ValueError:
            flash("Preço inválido. Use um formato como 19,90.", "error")
        return redirect(url_for("admin.planos"))

    lista = models.list_planos()
    return render_template("admin/planos.html", planos=lista, form=form, centavos_para_reais=centavos_para_reais)


@bp.route("/planos/<int:plano_id>/editar", methods=["POST"])
@roles_required("admin")
def plano_editar(plano_id):
    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    visibilidade = request.form.get("visibilidade", type=int)
    duracao_dias = request.form.get("duracao_dias", type=int)
    preco_reais = request.form.get("preco_reais", "")

    if not nome or not visibilidade or not duracao_dias:
        flash("Preencha nome, visibilidade e duração corretamente.", "error")
        return redirect(url_for("admin.planos"))

    try:
        preco_centavos = reais_para_centavos(preco_reais)
    except ValueError:
        flash("Preço inválido. Use um formato como 19,90.", "error")
        return redirect(url_for("admin.planos"))

    models.update_plano(plano_id, nome, descricao, visibilidade, duracao_dias, preco_centavos)
    flash("Plano atualizado.", "success")
    return redirect(url_for("admin.planos"))


@bp.route("/planos/<int:plano_id>/status", methods=["POST"])
@roles_required("admin")
def plano_status(plano_id):
    ativo = request.form.get("ativo") == "1"
    models.set_plano_ativo(plano_id, ativo)
    flash("Status do plano atualizado.", "success")
    return redirect(url_for("admin.planos"))


@bp.route("/planos/<int:plano_id>/excluir", methods=["POST"])
@roles_required("admin")
def plano_excluir(plano_id):
    try:
        models.delete_plano(plano_id)
        flash("Plano excluído.", "info")
    except Exception:
        flash("Não é possível excluir um plano que já possui compras associadas. Desative-o em vez disso.", "error")
    return redirect(url_for("admin.planos"))


# ------------------------------------------------------------ Compras de visibilidade (admin + moderador)
@bp.route("/compras")
@roles_required("admin", "moderador")
def compras():
    status = request.args.get("status") or None
    lista = models.list_compras(status=status)
    return render_template("admin/compras.html", compras=lista, status=status)


@bp.route("/compras/<int:compra_id>/aprovar", methods=["POST"])
@roles_required("admin", "moderador")
def compra_aprovar(compra_id):
    compra = models.get_compra(compra_id)
    if not compra:
        abort(404)
    if compra["status"] != "pendente":
        flash("Esse pedido já foi processado.", "warning")
        return redirect(url_for("admin.compras"))

    models.aprovar_compra(compra_id)
    flash(
        f"Pagamento aprovado! +{compra['visibilidade']} de visibilidade aplicado ao grupo "
        f"\"{compra['grupo_nome']}\" por {compra['duracao_dias']} dia(s).",
        "success",
    )
    return redirect(url_for("admin.compras"))


@bp.route("/compras/<int:compra_id>/recusar", methods=["POST"])
@roles_required("admin", "moderador")
def compra_recusar(compra_id):
    models.recusar_compra(compra_id)
    flash("Pedido recusado.", "info")
    return redirect(url_for("admin.compras"))


# ------------------------------------------------------------ Logs (admin + moderador)
@bp.route("/logs")
@roles_required("admin", "moderador")
def logs():
    tipo = request.args.get("tipo") or None
    lista = models.logs_recentes(limite=200, tipo=tipo)
    buscas = models.pesquisas_recentes(limite=100)
    return render_template("admin/logs.html", logs=lista, buscas=buscas, tipo=tipo)
