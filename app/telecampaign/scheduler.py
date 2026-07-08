import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from . import telegram_client as tg
from .database import get_db

_scheduler = None


def _checar_mensagens(app):
    """Roda a cada minuto: procura mensagens cujo horário bateu com o minuto atual."""
    with app.app_context():
        db = get_db()
        agora = datetime.datetime.now()
        hora_atual = agora.strftime("%H:%M")
        hoje = agora.date().isoformat()

        mensagens = db.execute(
            """
            SELECT m.id, m.texto, m.repetir_diariamente, m.ultimo_envio_data,
                   c.id AS campanha_id, c.status AS campanha_status,
                   g.telegram_id AS grupo_telegram_id,
                   s.session_file, s.api_id, s.api_hash, s.status AS sessao_status
            FROM mensagens m
            JOIN campanhas c ON c.id = m.campanha_id
            JOIN grupos g ON g.id = c.grupo_id
            JOIN sessoes s ON s.id = c.sessao_id
            WHERE m.ativo = 1
              AND m.horario = ?
              AND c.status = 'ativa'
              AND (m.ultimo_envio_data IS NULL OR m.ultimo_envio_data != ?)
            """,
            (hora_atual, hoje),
        ).fetchall()

        for msg in mensagens:
            if msg["sessao_status"] != "ativa":
                db.execute(
                    "INSERT INTO logs_envio (campanha_id, mensagem_id, status, detalhe) VALUES (?, ?, 'erro', ?)",
                    (msg["campanha_id"], msg["id"], "Sessão não está ativa"),
                )
                db.commit()
                continue

            try:
                tg.enviar_mensagem(
                    msg["session_file"], msg["api_id"], msg["api_hash"],
                    msg["grupo_telegram_id"], msg["texto"],
                )
                db.execute(
                    "INSERT INTO logs_envio (campanha_id, mensagem_id, status) VALUES (?, ?, 'sucesso')",
                    (msg["campanha_id"], msg["id"]),
                )
                # marca a data do último envio; se não repete diariamente, desativa
                if msg["repetir_diariamente"]:
                    db.execute(
                        "UPDATE mensagens SET ultimo_envio_data = ? WHERE id = ?",
                        (hoje, msg["id"]),
                    )
                else:
                    db.execute(
                        "UPDATE mensagens SET ultimo_envio_data = ?, ativo = 0 WHERE id = ?",
                        (hoje, msg["id"]),
                    )
            except Exception as e:
                db.execute(
                    "INSERT INTO logs_envio (campanha_id, mensagem_id, status, detalhe) VALUES (?, ?, 'erro', ?)",
                    (msg["campanha_id"], msg["id"], str(e)),
                )
            db.commit()


def init_scheduler(app):
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        _checar_mensagens, "interval", minutes=1, args=[app], next_run_time=datetime.datetime.now()
    )
    _scheduler.start()
    return _scheduler
