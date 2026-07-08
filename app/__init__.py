import os

from flask import Flask, render_template, g
from flask_wtf import CSRFProtect

from .config import Config
from . import db as db_module

csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    csrf.init_app(app)
    db_module.init_app(app)

    # Inicializa o banco automaticamente na primeira execução
    with app.app_context():
        db_path = app.config["DATABASE"]
        if not os.path.exists(db_path):
            db_module.init_db()
            db_module.seed_db()

    from .auth.utils import load_logged_in_user
    app.before_request(load_logged_in_user)

    from .auth.routes import bp as auth_bp
    from .main.routes import bp as main_bp
    from .admin.routes import bp as admin_bp
    from .api.routes import bp as api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # ------------------------------------------------------------ TeleCampaign
    # Ferramenta de automação de mensagens no Telegram, incluída dentro do
    # painel administrativo (acesso restrito a admin/moderador).
    from .telecampaign import database as telecampaign_db
    from .telecampaign.scheduler import init_scheduler as init_telecampaign_scheduler
    from .telecampaign.blueprints.dashboard import bp as tc_dashboard_bp
    from .telecampaign.blueprints.campanhas import bp as tc_campanhas_bp
    from .telecampaign.blueprints.grupos import bp as tc_grupos_bp
    from .telecampaign.blueprints.sessoes import bp as tc_sessoes_bp

    telecampaign_db.init_app(app)

    app.register_blueprint(tc_dashboard_bp, url_prefix="/admin/telecampaign")
    app.register_blueprint(tc_campanhas_bp, url_prefix="/admin/telecampaign/campanhas")
    app.register_blueprint(tc_grupos_bp, url_prefix="/admin/telecampaign/grupos")
    app.register_blueprint(tc_sessoes_bp, url_prefix="/admin/telecampaign/sessoes")

    # O TeleCampaign usa formulários HTML simples (sem token CSRF do Flask-WTF),
    # igual ao app original standalone — fica isolado atrás do login admin/moderador.
    csrf.exempt(tc_dashboard_bp)
    csrf.exempt(tc_campanhas_bp)
    csrf.exempt(tc_grupos_bp)
    csrf.exempt(tc_sessoes_bp)

    @app.template_filter("status_label")
    def status_label(status):
        labels = {
            "ativa": "Ativa",
            "pausada": "Pausada",
            "finalizada": "Finalizada",
            "pendente": "Pendente",
            "aguardando_codigo": "Aguardando código",
            "aguardando_senha": "Aguardando senha",
            "erro": "Erro",
        }
        return labels.get(status, status)

    from .visibilidade_scheduler import init_scheduler as init_visibilidade_scheduler

    if not app.config.get("TESTING"):
        init_telecampaign_scheduler(app)
        init_visibilidade_scheduler(app)

    @app.context_processor
    def inject_globals():
        from . import models
        return dict(
            current_user=g.get("user"),
            todas_categorias=models.list_categorias(),
        )

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        return render_template("errors/413.html"), 413

    @app.template_filter("data_br")
    def data_br(value):
        if not value:
            return ""
        try:
            from datetime import datetime
            dt = datetime.strptime(str(value)[:19], "%Y-%m-%d %H:%M:%S")
            return dt.strftime("%d/%m/%Y %H:%M")
        except Exception:
            return value

    @app.template_filter("plataforma_nome")
    def plataforma_nome(value):
        return {"discord": "Discord", "telegram": "Telegram", "whatsapp": "WhatsApp"}.get(value, value)

    return app
