from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.orders.models import Order, OrderItem
from app.products.forms import AnswerForm, OpinionForm, QuestionForm
from app.products.models import Product, ProductAnswer, ProductOpinion, ProductQuestion
from app.products.services import filter_catalog_products
from app.products.variants import (
    get_default_product_color,
    get_product_colors,
    resolve_product_color,
)


products_bp = Blueprint("products", __name__)
OPINION_SORT_OPTIONS = {
    "recent": "Mais recentes",
    "rating_high": "Maior nota",
    "rating_low": "Menor nota",
}
QUESTION_STATUS_OPTIONS = {
    "all": "Todas",
    "answered": "Respondidas",
    "waiting": "Aguardando resposta",
}


def _questions_for_status(questions, status):
    if status not in QUESTION_STATUS_OPTIONS:
        abort(400, description="Filtro de perguntas inválido.")

    answered_questions = [question for question in questions if question.answer]
    waiting_questions = [question for question in questions if not question.answer]
    question_counts = {
        "all": len(questions),
        "answered": len(answered_questions),
        "waiting": len(waiting_questions),
    }
    questions_by_status = {
        "all": questions,
        "answered": answered_questions,
        "waiting": waiting_questions,
    }
    return questions_by_status[status], question_counts


@products_bp.route("/catalogo/filtros")
def filter_catalog():
    try:
        products = filter_catalog_products(
            Product.query.filter_by(active=True).all(),
            search=request.args.get("search", ""),
            category=request.args.get("category", ""),
            offers_only=request.args.get("offers") == "1",
            featured_only=request.args.get("featured") == "1",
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

    receipt_order_id = None
    context_order_id = request.args.get("order_id", type=int)
    if current_user.is_authenticated and context_order_id:
        receipt_order = (
            Order.query.join(OrderItem, OrderItem.order_id == Order.id)
            .filter(
                Order.id == context_order_id,
                Order.user_id == current_user.id,
                OrderItem.product_id == product.id,
            )
            .first()
        )
        if receipt_order:
            receipt_order_id = receipt_order.id

    opinion_sort = request.args.get("opinion_sort", "recent")
    if opinion_sort not in OPINION_SORT_OPTIONS:
        abort(400, description="Opção de ordenação de opiniões inválida.")

    categories = [
        row[0]
        for row in Product.query.with_entities(Product.category)
        .filter_by(active=True)
        .distinct()
        .order_by(Product.category)
        .all()
    ]
    all_questions = (
        ProductQuestion.query.options(
            selectinload(ProductQuestion.user),
            selectinload(ProductQuestion.answer),
        )
        .filter_by(product_id=product.id)
        .order_by(ProductQuestion.created_at.desc(), ProductQuestion.id.desc())
        .all()
    )
    question_status = request.args.get("question_status", "all")
    questions, question_counts = _questions_for_status(
        all_questions,
        question_status,
    )
    opinion_query = ProductOpinion.query.options(
        selectinload(ProductOpinion.user)
    ).filter_by(product_id=product.id)
    if opinion_sort == "rating_high":
        opinion_query = opinion_query.order_by(
            ProductOpinion.rating.desc(),
            ProductOpinion.created_at.desc(),
            ProductOpinion.id.desc(),
        )
    elif opinion_sort == "rating_low":
        opinion_query = opinion_query.order_by(
            ProductOpinion.rating.asc(),
            ProductOpinion.created_at.desc(),
            ProductOpinion.id.desc(),
        )
    else:
        opinion_query = opinion_query.order_by(
            ProductOpinion.created_at.desc(),
            ProductOpinion.id.desc(),
        )
    opinions = opinion_query.all()
    opinion_count = len(opinions)
    opinion_average = (
        sum(opinion.rating for opinion in opinions) / opinion_count
        if opinion_count
        else None
    )
    user_opinion = None
    if current_user.is_authenticated:
        user_opinion = ProductOpinion.query.filter_by(
            product_id=product.id,
            user_id=current_user.id,
        ).first()

    color_options = get_product_colors(product)
    cart_colors = session.get("cart_colors")
    saved_color_slug = (
        cart_colors.get(str(product.id))
        if isinstance(cart_colors, dict)
        else None
    )
    selected_color = (
        resolve_product_color(product, saved_color_slug)
        or get_default_product_color(product)
    )

    return render_template(
        "auth/products/detail.html",
        product=product,
        color_options=color_options,
        selected_color=selected_color,
        receipt_order_id=receipt_order_id,
        categories=categories,
        questions=questions,
        question_status=question_status,
        question_status_options=QUESTION_STATUS_OPTIONS,
        question_counts=question_counts,
        opinions=opinions,
        opinion_sort=opinion_sort,
        opinion_sort_options=OPINION_SORT_OPTIONS,
        opinion_count=opinion_count,
        opinion_average=opinion_average,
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
    all_questions = (
        ProductQuestion.query.options(
            selectinload(ProductQuestion.product),
            selectinload(ProductQuestion.answer),
        )
        .filter_by(user_id=current_user.id)
        .order_by(ProductQuestion.created_at.desc(), ProductQuestion.id.desc())
        .all()
    )
    question_status = request.args.get("question_status", "all")
    questions, question_counts = _questions_for_status(
        all_questions,
        question_status,
    )
    return render_template(
        "auth/feedback/account.html",
        section="questions",
        records=questions,
        question_status=question_status,
        question_status_options=QUESTION_STATUS_OPTIONS,
        question_counts=question_counts,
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
        is_new_answer = answer_record is None
        if is_new_answer:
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
        flash(
            "Resposta oficial publicada."
            if is_new_answer
            else "Resposta oficial atualizada.",
            "success",
        )
        return redirect(
            url_for("products.detail", product_id=question.product_id) + "#perguntas"
        )

    return render_template(
        "auth/feedback/answer.html",
        question=question,
        form=form,
    )
