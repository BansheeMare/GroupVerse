from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, SelectField, IntegerField
from wtforms.validators import DataRequired, Length, URL, Optional, NumberRange


class GroupForm(FlaskForm):
    nome = StringField("Nome do grupo", validators=[DataRequired(), Length(min=3, max=120)])
    descricao_curta = StringField(
        "Descrição curta (aparece no card)", validators=[DataRequired(), Length(min=5, max=160)]
    )
    descricao = TextAreaField("Descrição completa", validators=[DataRequired(), Length(min=10, max=4000)])
    plataforma = SelectField(
        "Plataforma",
        choices=[("discord", "Discord"), ("telegram", "Telegram"), ("whatsapp", "WhatsApp")],
        validators=[DataRequired()],
    )
    link_convite = StringField("Link de convite", validators=[DataRequired(), URL(), Length(max=300)])
    categoria_id = SelectField("Categoria", coerce=int, validators=[Optional()])
    tags = StringField("Tags (separadas por vírgula)", validators=[Optional(), Length(max=300)])
    banner = FileField("Banner (opcional)", validators=[FileAllowed(["jpg", "jpeg", "png", "gif", "webp"])])
    imagem = FileField("Ícone/Imagem (opcional)", validators=[FileAllowed(["jpg", "jpeg", "png", "gif", "webp"])])
    prioridade = IntegerField(
        "Prioridade", validators=[Optional(), NumberRange(min=0, max=1000)], default=0
    )
