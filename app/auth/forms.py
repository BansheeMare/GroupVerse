from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField
from wtforms.validators import DataRequired, Length, Email, EqualTo, Regexp


class LoginForm(FlaskForm):
    username = StringField("Usuário ou e-mail", validators=[DataRequired(), Length(min=3, max=120)])
    password = PasswordField("Senha", validators=[DataRequired()])
    lembrar = BooleanField("Lembrar de mim")


class RegisterForm(FlaskForm):
    username = StringField(
        "Nome de usuário",
        validators=[
            DataRequired(),
            Length(min=3, max=30),
            Regexp(r"^[a-zA-Z0-9_]+$", message="Use apenas letras, números e underline."),
        ],
    )
    email = StringField("E-mail", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Senha", validators=[DataRequired(), Length(min=6, max=128)])
    confirmar_senha = PasswordField(
        "Confirmar senha", validators=[DataRequired(), EqualTo("password", message="As senhas não coincidem.")]
    )
