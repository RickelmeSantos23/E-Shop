import re

from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Regexp


def _digits_only(value):
    return re.sub(r"\D", "", value or "")


class DeliveryAddressForm(FlaskForm):
    recipient = StringField(
        "Nome completo de quem vai receber",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=3, max=120)],
    )
    email = StringField(
        "E-mail para contato",
        filters=[lambda value: value.strip().lower() if value else value],
        validators=[DataRequired(), Email(), Length(max=120)],
    )
    phone = StringField(
        "Celular com DDD",
        filters=[_digits_only],
        validators=[
            DataRequired(),
            Regexp(r"^\d{10,11}$", message="Informe um telefone com DDD e 10 ou 11 dígitos."),
        ],
    )
    postal_code = StringField(
        "CEP",
        filters=[_digits_only],
        validators=[
            DataRequired(),
            Regexp(r"^\d{8}$", message="Informe um CEP válido com 8 dígitos."),
        ],
    )
    street = StringField(
        "Rua ou avenida",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=2, max=160)],
    )
    number = StringField(
        "Número",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(max=20)],
    )
    complement = StringField(
        "Complemento (opcional)",
        filters=[lambda value: value.strip() if value else value],
        validators=[Length(max=120)],
    )
    neighborhood = StringField(
        "Bairro",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=2, max=100)],
    )
    city = StringField(
        "Cidade",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=2, max=100)],
    )
    state = StringField(
        "UF",
        filters=[lambda value: value.strip().upper() if value else value],
        validators=[
            DataRequired(),
            Regexp(r"^[A-Z]{2}$", message="Informe a sigla do estado com 2 letras."),
        ],
    )
    submit = SubmitField("Salvar endereço")
