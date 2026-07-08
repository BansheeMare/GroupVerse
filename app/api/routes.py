from flask import Blueprint, request, jsonify, g, url_for

from .. import models
from ..auth.utils import login_required

bp = Blueprint("api", __name__, url_prefix="/api")


def _serializar_grupo(grupo):
    return {
        "id": grupo["id"],
        "nome": grupo["nome"],
        "descricao_curta": grupo["descricao_curta"],
        "plataforma": grupo["plataforma"],
        "banner_url": grupo["banner_url"],
        "imagem_url": grupo["imagem_url"],
        "categoria_nome": grupo["categoria_nome"],
        "prioridade": grupo["prioridade"],
        "visualizacoes": grupo["visualizacoes"],
        "tags": [t["nome"] for t in grupo["tags"]],
        "url": url_for("main.grupo_detalhe", grupo_id=grupo["id"]),
        "url_entrar": url_for("main.grupo_entrar", grupo_id=grupo["id"]),
    }


@bp.route("/buscar")
def buscar():
    busca = request.args.get("q", "").strip()
    categoria_id = request.args.get("categoria", type=int)
    plataforma = request.args.get("plataforma") or None
    tag = request.args.get("tag") or None
    pagina = request.args.get("pagina", 1, type=int)
    por_pagina = request.args.get("por_pagina", 12, type=int)
    por_pagina = min(max(por_pagina, 1), 48)

    total = models.count_grupos(busca=busca, categoria_id=categoria_id, plataforma=plataforma, tag=tag)
    offset = max(0, (pagina - 1) * por_pagina)
    grupos = models.list_grupos(
        busca=busca, categoria_id=categoria_id, plataforma=plataforma, tag=tag,
        limit=por_pagina, offset=offset,
    )

    models.registrar_pesquisa(
        termo=busca, categoria_id=categoria_id, plataforma=plataforma, resultados=total,
        usuario_id=g.user["id"] if g.get("user") else None,
    )

    total_paginas = max(1, (total + por_pagina - 1) // por_pagina)

    return jsonify({
        "grupos": [_serializar_grupo(gr) for gr in grupos],
        "total": total,
        "pagina": pagina,
        "total_paginas": total_paginas,
    })


@bp.route("/grupo/<int:grupo_id>/favoritar", methods=["POST"])
@login_required
def favoritar(grupo_id):
    grupo = models.get_grupo(grupo_id)
    if not grupo:
        return jsonify({"erro": "Grupo não encontrado."}), 404
    ativo = models.toggle_favorito(g.user["id"], grupo_id)
    return jsonify({"favorito": ativo})
