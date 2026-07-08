import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao-92f1a7")
    DATABASE = os.path.join(BASE_DIR, "instance", "gruposhub.db")
    SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024  # 6 MB

    WTF_CSRF_TIME_LIMIT = None  # token não expira por tempo de sessão
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    ITENS_POR_PAGINA = 12

    # ------------------------------------------------------------ TeleCampaign
    # Banco e sessões do Telethon ficam isolados do restante do site.
    TELECAMPAIGN_DATABASE = os.path.join(BASE_DIR, "telecampaign", "instance", "telecampaign.db")
    TELECAMPAIGN_SESSIONS_DIR = os.path.join(BASE_DIR, "telecampaign", "sessions")
    TELECAMPAIGN_SCHEMA_PATH = os.path.join(BASE_DIR, "telecampaign", "schema.sql")
