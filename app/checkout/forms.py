import re

from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Regexp, ValidationError

try:
    from wtforms.fields.choices import SelectChoice
except ImportError:
    SelectChoice = None

from app.checkout.services import PHONE_COUNTRY_CODES, normalize_phone

PHONE_COUNTRY_CHOICES = (
    [SelectChoice(value=code, label=label) for code, label in PHONE_COUNTRY_CODES]
    if SelectChoice
    else PHONE_COUNTRY_CODES
)


def _digits_only(value):
    return re.sub(r"\D", "", value or "")


def _phone_input(value):
    value = str(value or "").strip()
    digits = re.sub(r"\D", "", value)
    return ("+" if value.startswith("+") else "") + digits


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
    phone_country_code = SelectField(
        "DDI",
        choices=PHONE_COUNTRY_CHOICES,
        default="+55",
        validators=[DataRequired()],
    )
    phone = StringField(
        "Telefone",
        filters=[_phone_input],
        validators=[DataRequired()],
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

    def validate_phone(self, field):
        try:
            normalize_phone(field.data, self.phone_country_code.data)
        except ValueError as error:
            raise ValidationError(str(error))
