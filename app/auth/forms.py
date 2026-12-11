
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo


class RegistrationForm(FlaskForm):
    username = StringField(
        "Nome de usuário",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=3, max=80)]
    )

    email = StringField(
        "E-mail",
        filters=[lambda value: value.strip().lower() if value else value],
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Senha",
        validators=[DataRequired(), Length(min=8)]
    )

    confirm_password = PasswordField(
        "Confirmar senha",
        validators=[
            DataRequired(),
            EqualTo("password", message="As senhas devem ser iguais.")
        ]
    )

    submit = SubmitField("Cadastrar")

class LoginForm(FlaskForm):
    email = StringField(
        "E-mail",
        filters=[lambda value: value.strip().lower() if value else value],
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Senha",
        validators=[DataRequired()]
    )

    submit = SubmitField("Entrar")
