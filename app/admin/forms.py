from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, IntegerField
from wtforms.validators import DataRequired, Length, NumberRange


class CategoriaForm(FlaskForm):
    nome = StringField("Nome da categoria", validators=[DataRequired(), Length(min=2, max=60)])


class TagForm(FlaskForm):
    nome = StringField("Nome da tag", validators=[DataRequired(), Length(min=2, max=40)])


class PrioridadeForm(FlaskForm):
    prioridade = IntegerField("Prioridade", validators=[DataRequired(), NumberRange(min=0, max=1000)])


class PlanoVisibilidadeForm(FlaskForm):
    nome = StringField("Nome do plano", validators=[DataRequired(), Length(min=2, max=60)])
    descricao = StringField("Descrição curta", validators=[Length(max=200)], default="")
    visibilidade = IntegerField(
        "Visibilidade (soma na prioridade)", validators=[DataRequired(), NumberRange(min=1, max=100000)]
    )
    duracao_dias = IntegerField("Duração (dias)", validators=[DataRequired(), NumberRange(min=1, max=3650)])
    preco_reais = StringField("Preço (R$)", validators=[DataRequired(), Length(max=20)])


class UsuarioRoleForm(FlaskForm):
    role = SelectField(
        "Nível de acesso",
        choices=[("usuario", "Usuário"), ("moderador", "Moderador"), ("admin", "Admin")],
        validators=[DataRequired()],
    )
