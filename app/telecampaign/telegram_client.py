"""
Camada de integração com o Telethon.

Todas as funções aqui são "async" e possuem uma versão síncrona (run_async)
para serem chamadas de dentro das rotas Flask, que são síncronas por padrão.
"""
import asyncio
import os

from flask import current_app
from telethon import TelegramClient
from telethon.errors import (
    SessionPasswordNeededError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    FloodWaitError,
)
from telethon.tl.types import Channel, Chat


def run_async(coro):
    """Executa uma coroutine em um novo event loop (seguro para uso em rotas Flask)."""
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def session_path(session_file: str) -> str:
    return os.path.join(current_app.config["TELECAMPAIGN_SESSIONS_DIR"], session_file)


def build_client(session_file: str, api_id: str, api_hash: str) -> TelegramClient:
    return TelegramClient(session_path(session_file), int(api_id), api_hash)


# ---------------------------------------------------------------------------
# Fluxo de autenticação (login) de uma sessão
# ---------------------------------------------------------------------------

async def _enviar_codigo(session_file, api_id, api_hash, telefone):
    client = build_client(session_file, api_id, api_hash)
    await client.connect()
    sent = await client.send_code_request(telefone)
    await client.disconnect()
    return sent.phone_code_hash


async def _confirmar_codigo(session_file, api_id, api_hash, telefone, codigo, phone_code_hash):
    client = build_client(session_file, api_id, api_hash)
    await client.connect()
    try:
        await client.sign_in(phone=telefone, code=codigo, phone_code_hash=phone_code_hash)
        resultado = {"status": "ativa"}
    except SessionPasswordNeededError:
        resultado = {"status": "aguardando_senha"}
    except (PhoneCodeInvalidError, PhoneCodeExpiredError) as e:
        resultado = {"status": "erro", "erro": str(e)}
    finally:
        await client.disconnect()
    return resultado


async def _confirmar_senha(session_file, api_id, api_hash, senha):
    client = build_client(session_file, api_id, api_hash)
    await client.connect()
    try:
        await client.sign_in(password=senha)
        resultado = {"status": "ativa"}
    except Exception as e:
        resultado = {"status": "erro", "erro": str(e)}
    finally:
        await client.disconnect()
    return resultado


def enviar_codigo(session_file, api_id, api_hash, telefone):
    return run_async(_enviar_codigo(session_file, api_id, api_hash, telefone))


def confirmar_codigo(session_file, api_id, api_hash, telefone, codigo, phone_code_hash):
    return run_async(_confirmar_codigo(session_file, api_id, api_hash, telefone, codigo, phone_code_hash))


def confirmar_senha(session_file, api_id, api_hash, senha):
    return run_async(_confirmar_senha(session_file, api_id, api_hash, senha))


# ---------------------------------------------------------------------------
# Grupos
# ---------------------------------------------------------------------------

async def _listar_dialogos(session_file, api_id, api_hash):
    client = build_client(session_file, api_id, api_hash)
    await client.connect()
    grupos = []
    try:
        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            if isinstance(entity, Channel) or isinstance(entity, Chat):
                if getattr(entity, "broadcast", False):
                    tipo = "channel"
                elif getattr(entity, "megagroup", False):
                    tipo = "supergroup"
                else:
                    tipo = "group"
                grupos.append({
                    "telegram_id": str(dialog.id),
                    "nome": dialog.name,
                    "tipo": tipo,
                })
    finally:
        await client.disconnect()
    return grupos


def listar_dialogos(session_file, api_id, api_hash):
    return run_async(_listar_dialogos(session_file, api_id, api_hash))


async def _buscar_entidade_por_id(session_file, api_id, api_hash, telegram_id):
    client = build_client(session_file, api_id, api_hash)
    await client.connect()
    try:
        entity = await client.get_entity(int(telegram_id))
        nome = getattr(entity, "title", None) or getattr(entity, "username", None) or str(telegram_id)
        return {"telegram_id": str(telegram_id), "nome": nome}
    finally:
        await client.disconnect()


def buscar_entidade_por_id(session_file, api_id, api_hash, telegram_id):
    return run_async(_buscar_entidade_por_id(session_file, api_id, api_hash, telegram_id))


# ---------------------------------------------------------------------------
# Envio de mensagens
# ---------------------------------------------------------------------------

async def _enviar_mensagem(session_file, api_id, api_hash, telegram_id, texto):
    client = build_client(session_file, api_id, api_hash)
    await client.connect()
    try:
        await client.send_message(int(telegram_id), texto)
    finally:
        await client.disconnect()


def enviar_mensagem(session_file, api_id, api_hash, telegram_id, texto):
    return run_async(_enviar_mensagem(session_file, api_id, api_hash, telegram_id, texto))
