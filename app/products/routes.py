from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.products.forms import AnswerForm, OpinionForm, QuestionForm
from app.products.models import Product, ProductAnswer, ProductOpinion, ProductQuestion
from app.products.services import filter_catalog_products


products_bp = Blueprint("products", __name__)


@products_bp.route("/catalogo/filtros")
def filter_catalog():
    try:
        products = filter_catalog_products(
            Product.query.filter_by(active=True).all(),
            search=request.args.get("search", ""),
            category=request.args.get("category", ""),
            offers_only=request.args.get("offers") == "1",
            in_stock=request.args.get("in_stock") == "1",
            min_price=request.args.get("min_price"),
            max_price=request.args.get("max_price"),
            sort=request.args.get("sort", "recommended"),
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    return jsonify({
        "product_ids": [product.id for product in products],
        "count": len(products),
    })


@products_bp.route("/produto/<int:product_id>")
def detail(product_id):
    product = Product.query.filter_by(
        id=product_id,
        active=True
    ).first()

    if product is None:
        abort(404)

    categories = [
        row[0]
        for row in Product.query.with_entities(Product.category)
        .filter_by(active=True)
        .distinct()
        .order_by(Product.category)
        .all()
    ]
    questions = (
        ProductQuestion.query.options(
            selectinload(ProductQuestion.user),
            selectinload(ProductQuestion.answer),
        )
        .filter_by(product_id=product.id)
        .order_by(ProductQuestion.created_at.desc(), ProductQuestion.id.desc())
        .all()
    )
    opinions = (
        ProductOpinion.query.options(selectinload(ProductOpinion.user))
        .filter_by(product_id=product.id)
        .order_by(ProductOpinion.created_at.desc(), ProductOpinion.id.desc())
        .all()
    )
    user_opinion = None
    if current_user.is_authenticated:
        user_opinion = ProductOpinion.query.filter_by(
            product_id=product.id,
            user_id=current_user.id,
        ).first()

    return render_template(
        "auth/products/detail.html",
        product=product,
        categories=categories,
        questions=questions,
        opinions=opinions,
        user_opinion=user_opinion,
        question_form=QuestionForm(),
        opinion_form=OpinionForm(),
    )


@products_bp.route("/produto/<int:product_id>/perguntas", methods=["POST"])
@login_required
def ask_question(product_id):
    product = Product.query.filter_by(id=product_id, active=True).first_or_404()
    form = QuestionForm()
    if form.validate_on_submit():
        question_text = form.question.data
        existing_questions = ProductQuestion.query.filter_by(
            product_id=product.id,
            user_id=current_user.id,
        ).all()
        duplicate = any(
            existing.question.casefold() == question_text.casefold()
            for existing in existing_questions
        )
        if duplicate:
            flash("Você já enviou essa pergunta para este produto.", "warning")
        else:
            db.session.add(
                ProductQuestion(
                    product_id=product.id,
                    user_id=current_user.id,
                    question=question_text,
                )
            )
            db.session.commit()
            flash("Sua pergunta foi publicada.", "success")
    else:
        flash("Revise sua pergunta. Ela deve ter entre 8 e 2.000 caracteres.", "error")

    return redirect(url_for("products.detail", product_id=product.id) + "#perguntas")


@products_bp.route("/produto/<int:product_id>/opinioes", methods=["POST"])
@login_required
def submit_opinion(product_id):
    product = Product.query.filter_by(id=product_id, active=True).first_or_404()
    form = OpinionForm()
    if not form.validate_on_submit():
        flash("Informe uma nota de 1 a 5 e uma opinião de 10 a 4.000 caracteres.", "error")
        return redirect(url_for("products.detail", product_id=product.id) + "#opinioes")

    existing = ProductOpinion.query.filter_by(
        product_id=product.id,
        user_id=current_user.id,
    ).first()
    if existing:
        flash("Você já publicou uma opinião sobre este produto. Edite-a pela sua conta.", "warning")
        return redirect(url_for("products.detail", product_id=product.id) + "#opinioes")

    opinion = ProductOpinion(
        product_id=product.id,
        user_id=current_user.id,
        rating=form.rating.data,
        opinion=form.opinion.data,
    )
    db.session.add(opinion)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Você já publicou uma opinião sobre este produto.", "warning")
    else:
        flash("Sua opinião foi publicada.", "success")
    return redirect(url_for("products.detail", product_id=product.id) + "#opinioes")


@products_bp.route("/conta/perguntas")
@login_required
def account_questions():
    questions = (
        ProductQuestion.query.filter_by(user_id=current_user.id)
        .order_by(ProductQuestion.created_at.desc(), ProductQuestion.id.desc())
        .all()
    )
    return render_template(
        "auth/feedback/account.html",
        section="questions",
        records=questions,
    )


@products_bp.route("/conta/opinioes")
@login_required
def account_opinions():
    opinions = (
        ProductOpinion.query.filter_by(user_id=current_user.id)
        .order_by(ProductOpinion.created_at.desc(), ProductOpinion.id.desc())
        .all()
    )
    return render_template(
        "auth/feedback/account.html",
        section="opinions",
        records=opinions,
    )


@products_bp.route("/conta/perguntas/<int:question_id>/editar", methods=["GET", "POST"])
@login_required
def edit_question(question_id):
    question = ProductQuestion.query.filter_by(
        id=question_id,
        user_id=current_user.id,
    ).first_or_404()
    form = QuestionForm(obj=question)
    if form.validate_on_submit():
        new_text = form.question.data
        existing_questions = ProductQuestion.query.filter(
            ProductQuestion.product_id == question.product_id,
            ProductQuestion.user_id == current_user.id,
            ProductQuestion.id != question.id,
        ).all()
        if any(existing.question.casefold() == new_text.casefold() for existing in existing_questions):
            flash("Você já enviou essa pergunta para este produto.", "warning")
        else:
            question.question = new_text
            db.session.commit()
            flash("Sua pergunta foi atualizada.", "success")
        return redirect(url_for("products.account_questions"))
    return render_template(
        "auth/feedback/edit.html",
        section="questions",
        record=question,
        form=form,
    )


@products_bp.route("/conta/perguntas/<int:question_id>/excluir", methods=["POST"])
@login_required
def delete_question(question_id):
    question = ProductQuestion.query.filter_by(
        id=question_id,
        user_id=current_user.id,
    ).first_or_404()
    db.session.delete(question)
    db.session.commit()
    flash("Sua pergunta foi removida.", "success")
    return redirect(url_for("products.account_questions"))


@products_bp.route("/conta/opinioes/<int:opinion_id>/editar", methods=["GET", "POST"])
@login_required
def edit_opinion(opinion_id):
    opinion = ProductOpinion.query.filter_by(
        id=opinion_id,
        user_id=current_user.id,
    ).first_or_404()
    form = OpinionForm(obj=opinion)
    if form.validate_on_submit():
        opinion.rating = form.rating.data
        opinion.opinion = form.opinion.data
        db.session.commit()
        flash("Sua opinião foi atualizada.", "success")
        return redirect(url_for("products.account_opinions"))
    return render_template(
        "auth/feedback/edit.html",
        section="opinions",
        record=opinion,
        form=form,
    )


@products_bp.route("/conta/opinioes/<int:opinion_id>/excluir", methods=["POST"])
@login_required
def delete_opinion(opinion_id):
    opinion = ProductOpinion.query.filter_by(
        id=opinion_id,
        user_id=current_user.id,
    ).first_or_404()
    db.session.delete(opinion)
    db.session.commit()
    flash("Sua opinião foi removida.", "success")
    return redirect(url_for("products.account_opinions"))


@products_bp.route(
    "/admin/perguntas/<int:question_id>/responder",
    methods=["GET", "POST"],
)
@login_required
def answer_question(question_id):
    if not current_user.is_admin:
        abort(403)

    question = db.session.get(ProductQuestion, question_id)
    if question is None:
        abort(404)
    answer_record = question.answer
    form = AnswerForm(obj=answer_record)
    if form.validate_on_submit():
        if answer_record is None:
            answer_record = ProductAnswer(
                question_id=question.id,
                admin_user_id=current_user.id,
                admin_username=current_user.username,
                answer=form.answer.data,
            )
            db.session.add(answer_record)
        else:
            answer_record.admin_user_id = current_user.id
            answer_record.admin_username = current_user.username
            answer_record.answer = form.answer.data
        db.session.commit()
        flash("Resposta oficial salva.", "success")
        return redirect(
            url_for("products.detail", product_id=question.product_id) + "#perguntas"
        )

    return render_template(
        "auth/feedback/answer.html",
        question=question,
        form=form,
    )
