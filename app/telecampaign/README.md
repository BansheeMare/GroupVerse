# TeleCampaign

Painel Flask + Telethon + SQLite3 para automatizar o envio de mensagens agendadas em grupos do Telegram.

## Stack

- Flask (blueprints, sem ORM)
- SQLite3 (SQL puro)
- Telethon (sessões, listagem de diálogos e envio de mensagens)
- APScheduler (verifica a cada minuto se há mensagens para disparar)
- HTML/CSS/JS puro com tema escuro (azul)

## Como rodar

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Acesse `http://localhost:5000`.

O banco SQLite é criado automaticamente em `instance/telecampaign.db` na primeira execução,
e as sessões do Telethon (arquivos `.session`) ficam em `sessions/`.

## Fluxo de uso

1. **Sessões** → conecte uma conta do Telegram informando API ID, API Hash (obtidos em
   `my.telegram.org`) e telefone. Você receberá um código pelo próprio Telegram (e, se a conta
   tiver verificação em duas etapas, também será pedida a senha).
2. **Grupos** → com uma sessão ativa, adicione grupos digitando o ID do Telegram diretamente ou
   clicando em "Escolher em uma lista de grupos" para ver os diálogos daquela conta.
3. **Campanhas** → crie uma campanha escolhendo um grupo e uma sessão de envio, e adicione uma ou
   mais mensagens, cada uma com seu próprio horário. Marque "Repetir diariamente" para que a
   mensagem seja reenviada todos os dias nesse horário; sem a marcação, ela é enviada uma única vez
   e desativada automaticamente.
4. **Dashboard** → acompanha o número de campanhas, leads capturados (valor simulado por enquanto,
   pronto para ser conectado a uma fonte real depois) e mensagens enviadas com sucesso/erro.

## Observações técnicas

- O agendador (`scheduler.py`) roda em background dentro do próprio processo Flask, checando a
  cada minuto se alguma mensagem bate com o horário atual. Para produção com múltiplos workers
  (gunicorn com vários processos, por exemplo), rode o agendador em um processo único e separado
  para evitar disparos duplicados.
- Os arquivos de sessão do Telethon (`sessions/*.session`) contêm credenciais sensíveis de acesso
  à conta do Telegram — nunca versione essa pasta (já está no `.gitignore`).
- Todo o acesso ao banco é feito com SQL puro via `sqlite3`, seguindo o padrão do restante dos seus
  projetos.
