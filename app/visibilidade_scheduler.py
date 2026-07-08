"""
Agendador do sistema de visibilidade paga.

A soma da visibilidade acontece na hora (quando o pedido é aprovado, veja
models.aprovar_compra). Este scheduler cuida apenas do outro lado: checar
periodicamente se algum pedido aprovado já passou do prazo (fim_em) e, nesse
caso, remover a visibilidade concedida da prioridade do grupo.

Roda em background com APScheduler, no mesmo estilo do scheduler do
TeleCampaign (app/telecampaign/scheduler.py).
"""
from apscheduler.schedulers.background import BackgroundScheduler

_scheduler = None


def _checar_expiracoes(app):
    """Roda a cada minuto: procura compras vencidas e remove a visibilidade concedida."""
    with app.app_context():
        from . import models

        for compra in models.compras_vencidas_para_remover():
            models.remover_visibilidade_compra(compra["id"])


def init_scheduler(app):
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        lambda: _checar_expiracoes(app),
        "interval",
        minutes=1,
        id="visibilidade_checar_expiracoes",
        replace_existing=True,
    )
    _scheduler.start()
    return _scheduler
