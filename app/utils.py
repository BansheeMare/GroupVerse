import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_upload(file_storage):
    """Salva um arquivo enviado com nome único e retorna o caminho relativo (para usar em url_for)."""
    if not file_storage or not file_storage.filename:
        return None
    if not allowed_file(file_storage.filename):
        return None

    ext = secure_filename(file_storage.filename).rsplit(".", 1)[-1].lower()
    nome_unico = f"{uuid.uuid4().hex}.{ext}"
    caminho_absoluto = os.path.join(current_app.config["UPLOAD_FOLDER"], nome_unico)
    file_storage.save(caminho_absoluto)
    return f"uploads/{nome_unico}"


def reais_para_centavos(texto):
    """Converte uma string tipo '19,90' ou '19.90' em centavos (int). Levanta ValueError se inválido."""
    texto = (texto or "").strip().replace("R$", "").strip().replace(".", "").replace(",", ".")
    valor = float(texto)
    if valor < 0:
        raise ValueError("Valor não pode ser negativo")
    return round(valor * 100)


def centavos_para_reais(centavos):
    return f"{(centavos or 0) / 100:.2f}".replace(".", ",")


class Paginacao:
    def __init__(self, pagina, total_itens, por_pagina):
        self.pagina = max(1, pagina)
        self.total_itens = total_itens
        self.por_pagina = por_pagina
        self.total_paginas = max(1, (total_itens + por_pagina - 1) // por_pagina)
        self.pagina = min(self.pagina, self.total_paginas)
        self.offset = (self.pagina - 1) * por_pagina

    @property
    def tem_anterior(self):
        return self.pagina > 1

    @property
    def tem_proxima(self):
        return self.pagina < self.total_paginas
