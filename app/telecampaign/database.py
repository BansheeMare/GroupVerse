import os
import sqlite3

from flask import current_app, g

# Usa uma chave própria em `g` (g.telecampaign_db) para não colidir com a
# conexão SQLite do site principal (g.db), já que os dois módulos convivem
# no mesmo processo Flask.


def get_db():
    if "telecampaign_db" not in g:
        g.telecampaign_db = sqlite3.connect(
            current_app.config["TELECAMPAIGN_DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.telecampaign_db.row_factory = sqlite3.Row
        g.telecampaign_db.execute("PRAGMA foreign_keys = ON")
    return g.telecampaign_db


def close_db(e=None):
    db = g.pop("telecampaign_db", None)
    if db is not None:
        db.close()


def init_db(app):
    with app.app_context():
        db = get_db()
        with open(app.config["TELECAMPAIGN_SCHEMA_PATH"], "r", encoding="utf-8") as f:
            db.executescript(f.read())
        db.commit()


def query_db(query, args=(), one=False):
    db = get_db()
    cur = db.execute(query, args)
    rv = cur.fetchall()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur.lastrowid


def init_app(app):
    app.teardown_appcontext(close_db)
    os.makedirs(os.path.dirname(app.config["TELECAMPAIGN_DATABASE"]), exist_ok=True)
    os.makedirs(app.config["TELECAMPAIGN_SESSIONS_DIR"], exist_ok=True)
    if not os.path.exists(app.config["TELECAMPAIGN_DATABASE"]):
        init_db(app)
    else:
        # garante que tabelas novas sejam criadas se o schema mudar
        init_db(app)
