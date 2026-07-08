import sqlite3
from datetime import datetime

import click
from flask import current_app, g


def get_db():
    """Retorna a conexão SQLite3 do contexto da requisição atual."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    """Executa um SELECT parametrizado e retorna linha(s)."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """Executa INSERT/UPDATE/DELETE parametrizado e faz commit."""
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    last_id = cur.lastrowid
    cur.close()
    return last_id


def init_db():
    db = get_db()
    with open(current_app.config["SCHEMA_PATH"], "r", encoding="utf-8") as f:
        db.executescript(f.read())

from werkzeug.security import generate_password_hash
def seed_db():
    """Popula o banco com dados iniciais (admin, categorias, tags, grupos de exemplo)."""
    

    db = get_db()

    admin_hash = generate_password_hash("vhcc1227")
    db.execute(
        "INSERT INTO usuarios (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
        ("Ragnarok", "admin@groupsverse.local", admin_hash, "admin"),
    )

    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)


@click.command("init-db")
def init_db_command():
    """Comando CLI: flask --app app init-db"""
    init_db()
    click.echo("Banco de dados inicializado e populado com dados de exemplo.")


def now_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
