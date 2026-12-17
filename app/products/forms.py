from flask_wtf import FlaskForm
from wtforms import IntegerField, TextAreaField
from wtforms.validators import DataRequired, InputRequired, Length, NumberRange


class QuestionForm(FlaskForm):
    question = TextAreaField(
        "Sua pergunta",
        filters=[lambda value: " ".join(value.split()) if value else value],
        validators=[DataRequired(), Length(min=8, max=2000)],
    )


class OpinionForm(FlaskForm):
    rating = IntegerField(
        "Nota",
        validators=[InputRequired(), NumberRange(min=1, max=5)],
    )
    opinion = TextAreaField(
        "Sua opinião",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=10, max=4000)],
    )


class AnswerForm(FlaskForm):
    answer = TextAreaField(
        "Resposta da loja",
        filters=[lambda value: value.strip() if value else value],
        validators=[DataRequired(), Length(min=5, max=4000)],
    )
